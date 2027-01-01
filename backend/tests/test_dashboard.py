from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token, hash_password
from app.db.session import get_db
from app.main import app
from app.models import (
    Assessment,
    Base,
    Incident,
    Organisation,
    Recommendation,
    User,
    UserRole,
)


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


def _headers(user: User) -> dict[str, str]:
    token = create_access_token(
        user_id=user.id,
        organisation_id=user.organisation_id,
        role=user.role,
    )
    return {"Authorization": f"Bearer {token}"}


def test_dashboard_summary_role_and_tenant_scoping(
    client: TestClient, db_session: Session
) -> None:
    org_a = Organisation(name="Apex Logistics Ltd")
    org_b = Organisation(name="Other Corp")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    admin_a = User(
        organisation_id=org_a.id,
        email="admin@apex.local",
        full_name="Apex Admin",
        password_hash=hash_password("AdminPass123!"),
        role=UserRole.ADMIN.value,
    )
    emp_a = User(
        organisation_id=org_a.id,
        email="emp@apex.local",
        full_name="Apex Employee",
        password_hash=hash_password("EmpPass123!"),
        role=UserRole.EMPLOYEE.value,
    )
    admin_b = User(
        organisation_id=org_b.id,
        email="admin@other.local",
        full_name="Other Admin",
        password_hash=hash_password("AdminPass123!"),
        role=UserRole.ADMIN.value,
    )
    db_session.add_all([admin_a, emp_a, admin_b])
    db_session.flush()

    db_session.add_all(
        [
            Assessment(
                organisation_id=org_a.id,
                title="Q1 Readiness",
                assessment_type="organisation",
                status="completed",
                overall_score=16,
                overall_risk_level="High",
            ),
            Recommendation(
                organisation_id=org_a.id,
                category="backup",
                priority="high",
                title="Test offline restore",
                description="Verify offline backup restore quarterly.",
                status="open",
            ),
            Incident(
                organisation_id=org_a.id,
                reported_by_user_id=admin_a.id,
                title="Admin reported drill",
                description="Drill event.",
                severity="high",
                status="open",
            ),
            Incident(
                organisation_id=org_a.id,
                reported_by_user_id=emp_a.id,
                title="Employee reported phishing",
                description="Suspicious attachment received.",
                severity="medium",
                status="resolved",
            ),
        ]
    )
    db_session.commit()

    # Unauthenticated blocked
    assert client.get("/api/dashboard/summary").status_code == 401

    # Admin sees full org summary
    admin_res = client.get("/api/dashboard/summary", headers=_headers(admin_a))
    assert admin_res.status_code == 200
    body = admin_res.json()
    assert body["organisation_name"] == "Apex Logistics Ltd"
    assert body["overall_risk_score"] == 16
    assert body["overall_risk_level"] == "High"
    assert body["org_assessments_completed"] == 1
    assert body["open_recommendations"] == 1
    assert body["active_incidents"] == 1
    assert body["resolved_incidents"] == 1
    assert body["total_users"] == 2

    # Employee sees only own incidents and no org-wide risk/recommendations/users
    emp_res = client.get("/api/dashboard/summary", headers=_headers(emp_a))
    assert emp_res.status_code == 200
    emp_body = emp_res.json()
    assert emp_body["overall_risk_score"] is None
    assert emp_body["open_recommendations"] == 0
    assert emp_body["total_users"] is None
    assert emp_body["active_incidents"] == 0
    assert emp_body["resolved_incidents"] == 1

    # Org B admin sees clean empty state (strict tenant isolation)
    org_b_res = client.get("/api/dashboard/summary", headers=_headers(admin_b))
    assert org_b_res.status_code == 200
    org_b_body = org_b_res.json()
    assert org_b_body["overall_risk_score"] is None
    assert org_b_body["org_assessments_total"] == 0
    assert org_b_body["open_recommendations"] == 0
    assert org_b_body["active_incidents"] == 0
    assert org_b_body["total_users"] == 1
