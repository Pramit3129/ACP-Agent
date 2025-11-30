import commerce
import os
import json

def test_commerce():
    print("Testing list_products...")
    products = commerce.list_products()
    assert len(products) == 5, f"Expected 5 products, got {len(products)}"
    print("PASS: list_products returned all products")

    print("Testing list_products with filter...")
    mugs = commerce.list_products({"category": "mug"})
    assert len(mugs) == 2, f"Expected 2 mugs, got {len(mugs)}"
    print("PASS: list_products filtered by category")

    print("Testing create_order...")
    # Clear orders file for testing
    if os.path.exists("orders.json"):
        os.remove("orders.json")
    # Reload orders in commerce (it loads on import/start)
    commerce.ORDERS = []
    
    order = commerce.create_order([{"product_id": "mug-001", "quantity": 2}])
    assert order["total_amount"] == 1600, f"Expected total 1600, got {order['total_amount']}"
    assert len(order["items"]) == 1, "Expected 1 item in order"
    print("PASS: create_order created correct order")

    print("Testing persistence...")
    # Check if file exists and has content
    assert os.path.exists("orders.json"), "orders.json not created"
    with open("orders.json", "r") as f:
        saved_orders = json.load(f)
    assert len(saved_orders) == 1, "Expected 1 saved order"
    print("PASS: Order persisted to file")

    print("Testing get_last_order...")
    last_order = commerce.get_last_order()
    assert last_order["id"] == order["id"], "Last order ID mismatch"
    print("PASS: get_last_order returned correct order")

    print("\nAll tests passed!")

if __name__ == "__main__":
    test_commerce()
