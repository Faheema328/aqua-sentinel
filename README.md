# Aqua-Sentinel

**AI-powered urban water crisis detection, evidence analysis, and field response platform.**

Aqua-Sentinel fuses citizen water-issue complaints (parsed via NLP) with simulated IoT pressure/flow telemetry and a deterministic spatial-temporal correlation engine to surface explainable water anomaly incidents, enforce human-in-the-loop verification, and coordinate field team dispatch.

---

## Live Deployment
- **Frontend (Vercel):** https://aqua-sentinel-frontend.vercel.app
- **Backend API (Render):** https://aqua-sentinel-backend.onrender.com
- **Health Endpoint:** https://aqua-sentinel-backend.onrender.com/api/v1/health

---

## Key Features
- **Authority Command Dashboard:** Three-column operational layout with Signal Feed, interactive dark-themed Leaflet map (OpenStreetMap tiles), and Evidence Inspector.
- **Deterministic Incident Fusion & Explainability:** Combines geographic, temporal, symptom, and telemetry evidence into a transparent `0–100` Evidence Score alongside a separate Data Trust Score.
- **Human-in-the-Loop Verification & Dispatch:** Authorities verify AI-detected anomalies (`AI_DETECTED` -> `VERIFIED`) before dispatching field teams (`VERIFIED` -> `ASSIGNED`).
- **Field Dispatch Portal (`FieldApp`):** Role-gated view for `FIELD_TEAM` users to inspect assigned tickets, submit `INVESTIGATING` / `CONFIRMED` / `NO_ISSUE_FOUND` / `RESOLVED` updates, and view activity history in IST (`Asia/Kolkata`).
- **Citizen Complaint Submission:** Public complaint form with empty/whitespace validation and automatic NLP symptom extraction.
- **Demo Mode & Launch Demo:** Built-in scenario simulator (`Step 1`, `Step 2`, `Step 3`, `Reset`) clearly labeled as simulated demo data.
- **Authentication & RBAC:** Argon2 password hashing (`argon2-cffi`), JWT bearer tokens (`PyJWT`), persistent session restoration via `/api/v1/auth/me`, and role-based access control (`AUTHORITY`, `FIELD_TEAM`).

---

## Tech Stack
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS, Leaflet, Lucide Icons, `oxlint`
- **Backend:** Python 3.12, FastAPI, SQLAlchemy, Pydantic v2, Uvicorn, PyJWT, Argon2 (`argon2-cffi`), `pytest`
- **Database:** SQLite (local/dev) / PostgreSQL (`psycopg2-binary`)

---

## Local Setup

### 1. Backend (FastAPI on port `8000`)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```
Create `backend/.env` (Git-ignored) for local development:
```env
AQUA_ENV=development
AQUA_BOOTSTRAP_ADMIN_USER=authority_admin
AQUA_BOOTSTRAP_ADMIN_PASSWORD=<your-local-password>
AQUA_BOOTSTRAP_FIELD_USER=field_alpha
AQUA_BOOTSTRAP_FIELD_PASSWORD=<your-local-password>
AQUA_BOOTSTRAP_FIELD_TEAM=Team Alpha
```
Start the backend:
```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### 2. Frontend (Vite on port `5173`)
```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

---

## Testing & Verification Status
- **Backend (`pytest`):** 40/40 automated tests passing (auth/RBAC, CORS & rate limiting, dev bootstrap, fusion & sensors, NLP engine, production config, trust engine, complaint validation & field updates).
- **Frontend Lint (`npm run lint` / `oxlint`):** 0 errors.
- **Frontend Production Build (`npm run build`):** Passes (`tsc -b && vite build`).
- **Live Production (Unauthenticated):** Backend `/api/v1/health` (`200 ONLINE`), Vercel frontend (`200 OK`, `no-cache, no-store, must-revalidate`), dark OSM tiles, and desktop/mobile layouts verified.
- **Live Production (Authenticated):** Unverified from automated CI/chat because production credentials are private to the Render environment.
