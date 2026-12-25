# RansomShield AI

**RansomShield AI** is a university cybersecurity web application for **ransomware risk assessment, prevention guidance, employee awareness, and recovery checklists**. It is a prototype assessment and readiness platform — **not** an antivirus product.

## Tech Stack
- **Frontend (`frontend/`):** React, TypeScript, Vite, Tailwind CSS, React Router, Axios, `lucide-react`
- **Backend (`backend/`):** Python 3.12, FastAPI, SQLAlchemy, Alembic, `pydantic-settings`, `pyjwt`, `pwdlib[argon2]`, `psycopg`, `pytest`
- **Database & Tooling:** PostgreSQL 16, Docker Compose, GitHub Actions

## Repository Structure
```text
RansomShield_AI/
├── .github/
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── workflows/
├── backend/              # FastAPI application, SQLAlchemy models, Alembic migrations, pytest suite
├── docs/                 # Project documentation
├── frontend/             # React + TypeScript + Vite + Tailwind CSS application
├── .env.example          # Environment variable template (copy to .env locally)
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── PROGRESS.md
├── PROJECT_RULES.md
└── docker-compose.yml
```

## Quick Start (Local Development)

### 1. Environment Variables
Copy `.env.example` to `.env` and update values for your local environment (never commit `.env`):
```powershell
Copy-Item .env.example .env
```

### 2. Start PostgreSQL (Docker Compose)
Make sure Docker Desktop is running, then start PostgreSQL:
```powershell
docker compose up -d db
```

### 3. Backend Setup & Migrations
```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
- Health check: `http://localhost:8000/api/health`
- API docs (Swagger): `http://localhost:8000/docs`

### 4. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
- Web app: `http://localhost:5173`

## Running Tests & Builds
- **Backend (`pytest`):**
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe -m pytest -v
  ```
- **Frontend (TypeScript + Vite build):**
  ```powershell
  cd frontend
  npm run build
  ```

## License
This project is licensed under the [MIT License](LICENSE).
