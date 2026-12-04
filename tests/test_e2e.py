"""End-to-end test: the full ShopLite flow across all three services."""
import uuid

import requests

from conftest import ORDER_URL, PRODUCT_URL, USER_URL


def test_full_shopping_flow():
    tag = uuid.uuid4().hex[:8]

    # 1. A customer registers and logs in (User Service)
    user = {"username": f"e2e-{tag}", "email": f"e2e-{tag}@test.com", "password": "secret123"}
    registered = requests.post(f"{USER_URL}/users/register", json=user, timeout=5)
    assert registered.status_code == 201
    user_id = registered.json()["id"]

    duplicate = requests.post(f"{USER_URL}/users/register", json=user, timeout=5)
    assert duplicate.status_code == 409

    login = requests.post(f"{USER_URL}/users/login", json={"email": user["email"], "password": user["password"]}, timeout=5)
    assert login.status_code == 200

    # 2. A product is added and shows up in the catalog (Product Service)
    product = {"name": f"E2E laptop {tag}", "price": 999.99, "description": "end-to-end", "stock": 5}
    created = requests.post(f"{PRODUCT_URL}/products", json=product, timeout=5)
    assert created.status_code == 201
    product_id = created.json()["id"]
    catalog = requests.get(f"{PRODUCT_URL}/products", timeout=5).json()
    assert any(p["id"] == product_id for p in catalog)

    # 3. The customer orders it (Order Service calls User + Product Services)
    placed = requests.post(f"{ORDER_URL}/orders", json={"user_id": user_id, "product_id": product_id, "quantity": 2}, timeout=10)
    assert placed.status_code == 201
    order = placed.json()
    assert order["total_price"] == 1999.98

    # 4. The order can be read back, alone and in the customer's order list
    fetched = requests.get(f"{ORDER_URL}/orders/{order['id']}", timeout=5)
    assert fetched.status_code == 200
    assert fetched.json()["product_name"] == product["name"]
    mine = requests.get(f"{ORDER_URL}/orders", params={"user_id": user_id}, timeout=5).json()
    assert [o["id"] for o in mine] == [order["id"]]
