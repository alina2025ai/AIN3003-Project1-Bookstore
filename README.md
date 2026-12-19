# AIN-3003 Project 1: Containerized Python (Flask) + MongoDB on Kubernetes

Bahçeşehir University - Artificial Intelligence Engineering Department  
Course: Database Systems and Cloud Computing (AIN-3003)

## Project Structure
- `app/app.py`: RESTful Flask API using PyMongo for CRUD operations on `BOOKSTORE.books`.
- `app/requirements.txt`: Python dependencies.
- `Dockerfile`: Container definition for the Flask application.
- `k8s/configmap.yaml`: Non-sensitive configuration (`MONGO_HOST`, `MONGO_PORT`, `MONGO_DB`).
- `k8s/secret.yaml`: MongoDB credentials (`admin` / `admin`).
- `k8s/mongodb-statefulset.yaml`: MongoDB StatefulSet, persistent volume, and ClusterIP/Headless Services.
- `k8s/flask-deployment.yaml`: Kubernetes Deployment for the Flask API.
- `k8s/flask-service.yaml`: NodePort Service exposing the Flask API.

## 1. Build and Push Docker Image
```bash
docker build -t alinagacemi/bookstore-flask:latest .
docker push alinagacemi/bookstore-flask:latest
```
Update `image:` in `k8s/flask-deployment.yaml` with your actual Docker Hub username.

## 2. Deploy MongoDB on Kubernetes
```bash
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.yaml
kubectl apply -f k8s/mongodb-statefulset.yaml
kubectl rollout status statefulset/mongodb
```

## 3. Deploy Flask Application on Kubernetes
```bash
kubectl apply -f k8s/flask-deployment.yaml
kubectl apply -f k8s/flask-service.yaml
kubectl rollout status deployment/bookstore-api
```

## 4. Verify Service Discovery & Test CRUD Endpoints
```bash
kubectl get pods,svc,statefulset,configmap,secret
kubectl port-forward svc/bookstore-api-service 5000:5000
```

Health check:
```bash
curl http://localhost:5000/health
```

Create a book (POST):
```bash
curl -X POST http://localhost:5000/books -H "Content-Type: application/json" -d '{"title":"Designing Data-Intensive Applications","author":"Martin Kleppmann","price":45,"stock":10}'
```

List all books (GET):
```bash
curl http://localhost:5000/books
```
