# AgriAI — AI-Powered Pesticide & Fertilizer Recommendation System

Production-ready intelligent agricultural decision-support system with NAFDAC/FMARD regulatory compliance.

## Features

- Fertilizer recommendation via Random Forest + SHAP explainability
- Pest detection via CNN (MobileNetV2 transfer learning)
- Regulatory compliance engine (NAFDAC / FMARD Nigeria)
- JWT-secured REST API (FastAPI)
- Next.js 14 dashboard — mobile-first, PWA-ready
- Docker + Nginx deployment

## Quick Start

```bash
cp .env.example .env          # fill in secrets
docker-compose up --build
```

Frontend: http://localhost:3000  
API docs: http://localhost:8000/docs

## Laragon MySQL Setup

If you are using Laragon MySQL for the SQL database, the backend can connect using a MySQL URI. The app still reads this value from `POSTGRES_URL`.

1. Start Laragon and enable MySQL.
2. Create a new database and user. Example:
   - Database: `agri_db`
   - User: `agri`
   - Password: `password`
3. Copy `.env.example` to `.env` and update the database URL:

```env
POSTGRES_URL=mysql+pymysql://agri:password@127.0.0.1:3306/agri_db
MONGO_URL=mongodb://localhost:27017
MONGO_DB_NAME=agri_ai
SECRET_KEY=change-me-to-a-long-random-string
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
ALLOWED_ORIGINS=http://localhost:3000
NEXT_PUBLIC_API_URL=http://localhost:8000
```

4. Install backend dependencies and run migrations.

   Use Python 3.11 or 3.12 for the backend. The pest detection model is a
   TensorFlow/Keras `.h5` model, and TensorFlow may not provide wheels for
   newer Python releases such as Python 3.14.

```bash
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd backend
..\.venv\Scripts\python.exe -m alembic upgrade head
```

5. Start the backend and frontend locally:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

cd ../frontend
npm install
npm run dev
```

6. Open the app:
   - Frontend: `http://localhost:3000`
   - API docs: `http://localhost:8000/docs`

### Docker + Laragon MySQL Notes

If you run the backend in Docker but Laragon MySQL on the host machine, use `host.docker.internal` in the SQL URL:

```env
POSTGRES_URL=mysql+pymysql://agri:password@host.docker.internal:3306/agri_db
```

Also ensure MySQL accepts connections from the Docker host.

## Project Structure

```
agri-ai-system/
├── backend/          FastAPI app, ML engines, compliance module
├── frontend/         Next.js 14 app
├── nginx/            Reverse-proxy config
├── .github/          CI/CD workflows
└── docker-compose.yml
```

## Training Models

```bash
cd backend
pip install -r requirements.txt
python training/train_fertilizer.py
python training/train_pesticide.py
```

## Environment Variables

See `.env.example` for all required variables.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI, SQLAlchemy, PyMongo |
| AI/ML | scikit-learn, TensorFlow, SHAP, OpenCV |
| Database | PostgreSQL, MongoDB |
| Frontend | Next.js 14, Tailwind CSS |
| Infra | Docker, Nginx, GitHub Actions |

## Compliance

All AI recommendations are validated against the NAFDAC/FMARD regulatory database before reaching the user. Non-compliant substances are automatically replaced with approved alternatives and violations are logged.
