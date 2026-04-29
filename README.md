# FinGuard AI

**FinGuard AI is a full-stack fraud detection platform that combines machine learning, secure authentication, and real-time analytics to help teams identify suspicious financial activity before it becomes loss.**

## Live Demo

**Status:** Live

- Website: https://fin-guard-ai-alpha.vercel.app/

- Frontend: `http://localhost:3000`
- Backend API: `http://127.0.0.1:8000`
- Health: [`/health`](backend/app/main.py) and [`/db-health`](backend/app/main.py)

> The production frontend is live at the link above. Local addresses are kept here for development.

## Key Features

- **Real-time fraud detection** using an ML anomaly model that scores transactions instantly.
- **Executive dashboard** with live KPIs, fraud ratios, charts, and recent activity.
- **JWT-protected backend endpoints** for secure access control.
- **PostgreSQL persistence** through Supabase for durable transaction storage.
- **Graceful failure handling** so the app degrades cleanly when APIs or DB access are unstable.
- **Authentication-ready frontend** with Google sign-in support and protected routes.
- **Health monitoring endpoints** for uptime and database checks.
- **Transaction simulator** for live testing and demo flows.

## Tech Stack

### Frontend
- Next.js 16
- React 19
- TypeScript
- Tailwind CSS
- Recharts
- Firebase Auth

### Backend
- FastAPI
- Uvicorn
- Pydantic
- SQLAlchemy
- Python JWT (`python-jose`)
- Passlib + bcrypt

### Database
- PostgreSQL
- Supabase

### ML
- scikit-learn
- IsolationForest
- pandas
- NumPy
- joblib

## Architecture Overview

FinGuard AI follows a simple, production-friendly flow:

1. **User interaction** happens in the Next.js frontend.
2. **Requests** are sent to the FastAPI backend through a small API layer.
3. **Fraud scoring** is handled by the ML model.
4. **Results** are stored in PostgreSQL and returned to the UI.
5. **Authentication** is enforced with JWT on protected backend routes.
6. **Health endpoints** expose service and database status for quick monitoring.

### High-Level Flow

```text
Frontend (Next.js)
   → API Layer (Axios)
   → FastAPI Backend
   → ML Model (IsolationForest)
   → PostgreSQL (Supabase)
   → Dashboard / Alerts / Reports
```

## Screenshots

> Add your screenshots here once you capture the final UI.

- Dashboard overview
- Transactions monitoring page
- Fraud prediction workflow
- Light mode view
- Login / protected route flow

Example layout:

```md
![Dashboard](docs/screenshots/dashboard.png)
![Transactions](docs/screenshots/transactions.png)
![Light Mode](docs/screenshots/light-mode.png)
```

## Setup

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd FinGuard-AI
```

### 2. Backend setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create `backend/.env` from the example file and add your values:

```bash
copy .env.example .env
```

Required backend variables:

- `DATABASE_URL`
- `SECRET_KEY`
- `ACCESS_TOKEN_EXPIRE_MINUTES`

Start the API:

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 3. Frontend setup

```bash
cd ../frontend
npm install
copy .env.example .env.local
npm run dev
```

Required frontend variables:

- `NEXT_PUBLIC_FIREBASE_API_KEY`
- `NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN`
- `NEXT_PUBLIC_FIREBASE_PROJECT_ID`
- `NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET`
- `NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID`
- `NEXT_PUBLIC_FIREBASE_APP_ID`

### 4. Open the app

- Frontend: `http://localhost:3000`
- Backend: `http://127.0.0.1:8000`

## Why This Project Matters

Fraud detection systems are only useful if they are fast, reliable, and easy to act on.

FinGuard AI was built to demonstrate that a fraud platform can be both **technically sound** and **operationally usable**:

- It surfaces risk in real time instead of batch processing later.
- It stores transactions in a production-grade database instead of local files.
- It uses JWT authentication to protect backend access.
- It keeps the UI stable even when parts of the stack fail.
- It gives analysts a clear dashboard rather than raw model output.

This makes the project relevant to fintech, risk, compliance, and security teams that need practical detection, not just a model demo.

## What I Learned

- How to build a full-stack ML product instead of a standalone notebook.
- How to connect a FastAPI service to PostgreSQL with safe session handling.
- How to protect API routes with JWT-based authentication.
- How to make the frontend resilient to backend and config failures.
- How to design health checks and degraded states for long-running services.
- How to turn an ML prediction into a usable product workflow.

## Future Improvements

- Add Alembic migrations for schema versioning.
- Add role-based access control for analysts and admins.
- Add email or Slack alerts for high-risk detections.
- Add rate limiting and request throttling on sensitive endpoints.
- Add model versioning and experiment tracking.
- Add audit logs for all block actions and login events.
- Deploy the frontend and backend with production CI/CD.
- Add Prometheus/Grafana-style monitoring for uptime and API latency.

## Project Structure

```text
FinGuard-AI/
├── backend/
│   ├── app/
│   └── ml/
└── frontend/
    ├── app/
    ├── components/
    ├── context/
    ├── services/
    └── utils/
```

## Repository Notes

- Backend source: [`backend/app/main.py`](backend/app/main.py)
- Database session: [`backend/app/db/session.py`](backend/app/db/session.py)
- Frontend API client: [`frontend/services/api.ts`](frontend/services/api.ts)
- Dashboard UI: [`frontend/app/dashboard/page.tsx`](frontend/app/dashboard/page.tsx)

## License

MIT
