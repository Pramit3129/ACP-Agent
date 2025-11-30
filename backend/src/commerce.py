import json
import uuid
from datetime import datetime
from typing import List, Dict, Optional

# Simple Product Catalog
PRODUCTS = [
    {
        "id": "mug-001",
        "name": "Stoneware Coffee Mug",
        "price": 800,
        "currency": "INR",
        "category": "mug",
        "color": "white",
        "description": "A durable and stylish stoneware mug for your daily coffee."
    },
    {
        "id": "mug-002",
        "name": "Travel Coffee Tumbler",
        "price": 1200,
        "currency": "INR",
        "category": "mug",
        "color": "black",
        "description": "Insulated tumbler to keep your drinks hot or cold on the go."
    },
    {
        "id": "tee-001",
        "name": "Classic Cotton T-Shirt",
        "price": 900,
        "currency": "INR",
        "category": "clothing",
        "color": "blue",
        "size": "M",
        "description": "Soft and breathable cotton t-shirt, perfect for everyday wear."
    },
    {
        "id": "hoodie-001",
        "name": "Fleece Hoodie",
        "price": 2500,
        "currency": "INR",
        "category": "clothing",
        "color": "black",
        "size": "L",
        "description": "Warm and cozy fleece hoodie with a front pocket."
    },
    {
        "id": "hoodie-002",
        "name": "Zip-Up Hoodie",
        "price": 2800,
        "currency": "INR",
        "category": "clothing",
        "color": "grey",
        "size": "M",
        "description": "Versatile zip-up hoodie for layering."
    }
]

import os

ORDERS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "orders.json")
ORDERS = []

def _load_orders():
    global ORDERS
    try:
        with open(ORDERS_FILE, "r") as f:
            ORDERS = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        ORDERS = []

def _save_orders():
    with open(ORDERS_FILE, "w") as f:
        json.dump(ORDERS, f, indent=2)

# Load orders on startup
_load_orders()

def list_products(filters: Optional[Dict] = None) -> List[Dict]:
    """
    List products from the catalog, optionally filtered by category, max_price, color, etc.
    Supports searching by product name, category, color, or price range.
    """
    if not filters:
        return PRODUCTS

    filtered_products = PRODUCTS.copy()
    
    # Handle search query - search across name, category, and description with improved matching
    if "search" in filters:
        search_term = str(filters["search"]).lower().strip()
        
        # Create search variations to handle plural/singular forms
        search_variations = [search_term]
        
        # Add singular form if search term ends with 's'
        if search_term.endswith('s') and len(search_term) > 2:
            search_variations.append(search_term[:-1])  # Remove 's'
        
        # Add plural form if search term doesn't end with 's'
        if not search_term.endswith('s'):
            search_variations.append(search_term + 's')
        
        # Common variations for clothing items
        clothing_variations = {
            'tshirt': ['t-shirt', 'shirt', 'tee'],
            't-shirt': ['tshirt', 'shirt', 'tee'],
            'shirt': ['t-shirt', 'tshirt', 'tee'],
            'tee': ['t-shirt', 'tshirt', 'shirt'],
            'hoodie': ['sweatshirt', 'sweater'],
            'hoodies': ['hoodie', 'sweatshirt', 'sweater'],
            'sweatshirt': ['hoodie', 'sweater'],
            'mug': ['cup', 'tumbler'],
            'mugs': ['mug', 'cup', 'tumbler', 'cups'],
            'cup': ['mug', 'tumbler'],
            'cups': ['cup', 'mug', 'tumbler', 'mugs']
        }
        
        if search_term in clothing_variations:
            search_variations.extend(clothing_variations[search_term])
        
        # Remove duplicates
        search_variations = list(set(search_variations))
        
        filtered_products = []
        for p in PRODUCTS:
            product_text = f"{p['name']} {p['category']} {p.get('description', '')}".lower()
            
            # Check if any search variation matches
            if any(variation in product_text for variation in search_variations):
                filtered_products.append(p)
        
        # If no matches found with variations, try partial matching
        if not filtered_products:
            for p in PRODUCTS:
                product_text = f"{p['name']} {p['category']} {p.get('description', '')}".lower()
                # Check if search term is a substring of any word in the product text
                words = product_text.split()
                if any(search_term in word or word in search_term for word in words if len(word) > 2):
                    filtered_products.append(p)
    
    # Filter by category
    if "category" in filters:
        category = str(filters["category"]).lower()
        filtered_products = [
            p for p in filtered_products
            if category in p["category"].lower()
        ]
    
    # Filter by color
    if "color" in filters:
        color = str(filters["color"]).lower()
        filtered_products = [
            p for p in filtered_products
            if color in p["color"].lower()
        ]
    
    # Filter by max price
    if "max_price" in filters:
        try:
            max_price = int(filters["max_price"])
            filtered_products = [p for p in filtered_products if p["price"] <= max_price]
        except (ValueError, TypeError):
            pass
    
    # Filter by min price
    if "min_price" in filters:
        try:
            min_price = int(filters["min_price"])
            filtered_products = [p for p in filtered_products if p["price"] >= min_price]
        except (ValueError, TypeError):
            pass
    
    return filtered_products

def create_order(line_items: List[Dict]) -> Dict:
    """
    Create a new order from a list of line items.
    line_items example: [{"product_id": "mug-001", "quantity": 2}]
    """
    order_id = str(uuid.uuid4())
    total_amount = 0
    currency = "INR" # Defaulting to INR as per catalog
    
    processed_items = []
    
    for item in line_items:
        product_id = item.get("product_id")
        quantity = item.get("quantity", 1)
        
        # Find product
        product = next((p for p in PRODUCTS if p["id"] == product_id), None)
        if not product:
            continue # Skip invalid products
            
        item_total = product["price"] * quantity
        total_amount += item_total
        currency = product["currency"] # Assuming all same currency for now
        
        processed_items.append({
            "product_id": product_id,
            "product_name": product["name"],
            "quantity": quantity,
            "price": product["price"],
            "total": item_total,
            "currency": currency
        })

    if not processed_items:
        return {"error": "No valid items in order"}

    order = {
        "id": order_id,
        "items": processed_items,
        "total_amount": total_amount,
        "currency": currency,
        "created_at": datetime.now().isoformat(),
        "status": "created"
    }
    
    ORDERS.append(order)
    _save_orders()
    
    return order

def get_last_order() -> Optional[Dict]:
    """
    Retrieve the most recent order.
    """
    if not ORDERS:
        return None
    return ORDERS[-1]
