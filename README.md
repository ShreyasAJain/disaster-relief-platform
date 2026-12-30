# Disaster Relief Management Platform

Full-stack relief coordination platform built with **FastAPI**, **React (Vite)**, **PostgreSQL**, **JWT Authentication**, **AWS S3** media uploads, **Docker**, and **GitHub Actions CI/CD**.

## Features
- Role-based **JWT auth** (`coordinator` vs `volunteer`) with salted PBKDF2-SHA256 password hashing.
- REST APIs for managing relief resources and reporting live incidents.
- **AWS S3** upload support (`AWS_S3_BUCKET`) with automatic local fallback for development.
- Containerized backend + frontend (`docker-compose.yml`) and CI/CD workflow.

## Run Locally
```bash
# Backend
cd backend && pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend (new terminal)
cd frontend && npm install && npm run dev
```

## Run Tests
```bash
cd backend && pytest -v
```

## AWS Setup
- Set `DATABASE_URL` to your **AWS RDS PostgreSQL** endpoint.
- Set `AWS_S3_BUCKET` and `AWS_REGION` (e.g. `ap-south-1`) with least-privilege `s3:PutObject` IAM permissions.
