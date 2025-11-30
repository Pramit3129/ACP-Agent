import asyncio
import logging
from src.agent import Assistant
from livekit.agents import RunContext

# Mock RunContext
class MockRunContext(RunContext):
    pass

async def main():
    logging.basicConfig(level=logging.INFO)
    agent = Assistant()
    ctx = None # Pass None since ctx is not used
    
    print("Testing list_products...")
    try:
        result = await agent.list_products(ctx)
        print(f"list_products result: {result}")
    except Exception as e:
        print(f"list_products failed: {e}")

    print("\nTesting list_products with filter...")
    try:
        result = await agent.list_products(ctx, category="mug")
        print(f"list_products (mug) result: {result}")
    except Exception as e:
        print(f"list_products (mug) failed: {e}")

    print("\nTesting create_order...")
    try:
        result = await agent.create_order(ctx, product_id="mug-001", quantity=1)
        print(f"create_order result: {result}")
    except Exception as e:
        print(f"create_order failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
