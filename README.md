# AI Personal Finance Coach MVP (Hackathon)

FastAPI asosida bir kunda demo qilish uchun tayyorlangan MVP:

- Auth (`register/login`)
- Transaction import va AI-like categorization
- Dashboard summary
- Weekly report
- AI insights (rule-based + optional OpenAI refine)
- AI chat coach (`/ai/chat`)
- Goals
- Budgets + overspending alerts
- Salary mode + auto save
- One-click full demo flow (`/demo/run`)
- Admin analytics

## 1) Tez ishga tushirish

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m app.db.seed
uvicorn app.main:app --reload
```

Swagger: `http://127.0.0.1:8000/docs`
Demo UI: `http://127.0.0.1:8000/`

## 1.1) Docker bilan ishga tushirish

```bash
copy .env.example .env
docker compose up --build
```

## 1.2) Tez demo flow (UI)

1. `Login`
2. `Run Full Demo`
3. Home tabda KPI + trend chart
4. Analytics tabda pie chart + alert history
5. AI tabda `Ask AI Coach`

## 2) Demo user

- phone: `+998901234567`
- password: `demo1234`

Seed script shu userni `admin=true` qiladi.

## 3) API qisqa yo'l xaritasi

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `POST /api/v1/transactions`
- `GET /api/v1/transactions`
- `POST /api/v1/transactions/import-demo`
- `GET /api/v1/analytics/dashboard`
- `GET /api/v1/analytics/weekly-report`
- `POST /api/v1/analytics/weekly-report/generate`
- `POST /api/v1/analytics/insights/generate`
- `GET /api/v1/analytics/insights`
- `POST /api/v1/analytics/alerts/check`
- `GET /api/v1/analytics/alerts`
- `GET /api/v1/analytics/alerts/history`
- `POST /api/v1/goals`
- `GET /api/v1/goals`
- `POST /api/v1/goals/{goal_id}/top-up`
- `POST /api/v1/planning/budgets`
- `GET /api/v1/planning/budgets`
- `POST /api/v1/planning/auto-save`
- `GET /api/v1/planning/auto-save`
- `POST /api/v1/planning/salary-mode`
- `POST /api/v1/ai/chat`
- `POST /api/v1/demo/run`
- `GET /api/v1/analytics/admin/stats` (admin only)

## 3.1) Postman collection

Collection file: `postman/AI-Personal-Finance-Coach.postman_collection.json`

Tartib:
1. Auth - Register
2. Auth - Login (token auto saqlanadi)
3. Demo - Run Full
4. Qolgan endpointlar

## 4) Architecture (MVP)

```text
Client (Mobile/Web)
  -> FastAPI (single service for hackathon speed)
      - Auth
      - Transaction & Categorization
      - Analytics / Reports
      - Goal & Planning
      - Insight Engine
  -> SQLite (can replace with PostgreSQL via DATABASE_URL)
```

## 5) Productionga olib chiqish uchun keyingi qadamlar

1. PostgreSQL + Alembic migration.
2. Redis + Celery/BullMQ for heavy background jobs.
3. Rate-limit + refresh token + device binding.
4. Centralized logs/metrics/tracing.
5. React Native/Web UI integration.
