# ShopLite screenshots

Evidence that each part of the project works. Screenshots are grouped by topic.

## Docker Compose

| Screenshot | What it shows |
|---|---|
| [compose-all-6-containers.png](01-docker-compose/compose-all-6-containers.png) | `docker compose up --build -d` and `docker compose ps`: 3 services and 3 databases running, both PostgreSQL databases healthy |
| [users-db-init-script.png](01-docker-compose/users-db-init-script.png) | PostgreSQL runs `db/users-init.sql` on first start and creates the users table |
| [users-table.png](01-docker-compose/users-table.png) | The users table created by the init script (`\d users`) |

## Services and APIs

| Screenshot | What it shows |
|---|---|
| [user-register-201.png](02-services/user-register-201.png) | User Service: `POST /users/register` returns 201 Created |
| [user-register-400.png](02-services/user-register-400.png) | User Service: a missing field returns 400 |
| [product-post-201.png](02-services/product-post-201.png) | Product Service: `POST /products` returns 201 Created (Postman) |
| [product-missing-fields-400.png](02-services/product-missing-fields-400.png) | Product Service: missing fields return 400 (Postman) |
| [product-unknown-id-404.png](02-services/product-unknown-id-404.png) | Product Service: unknown id returns 404 (Postman) |
| [product-unit-tests.png](02-services/product-unit-tests.png) | Product Service: 8 unit tests pass (pytest + mongomock) |
| [order-placed-compose.png](02-services/order-placed-compose.png) | Order Service in Docker Compose: order saved with the price from the Product Service; unknown user returns 404 |

## Kubernetes (Minikube)

| Screenshot | What it shows |
|---|---|
| [user-service-manifest.png](03-kubernetes/user-service-manifest.png) | `k8s/user-service.yaml`: service account, Secret, CPU request and health probes |
| [register-in-kubernetes.png](03-kubernetes/register-in-kubernetes.png) | Register in Kubernetes: 201 Created |
| [hpa-scaling.png](03-kubernetes/hpa-scaling.png) | HPA: CPU at 316% (target 50%), user-service scales from 1 to 3 pods |
| [network-policy-users-db.png](03-kubernetes/network-policy-users-db.png) | Network Policy: a stranger pod cannot reach users-db (connection timed out) |
| [rbac-check.png](03-kubernetes/rbac-check.png) | RBAC: user-service-sa can read ConfigMaps but not Secrets |
| [order-in-minikube.png](03-kubernetes/order-in-minikube.png) | Order Service on Minikube: `POST /orders` returns 201, total 1999.98 |
| [network-policy-orders-db.png](03-kubernetes/network-policy-orders-db.png) | Network Policy: a stranger pod cannot reach orders-db |
| [all-pods-running.png](03-kubernetes/all-pods-running.png) | `kubectl get pods`: all 7 pods running |

## CI/CD and Git workflow

| Screenshot | What it shows |
|---|---|
| [pull-requests.png](04-ci-cd/pull-requests.png) | Pull requests: every change is reviewed before it reaches main |
| [pipeline-green.png](04-ci-cd/pipeline-green.png) | GitHub Actions on main: unit tests for all 3 services, build and deploy all green |
| [deploy-steps.png](04-ci-cd/deploy-steps.png) | Deploy job steps: kind cluster, images, secrets, manifests, tests, rolling update |
| [integration-e2e-tests.png](04-ci-cd/integration-e2e-tests.png) | 5 integration and end-to-end tests pass against the live Kubernetes cluster |
| [rolling-update.png](04-ci-cd/rolling-update.png) | Rolling update with no downtime: new pods start before old ones stop, rollout history shows revision 2 |

## Monitoring and logging

| Screenshot | What it shows |
|---|---|
| [grafana-dashboard.png](05-monitoring-logging/grafana-dashboard.png) | Grafana ShopLite dashboard after test traffic: request spike and 404 errors |
| [prometheus-targets.png](05-monitoring-logging/prometheus-targets.png) | Prometheus discovers the service pods automatically (targets UP) |
| [loki-logs-explore.png](05-monitoring-logging/loki-logs-explore.png) | Grafana Explore: product-service logs from Loki, filtered by "/products" |
| [order-service-metrics.png](05-monitoring-logging/order-service-metrics.png) | Order Service `/metrics`: request counts and response times per endpoint and status |
| [order-metrics-pr.png](05-monitoring-logging/order-metrics-pr.png) | PR #16: Order Service metrics merged with all checks passing |
