-- Runs automatically the first time the orders-db container starts.
-- Keep in sync with the orders-db-init ConfigMap in k8s/orders-db.yaml.
CREATE TABLE IF NOT EXISTS orders (
    id           SERIAL PRIMARY KEY,
    user_id      INTEGER       NOT NULL,
    product_id   VARCHAR(64)   NOT NULL,
    product_name VARCHAR(200)  NOT NULL,
    quantity     INTEGER       NOT NULL CHECK (quantity > 0),
    total_price  NUMERIC(10,2) NOT NULL,
    created_at   TIMESTAMP     DEFAULT CURRENT_TIMESTAMP
);
