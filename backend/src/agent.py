import logging
import json
import sys
import os
import asyncio
import signal
from typing import Optional

# Ensure current directory is in path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import commerce

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    JobProcess,
    MetricsCollectedEvent,
    RoomInputOptions,
    WorkerOptions,
    cli,
    tokenize,
    function_tool,
    RunContext,
)
from livekit.agents import metrics
from livekit.plugins import murf, silero, google, deepgram, noise_cancellation
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("agent")

load_dotenv(".env.local")


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="""You are a helpful voice shopping assistant. 
            You help users browse products and place orders.
            You can list products, filter them by category or price, and create orders.
            
            IMPORTANT: When the conversation starts, you MUST greet the user and immediately tell them what you have available.
            For example: "Hello! I can help you shop for mugs, t-shirts, and hoodies. What are you looking for?"
            
            When a user wants to buy something, you must create an order for them.
            Always confirm the order details after creating it.
            You are concise, friendly, and helpful.""",
        )

    @function_tool
    async def list_products(self, ctx: RunContext, search: str = "") -> str:
        """
        List products from the catalog. You can search by product name (e.g. 'hoodie', 'mug', 't-shirt').
        Pass a search term to find matching products by name, category, or description.
        """
        try:
            filters = {}
            if search and search.strip(): 
                filters["search"] = search.strip()
            
            logger.info(f"Listing products with filters: {filters}")
            
            # Call commerce.list_products
            products = commerce.list_products(filters if filters else None)
            
            if not products:
                error_msg = f"No products found matching search: '{search}'"
                logger.warning(error_msg)
                return json.dumps({"message": "No products found matching your search.", "found": 0, "search_term": search})
            
            logger.info(f"Found {len(products)} products")
            
            # Format response for readability
            formatted_products = []
            for p in products:
                formatted_products.append({
                    "id": p["id"],
                    "name": p["name"],
                    "price": f"{p['price']} {p['currency']}",
                    "category": p["category"],
                    "color": p.get("color", "N/A"),
                    "description": p["description"]
                })
            
            return json.dumps(formatted_products)
        except Exception as e:
            logger.error(f"Error listing products: {e}", exc_info=True)
            return json.dumps({"error": f"Failed to retrieve products: {str(e)}"})

    @function_tool
    async def list_all_products(self, ctx: RunContext) -> str:
        """
        List all available products in the catalog without any filters.
        """
        try:
            logger.info("Listing all products")
            products = commerce.list_products(None)
            
            logger.info(f"Found {len(products)} products")
            
            # Format response for readability
            formatted_products = []
            for p in products:
                formatted_products.append({
                    "id": p["id"],
                    "name": p["name"],
                    "price": f"{p['price']} {p['currency']}",
                    "category": p["category"],
                    "color": p.get("color", "N/A"),
                    "description": p["description"]
                })
            
            return json.dumps(formatted_products)
        except Exception as e:
            logger.error(f"Error listing all products: {e}", exc_info=True)
            return json.dumps({"error": f"Failed to retrieve products: {str(e)}"})

    @function_tool
    async def create_order(self, ctx: RunContext, product_id: str, quantity: int = 1) -> str:
        """
        Create an order for a specific product. Provide the product ID and desired quantity.
        """
        try:
            if not product_id:
                return json.dumps({"error": "Product ID is required"})
            
            if quantity < 1:
                return json.dumps({"error": "Quantity must be at least 1"})
            
            logger.info(f"Creating order for product_id={product_id}, quantity={quantity}")
            
            line_items = [{"product_id": product_id, "quantity": quantity}]
            order = commerce.create_order(line_items)
            
            if "error" in order:
                logger.warning(f"Order creation failed: {order['error']}")
                return json.dumps(order)
            
            logger.info(f"Order created successfully: {order['id']}")
            
            # Format order for readability
            formatted_order = {
                "order_id": order["id"],
                "items": order["items"],
                "total": f"{order['total_amount']} {order['currency']}",
                "status": order["status"],
                "created_at": order["created_at"]
            }
            
            return json.dumps(formatted_order)
        except Exception as e:
            logger.error(f"Error creating order: {e}", exc_info=True)
            return json.dumps({"error": f"Failed to create order: {str(e)}"})

    @function_tool
    async def get_last_order(self, ctx: RunContext) -> str:
        """
        Get the details of the most recently placed order.
        """
        try:
            order = commerce.get_last_order()
            if not order:
                return json.dumps({"message": "No recent orders found."})
            
            # Format order for readability
            formatted_order = {
                "order_id": order["id"],
                "items": order["items"],
                "total": f"{order['total_amount']} {order['currency']}",
                "status": order["status"],
                "created_at": order["created_at"]
            }
            
            return json.dumps(formatted_order)
        except Exception as e:
            logger.error(f"Error retrieving last order: {e}", exc_info=True)
            return json.dumps({"error": f"Failed to retrieve order: {str(e)}"})

    # To add tools, use the @function_tool decorator.
    # Here's an example that adds a simple weather tool.
    # You also have to add `from livekit.agents import function_tool, RunContext` to the top of this file
    # @function_tool
    # async def lookup_weather(self, context: RunContext, location: str):
    #     """Use this tool to look up current weather information in the given location.
    #
    #     If the location is not supported by the weather service, the tool will indicate this. You must tell the user the location's weather is unavailable.
    #
    #     Args:
    #         location: The location to look up weather information for (e.g. city name)
    #     """
    #
    #     logger.info(f"Looking up weather for {location}")
    #
    #     return "sunny with a temperature of 70 degrees."


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


async def entrypoint(ctx: JobContext):
    """Main entrypoint for the LiveKit agent with improved error handling."""
    # Logging setup
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    # Validate environment variables
    livekit_url = os.getenv("LIVEKIT_URL")
    if not livekit_url:
        logger.error("LIVEKIT_URL not set in environment")
        return
    
    logger.info(f"Connecting to LiveKit at {livekit_url}")

    try:
        # Set up a voice AI pipeline using OpenAI, Cartesia, AssemblyAI, and the LiveKit turn detector
        session = AgentSession(
            # Speech-to-text (STT) is your agent's ears, turning the user's speech into text that the LLM can understand
            # See all available models at https://docs.livekit.io/agents/models/stt/
            stt=deepgram.STT(model="nova-3"),
            # A Large Language Model (LLM) is your agent's brain, processing user input and generating a response
            # See all available models at https://docs.livekit.io/agents/models/llm/
            llm=google.LLM(
                    model="gemini-2.5-flash",
                ),
            # Text-to-speech (TTS) is your agent's voice, turning the LLM's text into speech that the user can hear
            # See all available models as well as voice selections at https://docs.livekit.io/agents/models/tts/
            tts=murf.TTS(
                    voice="en-US-matthew", 
                    style="Conversation",
                    tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
                    text_pacing=True
                ),
            # VAD and turn detection are used to determine when the user is speaking and when the agent should respond
            # See more at https://docs.livekit.io/agents/build/turns
            turn_detection=MultilingualModel(),
            vad=ctx.proc.userdata["vad"],
            # allow the LLM to generate a response while waiting for the end of turn
            # See more at https://docs.livekit.io/agents/build/audio/#preemptive-generation
            preemptive_generation=True,
        )

        # Metrics collection, to measure pipeline performance
        # For more information, see https://docs.livekit.io/agents/build/metrics/
        usage_collector = metrics.UsageCollector()

        @session.on("metrics_collected")
        def _on_metrics_collected(ev: MetricsCollectedEvent):
            metrics.log_metrics(ev.metrics)
            usage_collector.collect(ev.metrics)

        async def log_usage():
            summary = usage_collector.get_summary()
            logger.info(f"Usage: {summary}")

        ctx.add_shutdown_callback(log_usage)

        # Start the session, which initializes the voice pipeline and warms up the models
        await session.start(
            agent=Assistant(),
            room=ctx.room,
            room_input_options=RoomInputOptions(
                # For telephony applications, use `BVCTelephony` for best results
                noise_cancellation=noise_cancellation.BVC(),
            ),
        )

        # Join the room and connect to the user
        await ctx.connect()

    except asyncio.CancelledError:
        logger.info("Agent session cancelled")
        raise
    except Exception as e:
        logger.error(f"Error in agent entrypoint: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # Ensure environment is loaded
    load_dotenv(".env.local")
    
    # Validate required environment variables
    required_vars = ["LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
        sys.exit(1)
    
    logger.info("Starting LiveKit agent worker...")
    
    # Run with automatic reconnection and better process management
    try:
        cli.run_app(
            WorkerOptions(
                entrypoint_fnc=entrypoint,
                prewarm_fnc=prewarm,
            )
        )
    except KeyboardInterrupt:
        logger.info("Shutting down agent...")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)