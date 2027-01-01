from collections.abc import Generator

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token
from app.db.session import get_db
from app.main import app
from app.models import Base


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


def test_security_headers_present_on_responses(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.headers.get("x-content-type-options") == "nosniff"
    assert health.headers.get("x-frame-options") == "DENY"
    assert health.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert "camera=()" in (health.headers.get("permissions-policy") or "")

    unauth_me = client.get("/api/auth/me")
    assert unauth_me.status_code == 401
    assert unauth_me.headers.get("cache-control") == "no-store"


def test_expired_and_tampered_jwt_rejected(client: TestClient) -> None:
    reg = client.post(
        "/api/auth/register",
        json={
            "organisation_name": "SecCheck Corp",
            "full_name": "Sec Admin",
            "email": "sec@seccheck.local",
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201
    user = reg.json()["user"]

    expired_token = create_access_token(
        user_id=user["id"],
        organisation_id=user["organisation_id"],
        role=user["role"],
        expires_minutes=-5,
    )
    assert (
        client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {expired_token}"},
        ).status_code
        == 401
    )

    tampered_token = jwt.encode(
        {"sub": str(user["id"]), "org_id": user["organisation_id"], "role": "admin"},
        "wrong_secret_key_for_tamper_test_1234567890",
        algorithm="HS256",
    )
    assert (
        client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {tampered_token}"},
        ).status_code
        == 401
    )


def test_whitespace_password_rejected_on_register(client: TestClient) -> None:
    res = client.post(
        "/api/auth/register",
        json={
            "organisation_name": "Blank Pass Corp",
            "full_name": "Blank Admin",
            "email": "blank@corp.local",
            "password": "        ",
        },
    )
    assert res.status_code == 422


def test_full_end_to_end_company_workflow(client: TestClient) -> None:
    # 1. Register company + admin
    reg = client.post(
        "/api/auth/register",
        json={
            "organisation_name": "E2E Enterprise Ltd",
            "industry": "Finance",
            "size_band": "51-250",
            "full_name": "Chief Admin",
            "email": "admin@e2e-enterprise.local",
            "password": "EnterprisePass123!",
        },
    )
    assert reg.status_code == 201
    admin_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # 2. Admin creates an employee with temporary password & employee logs in
    emp_res = client.post(
        "/api/users",
        headers=admin_headers,
        json={
            "full_name": "Staff Member",
            "email": "staff@e2e-enterprise.local",
            "role": "employee",
        },
    )
    assert emp_res.status_code == 201
    emp_login = client.post(
        "/api/auth/login",
        json={
            "email": "staff@e2e-enterprise.local",
            "password": emp_res.json()["temporary_password"],
        },
    )
    assert emp_login.status_code == 200
    emp_headers = {"Authorization": f"Bearer {emp_login.json()['access_token']}"}

    # 3. Assign & submit organisation assessment
    org_a = client.post(
        "/api/assessments",
        headers=admin_headers,
        json={"title": "Annual Enterprise Review", "assessment_type": "organisation"},
    )
    assert org_a.status_code == 201
    aid = org_a.json()["id"]
    questions = client.get(f"/api/assessments/{aid}", headers=admin_headers).json()["questions"]
    assert len(questions) == 18

    sub = client.post(
        f"/api/assessments/{aid}/submit",
        headers=admin_headers,
        json={
            "answers": [
                {
                    "question_id": q["id"],
                    "answer_value": "no" if q["category"] == "backup" else "yes",
                }
                for q in questions
            ]
        },
    )
    assert sub.status_code == 200

    # 4. Calculate risk report
    risk = client.post(f"/api/risk/assessments/{aid}/calculate", headers=admin_headers)
    assert risk.status_code == 200
    assert risk.json()["overall_score"] == 25
    assert risk.json()["overall_risk_level"] == "Critical"

    # 5. Generate & update recommendations
    recs = client.post(
        f"/api/recommendations/assessments/{aid}/generate",
        headers=admin_headers,
    )
    assert recs.status_code == 200
    assert recs.json()["generated_count"] >= 1
    first_rec_id = recs.json()["recommendations"][0]["id"]
    rec_up = client.patch(
        f"/api/recommendations/{first_rec_id}",
        headers=admin_headers,
        json={"owner": "IT Security Lead", "status": "in_progress"},
    )
    assert rec_up.status_code == 200

    # 6. Employee reports incident, admin resolves it
    inc = client.post(
        "/api/incidents",
        headers=emp_headers,
        json={
            "title": "Synthetic Drill Alert",
            "description": "Simulated ransomware note observed on test host.",
            "severity": "high",
        },
    )
    assert inc.status_code == 201
    inc_id = inc.json()["id"]
    assert (
        client.patch(
            f"/api/incidents/{inc_id}",
            headers=admin_headers,
            json={"status": "resolved"},
        ).status_code
        == 200
    )

    # 7. Dashboard summary reflects all data accurately
    dash = client.get("/api/dashboard/summary", headers=admin_headers)
    assert dash.status_code == 200
    dash_body = dash.json()
    assert dash_body["overall_risk_score"] == 25
    assert dash_body["org_assessments_completed"] == 1
    assert dash_body["in_progress_recommendations"] == 1
    assert dash_body["resolved_incidents"] == 1
    assert dash_body["total_users"] == 2
