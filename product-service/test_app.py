import mongomock
import pytest

import app as product_app


@pytest.fixture
def client():
    # Use an in-memory fake MongoDB so tests don't need a real database
    product_app.products = mongomock.MongoClient().db.products
    product_app.app.config["TESTING"] = True
    with product_app.app.test_client() as test_client:
        yield test_client


def add_product(client, **overrides):
    body = {"name": "Running Shoes", "price": 89.99, "description": "Daily runs", "stock": 25}
    body.update(overrides)
    return client.post("/products", json=body)


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json() == {"status": "ok"}


def test_create_product(client):
    res = add_product(client)
    assert res.status_code == 201
    data = res.get_json()
    assert data["name"] == "Running Shoes"
    assert data["price"] == 89.99
    assert "id" in data


def test_create_product_missing_fields(client):
    res = client.post("/products", json={"description": "no name or price"})
    assert res.status_code == 400
    assert res.get_json()["error"] == "Missing required fields"


def test_create_product_invalid_price(client):
    res = add_product(client, price="cheap")
    assert res.status_code == 400


def test_list_products(client):
    add_product(client)
    add_product(client, name="Water Bottle", price=12.5)
    res = client.get("/products")
    assert res.status_code == 200
    assert len(res.get_json()) == 2


def test_get_product_by_id(client):
    product_id = add_product(client).get_json()["id"]
    res = client.get(f"/products/{product_id}")
    assert res.status_code == 200
    assert res.get_json()["name"] == "Running Shoes"


def test_get_product_invalid_id(client):
    res = client.get("/products/not-a-real-id")
    assert res.status_code == 400


def test_get_product_not_found(client):
    res = client.get("/products/000000000000000000000000")
    assert res.status_code == 404
