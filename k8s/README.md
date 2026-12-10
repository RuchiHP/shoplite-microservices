# ShopLite on Kubernetes (Minikube)

| File | What it creates |
|---|---|
| `secrets.example.yaml` | Template for the passwords (copy to `secrets.yaml`, which is git-ignored) |
| `users-db.yaml` | PostgreSQL: ConfigMaps, volume, Deployment, ClusterIP Service `users-db:5432` |
| `user-service.yaml` | User Service: ConfigMap, Deployment (2 pods, rolling update), NodePort Service `30500` |
| `products-db.yaml` | MongoDB: volume, Deployment, ClusterIP Service `products-db:27017` |
| `product-service.yaml` | Product Service: ConfigMap, Deployment, NodePort Service `30501` |
| `orders-db.yaml` | PostgreSQL for orders: ConfigMaps, volume, Deployment, ClusterIP Service `orders-db:5432` |
| `order-service.yaml` | Order Service: ConfigMap (incl. the other services' URLs), Deployment (2 pods), NodePort Service `30502` |
| `order-network-policies.yaml` | Lets order-service reach orders-db, and clients reach order-service |
| `product-network-policies.yaml` | Lets product-service reach products-db, and clients reach product-service, under the default-deny policy |
| `security/` | HPA, RBAC (incl. `user-service-sa`) and Network Policies (Iatidel) |

## Run it

```
minikube start --cni=calico                  # Calico makes Network Policies actually apply
minikube addons enable metrics-server        # needed by the HPA

# Build the images inside Minikube so the cluster can find them
minikube image build -t shoplite/user-service:1.0 ./user-service
minikube image build -t shoplite/product-service:1.0 ./product-service
minikube image build -t shoplite/order-service:1.0 ./order-service

# Passwords (first time only): copy the template, then edit secrets.yaml
copy k8s\secrets.example.yaml k8s\secrets.yaml

kubectl apply -f k8s/secrets.yaml
kubectl apply -f k8s/security/               # service account first, then the apps
kubectl apply -f k8s/product-network-policies.yaml -f k8s/order-network-policies.yaml
kubectl apply -f k8s/users-db.yaml -f k8s/products-db.yaml -f k8s/orders-db.yaml
kubectl apply -f k8s/user-service.yaml -f k8s/product-service.yaml -f k8s/order-service.yaml

kubectl get pods                             # wait until all are Running and 1/1 Ready
```

## Test it

```
minikube service user-service --url          # prints the URL to call
minikube service product-service --url
minikube service order-service --url
```
Then call `<url>/health`, `<url>/users/register`, `<url>/products`, `<url>/orders` from Postman or PowerShell.

## Rolling update demo

```
minikube image build -t shoplite/user-service:1.1 ./user-service
kubectl set image deployment/user-service user-service=shoplite/user-service:1.1
kubectl rollout status deployment/user-service
```

## Monitoring (Prometheus + Grafana)

```
kubectl apply -f k8s/monitoring/
kubectl get pods -n monitoring

kubectl port-forward -n monitoring svc/prometheus 9090:9090   # http://localhost:9090/targets
kubectl port-forward -n monitoring svc/grafana 3000:3000      # http://localhost:3000 (admin / admin the first time)
```

Dashboard: **Dashboards → ShopLite → ShopLite Services** (pods up, requests per second, 4xx/5xx errors, 95th-percentile response time, memory).

A service is monitored when its app exposes `/metrics` (`prometheus-flask-exporter`) and its pod template has the `prometheus.io/scrape`, `prometheus.io/port` and `prometheus.io/path` annotations. Prometheus runs in its own `monitoring` namespace and its RBAC Role only lets it read pods in `default`.
## Centralized logging (Loki + Fluent Bit)

Fluent Bit runs as a DaemonSet, reads the container logs of every pod in `default`, adds the pod name and `app` label, and sends them to Loki. Grafana already has Loki as a data source. It is deployed with the same `kubectl apply -f k8s/monitoring/`.

- Dashboard: **ShopLite Services → Logs from all ShopLite pods (Loki)**
- Search: **Explore → Loki → Code**, for example `{app="product-service"} |= "/products"` or `{job="fluent-bit"} |= " 500 "`

Fluent Bit's RBAC Role only lets it read pods in `default`, and it mounts the node's `/var/log` read-only.