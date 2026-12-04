"""Integration tests: the Order Service talking to the User and Product Services."""
import requests

from conftest import ORDER_URL

UNKNOWN_PRODUCT_ID = "000000000000000000000000"


def test_order_service_checks_user_with_user_service(new_product):
    response = requests.post(f"{ORDER_URL}/orders", json={"user_id": 999999, "product_id": new_product["id"]}, timeout=10)
    assert response.status_code == 404
    assert response.json()["error"] == "User not found"


def test_order_service_checks_product_with_product_service(new_user):
    response = requests.post(f"{ORDER_URL}/orders", json={"user_id": new_user["id"], "product_id": UNKNOWN_PRODUCT_ID}, timeout=10)
    assert response.status_code == 404
    assert response.json()["error"] == "Product not found"


def test_order_uses_name_and_price_from_product_service(new_user, new_product):
    response = requests.post(f"{ORDER_URL}/orders",
                             json={"user_id": new_user["id"], "product_id": new_product["id"], "quantity": 3}, timeout=10)
    assert response.status_code == 201, response.text
    order = response.json()
    assert order["product_name"] == new_product["name"]
    assert order["total_price"] == round(new_product["price"] * 3, 2)


def test_order_rejected_when_stock_too_low(new_user, new_product):
    response = requests.post(f"{ORDER_URL}/orders",
                             json={"user_id": new_user["id"], "product_id": new_product["id"], "quantity": 1000}, timeout=10)
    assert response.status_code == 409
