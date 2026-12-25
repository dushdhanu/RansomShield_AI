# Project Rules — RansomShield AI

## 1. Project Overview
**RansomShield AI** is an individual university cybersecurity web application for ransomware risk assessment, prevention, and recovery guidance. It is not an antivirus product.

## 2. Technology Stack
- **Frontend (`frontend/`):** React, TypeScript, Vite, Tailwind CSS, React Router, Axios, `lucide-react`
- **Backend (`backend/`):** Python 3.12, FastAPI, SQLAlchemy, Alembic, `pydantic-settings`, `pyjwt`, `pwdlib[argon2]`, `psycopg`, `pytest`
- **Database & Tooling:** PostgreSQL, Docker Compose, GitHub Actions

## 3. User Roles
- `admin`
- `security_officer`
- `employee`

## 4. Out of Scope
The following features are explicitly excluded:
- AI / machine learning models
- URL or file hash checking
- Sending emails
- PDF report generation
- File uploads
- Scanning, deleting, or decrypting files

## 5. Risk Scoring Rules
> **Note:** These are prototype rules for a university project, not a certified security standard.

### Category Impact Weights
| Category | Impact (1–5) |
| --- | --- |
| `backup` | 5 |
| `access_mfa` | 5 |
| `patching` | 4 |
| `endpoint` | 4 |
| `incident_response` | 4 |
| `awareness` | 3 |

### Answer Weakness Values
- **Organisation assessment answers:**
  - `yes` = `0` weak
  - `partial` = `0.5` weak
  - `no` or `not_sure` = `1` weak
- **Employee awareness answers:**
  - `correct` = `0` weak
  - `wrong` = `1` weak

### Calculation Formula
- `likelihood = 1 + floor(4 * weak / total + 0.5)`
- `score = likelihood * impact`
- **Overall risk score:** highest category score

### Risk Levels
| Score Range | Risk Level |
| --- | --- |
| 1–4 | Low |
| 5–9 | Medium |
| 10–16 | High |
| 17–25 | Critical |

## 6. Security Rules
- Store passwords hashed (Argon2 via `pwdlib[argon2]`).
- Use short-lived JWT tokens (`pyjwt`).
- Enforce all role and permission checks on the backend.
- Strict tenant isolation: users may only see data belonging to their own organisation.
- Strict privacy for employees: employees may only see their own answers.
- Keep secrets in `.env` only — never commit secrets to Git.
- Use labelled synthetic demo data only.

## 7. Development Workflow
1. Always read `PROJECT_RULES.md` and `PROGRESS.md` first before starting any task.
2. Work only on the requested day/task.
3. Show a short plan and wait for `"ok"` before making changes.
4. Work on a `feature/<name>` branch created from `develop`.
5. Run the code and tests yourself — never claim something works without running it.
6. Ask for permission before deleting data or files, force-pushing, or running `docker compose down -v`.
7. After each task, report:
   - What was built
   - Files changed
   - How to test
   - Suggested commit message
8. Update `PROGRESS.md` after each task.
9. Commit and push only when explicitly instructed.
10. **Language:** Explain to the user in simple Singlish; write all code, comments, documentation, and commit messages in English.

### Workflow for Each Branch Task
Workflow for each branch task: update `develop` first; create the named branch from `develop` (if it exists, use it and merge `develop` into it). Show a short plan and wait for `"ok"`. Build only that task, run tests, and explain in simple Singlish how I can check it. After I say `"done"`, update `PROGRESS.md`, commit, push and give me the pull request link into `develop`.
