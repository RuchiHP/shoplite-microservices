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
