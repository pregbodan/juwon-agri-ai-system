# Deployment Guide

## Prerequisites

- Docker & Docker Compose
- Git
- A server (Ubuntu 22.04 recommended) OR cloud account (AWS/GCP/Azure)

---

## Local development

```bash
# 1. Clone and configure
git clone <your-repo-url> agri-ai-system
cd agri-ai-system
cp .env.example .env
# Edit .env — set SECRET_KEY to a long random string

# 2. Start all services
docker-compose up --build

# 3. Run DB migrations
docker-compose exec backend alembic upgrade head

# 4. Train models (optional — falls back to rule-based without models)
docker-compose exec backend python training/train_fertilizer.py
docker-compose exec backend python training/train_pesticide.py

# 5. Access
# Frontend:  http://localhost:3000
# API docs:  http://localhost:8000/docs
```

---

## Model training datasets

| Model | Dataset | Source |
|-------|---------|--------|
| Fertilizer RF | Fertilizer Prediction Dataset | https://www.kaggle.com/datasets/gdabhishek/fertilizer-prediction |
| Pesticide CNN | PlantVillage Disease Dataset  | https://www.kaggle.com/datasets/emmarex/plantdisease |

Download and place in `backend/data/`:
```
backend/data/
├── fertilizer_dataset.csv
└── PlantVillage/
    ├── Tomato_Early_blight/
    ├── Corn_Northern_Leaf_Blight/
    └── ...
```

---

## Production deployment (cloud VM)

```bash
# On your server
sudo apt update && sudo apt install -y docker.io docker-compose-plugin git
git clone <your-repo> /opt/agri-ai && cd /opt/agri-ai

# Set production secrets
cp .env.example .env
nano .env  # set SECRET_KEY, DB passwords, ALLOWED_ORIGINS

# Start
docker compose up -d

# Run migrations
docker compose exec backend alembic upgrade head

# SSL (Let's Encrypt — update nginx.conf first with your domain)
sudo apt install certbot
certbot certonly --standalone -d yourdomain.com
```

---

## CI/CD (GitHub Actions)

Set the following repository secrets in GitHub Settings → Secrets:

| Secret | Description |
|--------|-------------|
| `DEPLOY_HOST` | Your server IP or hostname |
| `DEPLOY_USER` | SSH username (e.g. `ubuntu`) |
| `DEPLOY_SSH_KEY` | Private SSH key for server access |

Push to `main` branch triggers: test → build → push Docker images → deploy.

---

## Environment variables reference

| Variable | Required | Description |
|----------|----------|-------------|
| `POSTGRES_URL` | ✅ | PostgreSQL connection string |
| `MONGO_URL` | ✅ | MongoDB connection string |
| `SECRET_KEY` | ✅ | JWT signing secret (min 32 chars) |
| `ALLOWED_ORIGINS` | ✅ | CORS allowed origins (comma-separated) |
| `NEXT_PUBLIC_API_URL` | ✅ | Backend URL visible to browser |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | ❌ | JWT expiry (default: 60) |

---

## API endpoints summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Create account |
| POST | `/api/v1/auth/login` | Get JWT token |
| GET  | `/api/v1/auth/me` | Current user |
| POST | `/api/v1/fertilizer/recommend` | Fertilizer recommendation |
| GET  | `/api/v1/fertilizer/history` | Fertilizer history |
| POST | `/api/v1/pesticide/detect` | Pest image detection |
| GET  | `/api/v1/pesticide/history` | Pesticide history |
| POST | `/api/v1/compliance/check` | Compliance validation |
| GET  | `/api/v1/compliance/violations` | Violation log (admin) |
| GET  | `/api/v1/dashboard/stats` | Dashboard statistics |
| GET  | `/api/v1/dashboard/history` | Full recommendation history |
| GET  | `/health` | Health check |

Full interactive docs: `http://localhost:8000/docs`
