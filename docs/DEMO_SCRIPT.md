# RansomShield AI — Live Demo Script

This walkthrough uses **labelled synthetic demo data** (`Apex Logistics Ltd (Synthetic Demo)`) to demonstrate all company platform features end to end.

## 1. Prepare Demo Environment
```powershell
# Start PostgreSQL (with Docker Desktop running)
docker compose up -d db

# Apply Alembic migrations and seed synthetic company demo data
cd backend
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m app.db.seed_demo_company

# Start Backend (port 8000)
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
In a second terminal:
```powershell
cd frontend
npm run dev
```

## 2. Synthetic Demo Accounts (Password: `DemoPassword123!`)
| Role | Email | Capabilities Shown |
| --- | --- | --- |
| `admin` | `admin@apex-demo.local` | Full dashboard, user management, risk report, prevention plan, incidents |
| `security_officer` | `officer@apex-demo.local` | Assessments, risk report, prevention plan, incident updates (no `/admin`) |
| `employee` | `employee@apex-demo.local` | Private awareness questionnaire, own reported incidents, recovery guide |

## 3. 5-Minute Live Demo Flow
1. **Login & Theme Toggle (`/login`):**
   - Demonstrate the **Eye** password show/hide button and **Light / Dark Mode** toggle.
   - Sign in as `admin@apex-demo.local`.
2. **Company Security Dashboard (`/`):**
   - Show live Overall Risk Score, Assessment Progress, Open Prevention Actions, Active Incidents, and user count.
3. **User Management (`/admin`):**
   - Create a new staff user with an auto-generated temporary password, copy it from the one-time banner, and demonstrate deactivating a user.
4. **Organisation Risk Assessment (`/assessment`) & Risk Report (`/risk-report`):**
   - Review the 6 security domains (`backup`, `access_mfa`, `patching`, `endpoint`, `incident_response`, `awareness`), recalculate the score, and highlight the deterministic formula and plain-English category explanations.
5. **Prevention & Recommendations (`/prevention`):**
   - Show rule-based recommendations generated only for categories with risk score `>= 5`. Update an item's **Owner**, **Due Date**, and **Status** (`in_progress`) and click **Save**.
6. **Incident Tracking (`/incidents`) & Recovery Playbook (`/recovery`):**
   - View the synthetic drill incident, transition status (`contained -> resolved`), then open **Recovery Playbook** to show the **"Guidance Only"** disclaimer and 4-phase interactive checklist.
7. **Employee Privacy & RBAC Check:**
   - Sign out and sign in as `employee@apex-demo.local`.
   - Confirm `/admin` and `/risk-report` are hidden/blocked, Dashboard shows only personal awareness & incident stats, and `/awareness` displays only the employee's own answers.
