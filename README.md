# ShopLite – Microservices Project

![CI/CD](https://github.com/RuchiHP/shoplite-microservices/actions/workflows/ci-cd.yml/badge.svg)

ShopLite is a small online shop built as microservices. Each service is a Python Flask REST API with its own database. The services run together locally with **Docker Compose** and on a local **Kubernetes** cluster (Minikube), and a **GitHub Actions** pipeline tests, builds and deploys them.

## Architecture

```mermaid
flowchart TD
    C[Client / Postman] -->|:5000| U[User Service<br/>Flask]
    C -->|:5001| P[Product Service<br/>Flask]
    C -->|:5002| O[Order Service<br/>Flask]
    U -->|:5432| UDB[(PostgreSQL<br/>users-db)]
    P -->|:27017| PDB[(MongoDB<br/>products-db)]
    O -->|:5432| ODB[(PostgreSQL<br/>orders-db)]
    O -->|GET /users/id| U
    O -->|GET /products/id| P
```

- **One database per service.** Users and orders each have their own PostgreSQL database, and products live in MongoDB, so the services stay independent.
- **Services talk over HTTP.** The Order Service calls the User and Product Services to check an order before saving it.
- **Service discovery by name.** Services find each other and their databases by service name (`user-service`, `products-db`, …), through the Docker Compose network locally and through Kubernetes DNS in the cluster.

### Placing an order

```mermaid
sequenceDiagram
    actor C as Client
    participant O as Order Service
    participant U as User Service
    participant P as Product Service
    participant DB as orders-db
    C->>O: POST /orders {user_id, product_id, quantity}
    O->>U: GET /users/{user_id}
    U-->>O: 200 user (or 404 → order rejected)
    O->>P: GET /products/{product_id}
    P-->>O: 200 product with price and stock (or 404 → order rejected)
    O->>O: check stock, total = price × quantity
    O->>DB: INSERT order
    O-->>C: 201 order
```

## Services

| Service | Port | Database | Owner | Status |
|---|---|---|---|---|
| User Service | 5000 | PostgreSQL 16 | Iatidel | ✅ Running in Compose and Kubernetes |
| Product Service | 5001 | MongoDB 7 | Ruchi |✅ Running in Compose and Kubernetes|
| Order Service | 5002 | PostgreSQL 16 | Sukrutha | ✅ Running in Compose and Kubernetes |

## Repository structure

```
shoplite-microservices/
├── user-service/          Flask app, Dockerfile, unit tests
├── product-service/       Flask app, Dockerfile, unit tests
├── order-service/         Flask app, Dockerfile, unit tests
├── tests/                 Integration and end-to-end tests
├── db/                    users-init.sql and orders-init.sql: create the tables on first start
├── docker-compose.yml     Runs all services locally
├── .env.example           Template for local passwords
├── k8s/                   Kubernetes manifests (see k8s/README.md)
│   └── security/          HPA, RBAC and Network Policies
└── .github/workflows/     CI/CD pipeline
```

## Quick start (Docker Compose)

**You need:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) and Git.

```bash
git clone https://github.com/RuchiHP/shoplite-microservices.git
cd shoplite-microservices

# 1. Create your local passwords file (never committed)
cp .env.example .env          # Windows: copy .env.example .env
#    then edit .env and change the passwords

# 2. Build and start everything
docker compose up --build -d

# 3. Check it is running
docker compose ps
```

All 6 containers should be **Up**, and `users-db` and `orders-db` should show **(healthy)**. To stop, run `docker compose down`. Add `-v` to also delete the database data.

## API reference

### User Service – `http://localhost:5000`

| Method | Path | Body | Responses |
|---|---|---|---|
| GET | `/health` | – | 200 `{"status": "healthy"}` |
| POST | `/users/register` | `username`, `email`, `password` | 201 created · 400 missing field · 409 email already registered |
| POST | `/users/login` | `email`, `password` | 200 login successful · 400 missing field · 401 wrong email or password |
| GET | `/users/{id}` | – | 200 user · 404 not found |

Passwords are stored hashed and are never returned.

### Product Service – `http://localhost:5001`

| Method | Path | Body | Responses |
|---|---|---|---|
| GET | `/health` | – | 200 `{"status": "ok"}` |
| GET | `/products` | – | 200 list of products |
| POST | `/products` | `name`, `price` (required), `description`, `stock` | 201 created · 400 missing or invalid field |
| GET | `/products/{id}` | – | 200 product · 400 invalid id · 404 not found |

### Order Service – `http://localhost:5002`

| Method | Path | Body | Responses |
|---|---|---|---|
| GET | `/health` | – | 200 `{"status": "healthy"}` |
| POST | `/orders` | `user_id`, `product_id`, `quantity` (default 1) | 201 created · 400 bad input · 404 user or product not found · 409 not enough stock · 503 a service is down |
| GET | `/orders/{id}` | – | 200 order · 404 not found |
| GET | `/orders?user_id={id}` | – | 200 list of that user's orders |

### Example requests

```bash
curl http://localhost:5000/health

curl -X POST http://localhost:5000/users/register \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","email":"alice@test.com","password":"secret123"}'

curl -X POST http://localhost:5001/products \
  -H "Content-Type: application/json" \
  -d '{"name":"Laptop","price":999.99,"description":"Test laptop","stock":5}'

curl -X POST http://localhost:5002/orders \
  -H "Content-Type: application/json" \
  -d '{"user_id":1,"product_id":"<id from the product above>","quantity":2}'
```

In Windows PowerShell:

```powershell
$body = @{ username = "alice"; email = "alice@test.com"; password = "secret123" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:5000/users/register -ContentType "application/json" -Body $body
```

## Tests

| Type | Where | What it checks |
|---|---|---|
| Unit | `user-service/`, `product-service/`, `order-service/` | Each service on its own, with its database and the other services faked |
| Integration | `tests/test_integration.py` | The Order Service calling the real User and Product Services |
| End-to-end | `tests/test_e2e.py` | Register → log in → add product → place order → read it back |

```bash
# Unit tests (run inside each service folder)
pip install -r requirements.txt
pip install -r requirements-dev.txt   # if the folder has one
pytest -v

# Integration + end-to-end tests (start everything first with docker compose up --build -d)
pip install -r tests/requirements.txt
pytest tests -v
```

The CI pipeline runs the unit tests on every pull request, and the integration and end-to-end tests against the live Kubernetes cluster after every deploy.

## Kubernetes

The `k8s/` folder has Deployments, Services, ConfigMaps, Secrets (template) and PersistentVolumeClaims for every service and database, plus:

- **HPA** – scales `user-service` from 1 to 3 pods at 50% CPU
- **RBAC** – `user-service-sa` service account with read-only access to ConfigMaps
- **Network Policies** – deny all incoming traffic by default, then allow only service → its own database, and clients → the APIs
- **Rolling updates** – new pods come up before old ones go, so there is no downtime

Step-by-step instructions for Minikube are in **[k8s/README.md](k8s/README.md)**.

## CI/CD

`.github/workflows/ci-cd.yml` runs on GitHub Actions:

| Stage | Runs on | What it does |
|---|---|---|
| Test | every PR and push | installs dependencies, checks the code compiles, runs pytest |
| Build | every PR and push | builds the Docker images |
| Deploy | push to `main` | creates a Kubernetes cluster (kind), deploys all manifests, runs the integration and end-to-end tests, then performs a rolling update and shows the rollout history |

## Security practices

- Containers run as a **non-root user**.
- **No passwords in code or Git.** They come from `.env` locally and from Kubernetes Secrets in the cluster, and both are in `.gitignore`.
- Passwords are **hashed** before they are stored.
- **RBAC** and **Network Policies** limit what each service can access.

## Team

| Member | Responsibility |
|---|---|
| Iatidel Akik | User Service, PostgreSQL, HPA, RBAC, Network Policies |
| Ruchiben Patel | Product Service, MongoDB, Dockerfile, unit tests, monitoring and logging |
| Sukrutha Srirangam | Order Service, Docker Compose, GitHub repo, Kubernetes manifests, CI/CD, integration and end-to-end tests |

## Project plan

- [x] Design and GitHub repository setup
- [x] User Service with PostgreSQL, Dockerfile and unit tests
- [x] Docker Compose setup
- [x] Kubernetes manifests, HPA, RBAC and Network Policies
- [x] CI/CD pipeline (GitHub Actions)
- [x] Product Service Dockerfile and full Compose run
- [x] Order Service with service-to-service calls
- [x] Integration and end-to-end tests in CI
- [x] Monitoring (Prometheus + Grafana) and centralized logging (Loki + Fluent Bit)
- [ ] Final presentation
