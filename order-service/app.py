"""Order Service: places orders for a user and a product.

It calls the User Service and the Product Service over HTTP to check that
both exist, then stores the order in its own PostgreSQL database.
"""
import os

import psycopg2
import requests
from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)

# Exposes /metrics for Prometheus (request count, response time, status codes)
metrics = PrometheusMetrics(app)

# Other services are found by name (Docker Compose network / Kubernetes DNS)
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://localhost:5000")
PRODUCT_SERVICE_URL = os.getenv("PRODUCT_SERVICE_URL", "http://localhost:5001")
TIMEOUT_SECONDS = 3


class ServiceUnavailable(Exception):
    """Raised when the User or Product Service cannot be reached."""


def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 5432)),
        dbname=os.getenv("DB_NAME", "ordersdb"),
        user=os.getenv("DB_USER", "orderuser"),
        password=os.getenv("DB_PASSWORD"),
    )


# ---------- calls to the other services ----------

def fetch_user(user_id):
    """Return the user as a dict, or None if the User Service says 404."""
    try:
        response = requests.get(f"{USER_SERVICE_URL}/users/{user_id}", timeout=TIMEOUT_SECONDS)
    except requests.RequestException as error:
        raise ServiceUnavailable("User Service") from error
    if response.status_code == 404:
        return None
    if response.status_code != 200:
        raise ServiceUnavailable("User Service")
    return response.json()


def fetch_product(product_id):
    """Return the product as a dict, or None if it does not exist or the id is invalid."""
    try:
        response = requests.get(f"{PRODUCT_SERVICE_URL}/products/{product_id}", timeout=TIMEOUT_SECONDS)
    except requests.RequestException as error:
        raise ServiceUnavailable("Product Service") from error
    if response.status_code in (400, 404):
        return None
    if response.status_code != 200:
        raise ServiceUnavailable("Product Service")
    return response.json()


# ---------- database ----------

def _row_to_order(row):
    return {
        "id": row[0],
        "user_id": row[1],
        "product_id": row[2],
        "product_name": row[3],
        "quantity": row[4],
        "total_price": float(row[5]),
        "created_at": row[6].isoformat(),
    }


ORDER_COLUMNS = "id, user_id, product_id, product_name, quantity, total_price, created_at"


def save_order(user_id, product_id, product_name, quantity, total_price):
    conn = get_connection()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO orders (user_id, product_id, product_name, quantity, total_price) "
                f"VALUES (%s, %s, %s, %s, %s) RETURNING {ORDER_COLUMNS}",
                (user_id, product_id, product_name, quantity, total_price),
            )
            return _row_to_order(cur.fetchone())
    finally:
        conn.close()


def find_order(order_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT {ORDER_COLUMNS} FROM orders WHERE id = %s", (order_id,))
            row = cur.fetchone()
            return _row_to_order(row) if row else None
    finally:
        conn.close()


def find_orders_for_user(user_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT {ORDER_COLUMNS} FROM orders WHERE user_id = %s ORDER BY id", (user_id,))
            return [_row_to_order(row) for row in cur.fetchall()]
    finally:
        conn.close()


# ---------- API ----------

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"}), 200


@app.route("/orders", methods=["POST"])
def create_order():
    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id")
    product_id = data.get("product_id")
    quantity = data.get("quantity", 1)

    if user_id is None or not product_id:
        return jsonify({"error": "user_id and product_id are required"}), 400
    try:
        user_id = int(user_id)
        quantity = int(quantity)
    except (TypeError, ValueError):
        return jsonify({"error": "user_id and quantity must be whole numbers"}), 400
    if quantity < 1:
        return jsonify({"error": "quantity must be at least 1"}), 400

    try:
        user = fetch_user(user_id)
        if user is None:
            return jsonify({"error": "User not found"}), 404
        product = fetch_product(product_id)
        if product is None:
            return jsonify({"error": "Product not found"}), 404
    except ServiceUnavailable as error:
        return jsonify({"error": f"{error} is unavailable, try again later"}), 503

    if int(product.get("stock", 0)) < quantity:
        return jsonify({"error": "Not enough stock"}), 409

    total_price = round(float(product["price"]) * quantity, 2)
    order = save_order(user_id, str(product_id), product["name"], quantity, total_price)
    return jsonify(order), 201


@app.route("/orders/<int:order_id>", methods=["GET"])
def get_order(order_id):
    order = find_order(order_id)
    if order is None:
        return jsonify({"error": "Order not found"}), 404
    return jsonify(order), 200


@app.route("/orders", methods=["GET"])
def list_orders():
    user_id = request.args.get("user_id", type=int)
    if user_id is None:
        return jsonify({"error": "user_id query parameter is required"}), 400
    return jsonify(find_orders_for_user(user_id)), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5002)))

