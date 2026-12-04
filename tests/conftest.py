"""Shared setup for the integration and end-to-end tests.

These tests call the real, running services. Point them at the services with:
    USER_URL     (default http://localhost:5000)
    PRODUCT_URL  (default http://localhost:5001)
    ORDER_URL    (default http://localhost:5002)
Start everything first, e.g. `docker compose up --build -d`, then run `pytest tests -v`.
"""
import os
import uuid

import pytest
import requests

USER_URL = os.getenv("USER_URL", "http://localhost:5000")
PRODUCT_URL = os.getenv("PRODUCT_URL", "http://localhost:5001")
ORDER_URL = os.getenv("ORDER_URL", "http://localhost:5002")


@pytest.fixture(scope="session", autouse=True)
def services_are_up():
    for url in (USER_URL, PRODUCT_URL, ORDER_URL):
        try:
            requests.get(f"{url}/health", timeout=5).raise_for_status()
        except requests.RequestException as error:
            pytest.exit(f"Service at {url} is not reachable ({error}). Start the services first.", returncode=1)


@pytest.fixture
def new_user():
    tag = uuid.uuid4().hex[:8]
    body = {"username": f"user-{tag}", "email": f"{tag}@test.com", "password": "secret123"}
    response = requests.post(f"{USER_URL}/users/register", json=body, timeout=5)
    assert response.status_code == 201, response.text
    return dict(response.json(), password=body["password"])


@pytest.fixture
def new_product():
    body = {"name": f"Test product {uuid.uuid4().hex[:6]}", "price": 19.99, "description": "for tests", "stock": 10}
    response = requests.post(f"{PRODUCT_URL}/products", json=body, timeout=5)
    assert response.status_code == 201, response.text
    return response.json()
