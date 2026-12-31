# Habit & Streak Tracker (Flask + Docker + Kubernetes)

A full-stack Habit & Streak Tracker built with Python Flask, SQLite, and Jinja2, containerized with Docker and deployed on Kubernetes (Minikube) on AWS EC2.

## Run Locally with Docker
```bash
docker build -t habit-tracker:v1 .
docker run -d -p 5000:5000 --name habit-container habit-tracker:v1
```

## Deploy on Kubernetes (Minikube)
```bash
minikube image load habit-tracker:v1
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
kubectl port-forward service/habit-service 8080:5000 --address=0.0.0.0
```
