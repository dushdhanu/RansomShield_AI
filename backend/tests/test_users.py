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


def _create_org_with_users(db: Session, org_name: str, domain: str) -> dict[str, User]:
    org = Organisation(name=org_name)
    db.add(org)
    db.flush()

    admin = User(
        organisation_id=org.id,
        email=f"admin@{domain}",
        full_name="Org Admin",
        password_hash=hash_password("AdminPass123!"),
        role=UserRole.ADMIN.value,
        is_active=True,
    )
    officer = User(
        organisation_id=org.id,
        email=f"officer@{domain}",
        full_name="Security Officer",
        password_hash=hash_password("OfficerPass123!"),
        role=UserRole.SECURITY_OFFICER.value,
        is_active=True,
    )
    employee = User(
        organisation_id=org.id,
        email=f"employee@{domain}",
        full_name="Staff Employee",
        password_hash=hash_password("EmployeePass123!"),
        role=UserRole.EMPLOYEE.value,
        is_active=True,
    )
    db.add_all([admin, officer, employee])
    db.commit()
    return {"admin": admin, "officer": officer, "employee": employee}


def _auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(
        user_id=user.id,
        organisation_id=user.organisation_id,
        role=user.role,
    )
    return {"Authorization": f"Bearer {token}"}


def test_admin_creates_users_with_explicit_and_generated_temp_password(
    client: TestClient, db_session: Session
) -> None:
    users = _create_org_with_users(db_session, "Alpha Org", "alpha.local")
    headers = _auth_headers(users["admin"])

    explicit_res = client.post(
        "/api/users",
        headers=headers,
        json={
            "full_name": "Nimal Perera",
            "email": "Nimal@Alpha.local",
            "role": "security_officer",
            "temporary_password": "TempPassword99!",
        },
    )
    assert explicit_res.status_code == 201
    explicit_body = explicit_res.json()
    assert explicit_body["user"]["email"] == "nimal@alpha.local"
    assert explicit_body["user"]["role"] == "security_officer"
    assert explicit_body["temporary_password"] == "TempPassword99!"

    login_explicit = client.post(
        "/api/auth/login",
        json={"email": "nimal@alpha.local", "password": "TempPassword99!"},
    )
    assert login_explicit.status_code == 200

    auto_res = client.post(
        "/api/users",
        headers=headers,
        json={
            "full_name": "Saman Silva",
            "email": "saman@alpha.local",
            "role": "employee",
        },
    )
    assert auto_res.status_code == 201
    auto_password = auto_res.json()["temporary_password"]
    assert len(auto_password) >= 8

    login_auto = client.post(
        "/api/auth/login",
        json={"email": "saman@alpha.local", "password": auto_password},
    )
    assert login_auto.status_code == 200

    dup_res = client.post(
        "/api/users",
        headers=headers,
        json={
            "full_name": "Duplicate Email",
            "email": "saman@alpha.local",
            "role": "employee",
        },
    )
    assert dup_res.status_code == 409

    assert db_session.query(AuditLog).filter_by(action="user.created").count() == 2


def test_admin_lists_only_own_organisation_users(
    client: TestClient, db_session: Session
) -> None:
    org_a = _create_org_with_users(db_session, "Org A", "orga.local")
    _create_org_with_users(db_session, "Org B", "orgb.local")

    response = client.get("/api/users", headers=_auth_headers(org_a["admin"]))
    assert response.status_code == 200
    emails = {u["email"] for u in response.json()["users"]}
    assert emails == {"admin@orga.local", "officer@orga.local", "employee@orga.local"}


def test_admin_deactivates_user_and_enforces_boundaries(
    client: TestClient, db_session: Session
) -> None:
    org_a = _create_org_with_users(db_session, "Org Alpha", "orgalpha.local")
    org_b = _create_org_with_users(db_session, "Org Beta", "orgbeta.local")
    admin_headers = _auth_headers(org_a["admin"])

    # Cannot deactivate self
    self_res = client.patch(
        f"/api/users/{org_a['admin'].id}/deactivate",
        headers=admin_headers,
    )
    assert self_res.status_code == 400

    # Cannot deactivate user from another organisation
    cross_res = client.patch(
        f"/api/users/{org_b['employee'].id}/deactivate",
        headers=admin_headers,
    )
    assert cross_res.status_code == 404

    # Deactivate own org employee
    emp_headers = _auth_headers(org_a["employee"])
    assert client.get("/api/auth/me", headers=emp_headers).status_code == 200

    deactivate_res = client.patch(
        f"/api/users/{org_a['employee'].id}/deactivate",
        headers=admin_headers,
    )
    assert deactivate_res.status_code == 200
    assert deactivate_res.json()["is_active"] is False

    # Deactivated user cannot use existing token or log in
    assert client.get("/api/auth/me", headers=emp_headers).status_code == 401
    login_res = client.post(
        "/api/auth/login",
        json={"email": "employee@orgalpha.local", "password": "EmployeePass123!"},
    )
    assert login_res.status_code == 401

    assert db_session.query(AuditLog).filter_by(action="user.deactivated").count() == 1


def test_user_management_permissions_enforced(
    client: TestClient, db_session: Session
) -> None:
    users = _create_org_with_users(db_session, "Perm Org", "perm.local")
    target_id = users["employee"].id

    # Unauthenticated -> 401
    assert client.get("/api/users").status_code == 401
    assert (
        client.post(
            "/api/users",
            json={"full_name": "Anon", "email": "anon@perm.local", "role": "employee"},
        ).status_code
        == 401
    )
    assert client.patch(f"/api/users/{target_id}/deactivate").status_code == 401

    # Security officer and employee -> 403
    for role_key in ("officer", "employee"):
        headers = _auth_headers(users[role_key])
        assert client.get("/api/users", headers=headers).status_code == 403
        assert (
            client.post(
                "/api/users",
                headers=headers,
                json={
                    "full_name": "Blocked User",
                    "email": f"blocked-{role_key}@perm.local",
                    "role": "employee",
                },
            ).status_code
            == 403
        )
        assert (
            client.patch(
                f"/api/users/{target_id}/deactivate",
                headers=headers,
            ).status_code
            == 403
        )
