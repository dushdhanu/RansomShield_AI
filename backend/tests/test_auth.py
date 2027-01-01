from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token, hash_password
from app.db.session import get_db
from app.main import app
from app.models import AuditLog, Base, Organisation, User, UserRole


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_register_organisation_and_admin(client: TestClient, db_session: Session) -> None:
    response = client.post(
        "/api/auth/register",
        json={
            "organisation_name": "Cyber Shield University",
            "industry": "Education",
            "size_band": "51-250",
            "full_name": "Admin User",
            "email": "Admin@CyberShield.edu",
            "password": "StrongPassword123!",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "admin@cybershield.edu"
    assert body["user"]["role"] == "admin"
    assert body["organisation"]["name"] == "Cyber Shield University"

    stored_user = db_session.query(User).filter_by(email="admin@cybershield.edu").one()
    assert stored_user.password_hash != "StrongPassword123!"
    assert stored_user.password_hash.startswith("$argon2")

    audit_count = (
        db_session.query(AuditLog)
        .filter_by(action="auth.register_organisation")
        .count()
    )
    assert audit_count == 1


def test_register_rejects_duplicate_org_and_email(client: TestClient) -> None:
    payload = {
        "organisation_name": "Duplicate Test Org",
        "full_name": "First Admin",
        "email": "first@dup-org.local",
        "password": "StrongPassword123!",
    }
    first = client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    dup_org = client.post(
        "/api/auth/register",
        json={**payload, "email": "second@dup-org.local"},
    )
    assert dup_org.status_code == 409

    dup_email = client.post(
        "/api/auth/register",
        json={**payload, "organisation_name": "Another Org Name"},
    )
    assert dup_email.status_code == 409


def test_login_and_me_flow(client: TestClient) -> None:
    register_res = client.post(
        "/api/auth/register",
        json={
            "organisation_name": "Login Test Org",
            "full_name": "Login Admin",
            "email": "login@test-org.local",
            "password": "ValidPassword123!",
        },
    )
    assert register_res.status_code == 201

    bad_login = client.post(
        "/api/auth/login",
        json={"email": "login@test-org.local", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    good_login = client.post(
        "/api/auth/login",
        json={"email": "login@test-org.local", "password": "ValidPassword123!"},
    )
    assert good_login.status_code == 200
    token = good_login.json()["access_token"]

    unauth_me = client.get("/api/auth/me")
    assert unauth_me.status_code == 401

    auth_me = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert auth_me.status_code == 200
    assert auth_me.json()["user"]["email"] == "login@test-org.local"
    assert auth_me.json()["organisation"]["name"] == "Login Test Org"


def test_backend_role_check_enforced(client: TestClient, db_session: Session) -> None:
    org = Organisation(name="Role Check Org")
    db_session.add(org)
    db_session.flush()

    admin = User(
        organisation_id=org.id,
        email="admin@role-org.local",
        full_name="Org Admin",
        password_hash=hash_password("Password123!"),
        role=UserRole.ADMIN.value,
    )
    officer = User(
        organisation_id=org.id,
        email="officer@role-org.local",
        full_name="Security Officer",
        password_hash=hash_password("Password123!"),
        role=UserRole.SECURITY_OFFICER.value,
    )
    employee = User(
        organisation_id=org.id,
        email="employee@role-org.local",
        full_name="Staff Employee",
        password_hash=hash_password("Password123!"),
        role=UserRole.EMPLOYEE.value,
    )
    db_session.add_all([admin, officer, employee])
    db_session.commit()

    admin_token = create_access_token(
        user_id=admin.id, organisation_id=org.id, role=admin.role
    )
    officer_token = create_access_token(
        user_id=officer.id, organisation_id=org.id, role=officer.role
    )
    employee_token = create_access_token(
        user_id=employee.id, organisation_id=org.id, role=employee.role
    )

    assert (
        client.get(
            "/api/auth/admin-check",
            headers={"Authorization": f"Bearer {admin_token}"},
        ).status_code
        == 200
    )
    assert (
        client.get(
            "/api/auth/admin-check",
            headers={"Authorization": f"Bearer {officer_token}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/auth/admin-check",
            headers={"Authorization": f"Bearer {employee_token}"},
        ).status_code
        == 403
    )


def test_login_role_selector_validation(
    client: TestClient, db_session: Session
) -> None:
    org = Organisation(name="Role Login Org")
    db_session.add(org)
    db_session.flush()

    employee = User(
        organisation_id=org.id,
        email="staff@role-login.local",
        full_name="Staff User",
        password_hash=hash_password("StaffPass123!"),
        role=UserRole.EMPLOYEE.value,
    )
    db_session.add(employee)
    db_session.commit()

    # Mismatched role -> 403
    mismatch = client.post(
        "/api/auth/login",
        json={
            "email": "staff@role-login.local",
            "password": "StaffPass123!",
            "role": "admin",
        },
    )
    assert mismatch.status_code == 403
    assert "employee" in mismatch.json()["detail"]

    # Matching role -> 200
    matched = client.post(
        "/api/auth/login",
        json={
            "email": "staff@role-login.local",
            "password": "StaffPass123!",
            "role": "employee",
        },
    )
    assert matched.status_code == 200
    assert matched.json()["user"]["role"] == "employee"
