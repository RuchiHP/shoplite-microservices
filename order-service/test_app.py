"""Unit tests for the Order Service.

The calls to the User Service, the Product Service and the database are
replaced with fakes, so these tests run without any other service.
"""
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
import requests

import app as order_app

USER = {"id": 1, "username": "alice", "email": "alice@test.com"}
PRODUCT = {"id": "6b11c621c9375bcd988cd69b", "name": "Running Shoes", "price": 89.99, "stock": 25}


@pytest.fixture
def client():
    order_app.app.config["TESTING"] = True
    return order_app.app.test_client()


def fake_saved_order(user_id, product_id, product_name, quantity, total_price):
    return {"id": 7, "user_id": user_id, "product_id": product_id, "product_name": product_name,
            "quantity": quantity, "total_price": total_price, "created_at": datetime(2026, 12, 4).isoformat()}


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "healthy"}


def test_create_order(client):
    with patch.object(order_app, "fetch_user", return_value=USER), \
         patch.object(order_app, "fetch_product", return_value=PRODUCT), \
         patch.object(order_app, "save_order", side_effect=fake_saved_order) as save:
        response = client.post("/orders", json={"user_id": 1, "product_id": PRODUCT["id"], "quantity": 2})
    assert response.status_code == 201
    body = response.get_json()
    assert body["total_price"] == 179.98
    assert body["product_name"] == "Running Shoes"
    save.assert_called_once_with(1, PRODUCT["id"], "Running Shoes", 2, 179.98)


def test_quantity_defaults_to_one(client):
    with patch.object(order_app, "fetch_user", return_value=USER), \
         patch.object(order_app, "fetch_product", return_value=PRODUCT), \
         patch.object(order_app, "save_order", side_effect=fake_saved_order):
        response = client.post("/orders", json={"user_id": 1, "product_id": PRODUCT["id"]})
    assert response.status_code == 201
    assert response.get_json()["quantity"] == 1


def test_missing_fields(client):
    response = client.post("/orders", json={"user_id": 1})
    assert response.status_code == 400


def test_invalid_quantity(client):
    assert client.post("/orders", json={"user_id": 1, "product_id": "x", "quantity": "two"}).status_code == 400
    assert client.post("/orders", json={"user_id": 1, "product_id": "x", "quantity": 0}).status_code == 400


def test_user_not_found(client):
    with patch.object(order_app, "fetch_user", return_value=None):
        response = client.post("/orders", json={"user_id": 99, "product_id": PRODUCT["id"]})
    assert response.status_code == 404
    assert response.get_json()["error"] == "User not found"


def test_product_not_found(client):
    with patch.object(order_app, "fetch_user", return_value=USER), \
         patch.object(order_app, "fetch_product", return_value=None):
        response = client.post("/orders", json={"user_id": 1, "product_id": "missing"})
    assert response.status_code == 404
    assert response.get_json()["error"] == "Product not found"


def test_not_enough_stock(client):
    with patch.object(order_app, "fetch_user", return_value=USER), \
         patch.object(order_app, "fetch_product", return_value=dict(PRODUCT, stock=1)):
        response = client.post("/orders", json={"user_id": 1, "product_id": PRODUCT["id"], "quantity": 5})
    assert response.status_code == 409


def test_user_service_down_returns_503(client):
    with patch.object(order_app.requests, "get", side_effect=requests.ConnectionError()):
        response = client.post("/orders", json={"user_id": 1, "product_id": PRODUCT["id"]})
    assert response.status_code == 503
    assert "User Service" in response.get_json()["error"]


def test_fetch_user_calls_user_service():
    fake_response = MagicMock(status_code=200)
    fake_response.json.return_value = USER
    with patch.object(order_app.requests, "get", return_value=fake_response) as get:
        assert order_app.fetch_user(1) == USER
    get.assert_called_once_with(f"{order_app.USER_SERVICE_URL}/users/1", timeout=order_app.TIMEOUT_SECONDS)


def test_fetch_product_returns_none_on_404():
    with patch.object(order_app.requests, "get", return_value=MagicMock(status_code=404)):
        assert order_app.fetch_product("abc") is None


def test_get_order(client):
    order = fake_saved_order(1, PRODUCT["id"], "Running Shoes", 1, 89.99)
    with patch.object(order_app, "find_order", return_value=order):
        response = client.get("/orders/7")
    assert response.status_code == 200
    assert response.get_json()["id"] == 7


def test_get_order_not_found(client):
    with patch.object(order_app, "find_order", return_value=None):
        assert client.get("/orders/999").status_code == 404
