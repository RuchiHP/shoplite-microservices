# Order Service

Places orders. Before saving an order it calls the **User Service** (`GET /users/{id}`) and the **Product Service** (`GET /products/{id}`) over HTTP, so this is where the services talk to each other.

| | |
|---|---|
| Port | 5002 |
| Database | PostgreSQL (`orders-db`), its own database |
| Calls | `USER_SERVICE_URL`, `PRODUCT_SERVICE_URL` |

## API

| Method | Path | Body | Responses |
|---|---|---|---|
| GET | `/health` | – | 200 |
| POST | `/orders` | `user_id`, `product_id`, `quantity` (default 1) | 201 created · 400 bad input · 404 user or product not found · 409 not enough stock · 503 a service is down |
| GET | `/orders/{id}` | – | 200 · 404 |
| GET | `/orders?user_id={id}` | – | 200 list of that user's orders |

## Environment variables

`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `USER_SERVICE_URL`, `PRODUCT_SERVICE_URL`, `PORT`

## Tests

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest -v
```
