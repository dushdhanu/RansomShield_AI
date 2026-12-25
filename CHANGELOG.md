# Changelog

All notable changes to **RansomShield AI** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- Initial repository structure, Docker Compose configuration, and `.env.example`.
- FastAPI backend scaffold with `/api/health`, CORS configuration, and `pytest` setup.
- React + TypeScript + Vite + Tailwind CSS frontend scaffold with routing and shared layout.
- PostgreSQL SQLAlchemy models and initial Alembic migration (`organisations`, `users`, `assessments`, `questions`, `answers`, `risk_results`, `recommendations`, `incidents`, `audit_logs`).
- Organisation and admin registration, Argon2 password hashing, short-lived JWT authentication, backend RBAC, login/register pages, and protected frontend routes.
- Admin user management (create users with temporary password, list organisation users, deactivate users) with tenant isolation and permission tests.
- Repository templates and documentation (`LICENSE`, `CONTRIBUTING.md`, `CHANGELOG.md`, PR template, `docs/`, `.github/workflows/`).
