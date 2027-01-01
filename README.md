# RansomShield AI

**RansomShield AI** is a multi-tenant **company ransomware risk assessment, prevention planning, incident tracking, and recovery guidance platform**. It helps organisations evaluate security controls across six core domains, test employee awareness privately, prioritise rule-based remediation actions, and follow safe recovery checklists.

> **Scope & Safety Notice:** RansomShield AI is a readiness and response guidance platform — **not** an antivirus product. It does not run AI/ML models, check file hashes/URLs, upload files, send emails, generate PDFs, or scan/delete/decrypt files.

---

## Tech Stack
- **Frontend (`frontend/`):** React 19, TypeScript, Vite, Tailwind CSS v4, React Router, Axios, `lucide-react`, ESLint
- **Backend (`backend/`):** Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, `pydantic-settings`, `pyjwt`, `pwdlib[argon2]`, `psycopg`, `pytest`
- **Database & Tooling:** PostgreSQL 16, Docker Compose, GitHub Actions CI

---

## System Architecture

```mermaid
flowchart LR
  User["Company User (Admin / Security Officer / Employee)"] --> UI["React + TypeScript + Tailwind UI (Vite :5173)"]
  UI -- "Axios + Bearer JWT" --> API["FastAPI Backend (:8000)"]
  API -- "Argon2 + PyJWT + RBAC + Tenant Filter" --> Services["Risk Engine & Rule-Based Recommendations"]
  API --> ORM["SQLAlchemy 2.0 + Alembic"]
  Services --> ORM
  ORM --> DB[("PostgreSQL 16")]
```

### Assessment-to-Recovery Workflow

```mermaid
flowchart TD
  A["1. Register Company & Admin"] --> B["2. Add Users (Admin / Officer / Employee)"]
  B --> C["3. Assign & Submit Assessments (Org + Awareness)"]
  C --> D["4. Calculate Deterministic Risk Report (1-25)"]
  D --> E["5. Generate Recommendations (Score >= 5)"]
  E --> F["6. Track Incidents & Safe Recovery Checklist"]
  F --> G["7. Monitor Live Company Dashboard"]
```

---

## API Summary

| Module | Method & Path | Roles | Purpose |
| --- | --- | --- | --- |
| **Health** | `GET /api/health` | Public | Service & version health check |
| **Auth** | `POST /api/auth/register` | Public | Register company workspace + initial `admin` |
| **Auth** | `POST /api/auth/login` | Public | Verify Argon2 password & issue short-lived JWT |
| **Auth** | `GET /api/auth/me` | Authenticated | Return current user & company details |
| **Users** | `GET /api/users` | `admin` | List users in own company |
| **Users** | `POST /api/users` | `admin` | Create user with temporary password |
| **Users** | `PATCH /api/users/{id}/deactivate` | `admin` | Deactivate user & revoke access |
| **Assessments** | `POST /api/questions/seed` | `admin`, `security_officer` | Seed 18 org + 6 awareness questions (idempotent) |
| **Assessments** | `GET /api/questions` | Authenticated | List active questions (role-filtered) |
| **Assessments** | `POST /api/assessments` | `admin`, `security_officer` | Assign organisation or awareness assessment |
| **Assessments** | `GET /api/assessments` | Authenticated | List company assessments (employee: awareness only) |
| **Assessments** | `GET /api/assessments/{id}` | Authenticated | View assessment, questions & caller's own answers |
| **Assessments** | `POST /api/assessments/{id}/submit` | Authenticated | Submit validated answers (`yes/partial/no/not_sure` or `correct/wrong`) |
| **Risk Engine** | `GET /api/risk/summary` | `admin`, `security_officer` | List assessments with risk scores |
| **Risk Engine** | `POST /api/risk/assessments/{id}/calculate` | `admin`, `security_officer` | Compute & save `risk_results` + overall score |
| **Risk Engine** | `GET /api/risk/assessments/{id}` | `admin`, `security_officer` | Fetch saved risk report with explanations |
| **Recommendations** | `POST /api/recommendations/assessments/{id}/generate` | `admin`, `security_officer` | Generate rule-based actions for scores `>= 5` |
| **Recommendations** | `GET /api/recommendations` | `admin`, `security_officer` | Filter & list remediation actions |
| **Recommendations** | `PATCH /api/recommendations/{id}` | `admin`, `security_officer` | Update owner, priority, status, due date |
| **Incidents** | `POST /api/incidents` | Authenticated | Report suspected ransomware incident |
| **Incidents** | `GET /api/incidents` | Authenticated | List incidents (employee: own reported only) |
| **Incidents** | `GET /api/incidents/{id}` | Authenticated | View incident details |
| **Incidents** | `PATCH /api/incidents/{id}` | `admin`, `security_officer` | Update status (`open -> contained -> recovering -> resolved`) |
| **Dashboard** | `GET /api/dashboard/summary` | Authenticated | Role- & tenant-scoped executive/personal summary |

---

## Quick Start

### Option A — Full Docker Compose Stack
```powershell
Copy-Item .env.example .env
docker compose up --build
```
- Frontend: `http://localhost:5173`
- Backend API & Swagger Docs: `http://localhost:8000/docs`

### Option B — Local Development (Windows PowerShell)
1. **Start PostgreSQL:**
   ```powershell
   Copy-Item .env.example .env
   docker compose up -d db
   ```
2. **Backend Setup, Migrations & Synthetic Demo Data:**
   ```powershell
   cd backend
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\alembic.exe upgrade head
   .\.venv\Scripts\python.exe -m app.db.seed_demo_company
   .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
   ```
3. **Frontend Setup:**
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

See [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) for the full live walkthrough and synthetic demo account credentials.

---

## Testing, Linting & CI
GitHub Actions (`.github/workflows/ci.yml`) automatically runs all checks on pushes and PRs to `develop` and `main`:

```powershell
# Backend unit, boundary, security & end-to-end tests
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend lint, TypeScript check & production build
cd frontend
npm run lint
npm run build
```

## License
This project is licensed under the [MIT License](LICENSE).
