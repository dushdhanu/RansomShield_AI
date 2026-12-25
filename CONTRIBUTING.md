# Contributing to RansomShield AI

Thank you for contributing to **RansomShield AI**. Please follow the workflow and standards below (see also `PROJECT_RULES.md`).

## Branching Workflow
1. Always update `develop` before starting work:
   ```bash
   git checkout develop
   git pull origin develop
   ```
2. Create a dedicated branch from `develop`:
   - `feature/<short-name>` for new features
   - `fix/<short-name>` for bug fixes
   - `docs/<short-name>` for documentation updates
3. Open a Pull Request into `develop` (never push directly to `main`).

## Commit Messages
Use clear English Conventional Commit messages, for example:
- `feat(auth): add JWT login and role checks`
- `fix(db): correct Alembic downgrade ordering`
- `docs: add local setup instructions to README`

## Running Checks Before Opening a PR
- **Backend tests:**
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe -m pytest -v
  ```
- **Frontend typecheck and build:**
  ```powershell
  cd frontend
  npm run build
  ```

## Security Guidelines
- Never commit `.env` files, real secrets, `node_modules/`, or `.venv/`.
- Enforce all authentication, role (`admin`, `security_officer`, `employee`), and tenant isolation (`organisation_id`) checks on the backend.
- Use labelled synthetic demo data only.
