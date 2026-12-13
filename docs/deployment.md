# FoundStack — Deployment Guide

## 1. Local & Containerized PostgreSQL + pgvector Setup
Start PostgreSQL 16 with `pgvector` using Docker Compose:
```bash
docker compose up -d
```
Set `DATABASE_URL` in `.env`:
```env
DATABASE_URL=postgresql+psycopg://foundstack:foundstack_pass@localhost:5432/foundstack
```
Run Alembic migrations (automatically enables `vector` extension and Row-Level Security policies on PostgreSQL):
```bash
cd backend
python -m alembic upgrade head
```

## 2. Managed Production Deployment
- **Database:** Provision Managed PostgreSQL 16 (Supabase, Neon, Render PostgreSQL, or AWS RDS) with `pgvector`.
- **Backend (FastAPI):**
  - Build command: `pip install -r requirements.txt && python -m alembic upgrade head`
  - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
  - Environment variables: `FOUNDSTACK_ENV=production`, `SECRET_KEY=<64-char-random>`, `DATABASE_URL=<postgres-url>`, `OPENAI_API_KEY` / `GEMINI_API_KEY`.
- **Frontend (Next.js):**
  - Build command: `npm ci && npm run build`
  - Start command: `npm run start`
  - Environment variables: `NEXT_PUBLIC_API_URL=https://api.your-foundstack-domain.com`
