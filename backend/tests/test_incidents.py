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


def _create_org_users(db: Session, name: str, domain: str) -> dict[str, User]:
    org = Organisation(name=name)
    db.add(org)
    db.flush()

    officer = User(
        organisation_id=org.id,
        email=f"officer@{domain}",
        full_name="Security Officer",
        password_hash=hash_password("OfficerPass123!"),
        role=UserRole.SECURITY_OFFICER.value,
    )
    emp1 = User(
        organisation_id=org.id,
        email=f"emp1@{domain}",
        full_name="Employee One",
        password_hash=hash_password("EmpPass123!"),
        role=UserRole.EMPLOYEE.value,
    )
    emp2 = User(
        organisation_id=org.id,
        email=f"emp2@{domain}",
        full_name="Employee Two",
        password_hash=hash_password("EmpPass123!"),
        role=UserRole.EMPLOYEE.value,
    )
    db.add_all([officer, emp1, emp2])
    db.commit()
    return {"officer": officer, "emp1": emp1, "emp2": emp2}


def _headers(user: User) -> dict[str, str]:
    token = create_access_token(
        user_id=user.id,
        organisation_id=user.organisation_id,
        role=user.role,
    )
    return {"Authorization": f"Bearer {token}"}


def test_incident_lifecycle_and_audit_logs(
    client: TestClient, db_session: Session
) -> None:
    users = _create_org_users(db_session, "Incident Org", "inc.local")
    emp1_headers = _headers(users["emp1"])
    officer_headers = _headers(users["officer"])

    # Employee reports suspected incident
    create_res = client.post(
        "/api/incidents",
        headers=emp1_headers,
        json={
            "title": "Suspicious file extension changes on HR PC",
            "description": "Files in shared folder renamed with .locked extension.",
            "severity": "critical",
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    incident_id = created["id"]
    assert created["status"] == "open"
    assert created["severity"] == "critical"
    assert created["resolved_at"] is None

    # Officer views and updates incident through contained -> resolved
    view_res = client.get(f"/api/incidents/{incident_id}", headers=officer_headers)
    assert view_res.status_code == 200
    assert view_res.json()["id"] == incident_id

    contain_res = client.patch(
        f"/api/incidents/{incident_id}",
        headers=officer_headers,
        json={"status": "contained"},
    )
    assert contain_res.status_code == 200
    assert contain_res.json()["status"] == "contained"
    assert contain_res.json()["resolved_at"] is None

    resolve_res = client.patch(
        f"/api/incidents/{incident_id}",
        headers=officer_headers,
        json={"status": "resolved", "severity": "high"},
    )
    assert resolve_res.status_code == 200
    assert resolve_res.json()["status"] == "resolved"
    assert resolve_res.json()["severity"] == "high"
    assert resolve_res.json()["resolved_at"] is not None

    # Audit logs recorded for create and updates
    assert db_session.query(AuditLog).filter_by(action="incident.created").count() == 1
    assert db_session.query(AuditLog).filter_by(action="incident.updated").count() == 2


def test_incident_permissions_and_tenant_isolation(
    client: TestClient, db_session: Session
) -> None:
    org_a = _create_org_users(db_session, "Inc Tenant A", "inca.local")
    org_b = _create_org_users(db_session, "Inc Tenant B", "incb.local")

    # Unauthenticated blocked
    assert client.get("/api/incidents").status_code == 401

    inc_a = client.post(
        "/api/incidents",
        headers=_headers(org_a["emp1"]),
        json={
            "title": "Org A Phishing Alert",
            "description": "Suspicious macro document opened by staff.",
            "severity": "high",
        },
    ).json()

    # Employee 1 can see own incident, but cannot update it (403)
    assert (
        client.get(
            f"/api/incidents/{inc_a['id']}", headers=_headers(org_a["emp1"])
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/incidents/{inc_a['id']}",
            headers=_headers(org_a["emp1"]),
            json={"status": "contained"},
        ).status_code
        == 403
    )

    # Employee 2 in same org cannot see Employee 1's incident (list empty, view 403)
    assert (
        client.get("/api/incidents", headers=_headers(org_a["emp2"])).json()[
            "incidents"
        ]
        == []
    )
    assert (
        client.get(
            f"/api/incidents/{inc_a['id']}", headers=_headers(org_a["emp2"])
        ).status_code
        == 403
    )

    # Tenant B officer cannot see or update Tenant A's incident (404)
    assert (
        client.get("/api/incidents", headers=_headers(org_b["officer"])).json()[
            "incidents"
        ]
        == []
    )
    assert (
        client.get(
            f"/api/incidents/{inc_a['id']}", headers=_headers(org_b["officer"])
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/incidents/{inc_a['id']}",
            headers=_headers(org_b["officer"]),
            json={"status": "resolved"},
        ).status_code
        == 404
    )
