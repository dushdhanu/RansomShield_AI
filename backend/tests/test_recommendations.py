from collections.abc import Generator
from datetime import date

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
    AuditLog,
    Base,
    Organisation,
    Recommendation,
    RiskResult,
    User,
    UserRole,
)
from app.services.recommendations import priority_for_risk_score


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


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (1, None),
        (4, None),
        (5, "medium"),
        (9, "medium"),
        (10, "high"),
        (16, "high"),
        (17, "critical"),
        (25, "critical"),
    ],
)
def test_priority_for_risk_score_threshold(score: int, expected: str | None) -> None:
    assert priority_for_risk_score(score) == expected


def test_generate_list_and_update_recommendations_for_score_5_or_more(
    client: TestClient, db_session: Session
) -> None:
    org = Organisation(name="Rec Org")
    db_session.add(org)
    db_session.flush()

    officer = User(
        organisation_id=org.id,
        email="officer@rec-org.local",
        full_name="Security Officer",
        password_hash=hash_password("OfficerPass123!"),
        role=UserRole.SECURITY_OFFICER.value,
    )
    assessment = Assessment(
        organisation_id=org.id,
        title="Q1 Assessment",
        assessment_type="organisation",
        status="completed",
        overall_score=20,
        overall_risk_level="Critical",
    )
    db_session.add_all([officer, assessment])
    db_session.flush()

    # Add 4 risk results:
    # - awareness (score 3 -> < 5, MUST BE SKIPPED)
    # - patching (score 8 -> medium)
    # - endpoint (score 12 -> high)
    # - backup (score 20 -> critical)
    db_session.add_all(
        [
            RiskResult(
                organisation_id=org.id,
                assessment_id=assessment.id,
                category="awareness",
                impact=3,
                likelihood=1,
                score=3,
                risk_level="Low",
                weak_count=0.0,
                total_count=3,
            ),
            RiskResult(
                organisation_id=org.id,
                assessment_id=assessment.id,
                category="patching",
                impact=4,
                likelihood=2,
                score=8,
                risk_level="Medium",
                weak_count=1.0,
                total_count=4,
            ),
            RiskResult(
                organisation_id=org.id,
                assessment_id=assessment.id,
                category="endpoint",
                impact=4,
                likelihood=3,
                score=12,
                risk_level="High",
                weak_count=2.0,
                total_count=4,
            ),
            RiskResult(
                organisation_id=org.id,
                assessment_id=assessment.id,
                category="backup",
                impact=5,
                likelihood=4,
                score=20,
                risk_level="Critical",
                weak_count=3.0,
                total_count=4,
            ),
        ]
    )
    db_session.commit()

    headers = _headers(officer)

    gen_res = client.post(
        f"/api/recommendations/assessments/{assessment.id}/generate",
        headers=headers,
    )
    assert gen_res.status_code == 200
    body = gen_res.json()
    assert body["generated_count"] == 3
    recs = body["recommendations"]
    assert [r["category"] for r in recs] == ["backup", "endpoint", "patching"]
    assert [r["priority"] for r in recs] == ["critical", "high", "medium"]
    assert all(r["owner"] for r in recs)
    assert all(r["due_date"] for r in recs)
    assert all(r["status"] == "open" for r in recs)

    # Regenerating is idempotent (still 3 rows)
    regen_res = client.post(
        f"/api/recommendations/assessments/{assessment.id}/generate",
        headers=headers,
    )
    assert regen_res.status_code == 200
    assert db_session.query(Recommendation).filter_by(assessment_id=assessment.id).count() == 3

    # Update owner, status, and due_date via PATCH
    backup_rec_id = recs[0]["id"]
    patch_res = client.patch(
        f"/api/recommendations/{backup_rec_id}",
        headers=headers,
        json={
            "owner": "Nimal Perera",
            "status": "in_progress",
            "due_date": "2027-01-15",
        },
    )
    assert patch_res.status_code == 200
    updated = patch_res.json()
    assert updated["owner"] == "Nimal Perera"
    assert updated["status"] == "in_progress"
    assert updated["due_date"] == "2027-01-15"

    # Filter list by status
    filtered = client.get(
        "/api/recommendations",
        headers=headers,
        params={"status": "in_progress"},
    )
    assert filtered.status_code == 200
    assert [r["id"] for r in filtered.json()["recommendations"]] == [backup_rec_id]

    assert db_session.query(AuditLog).filter_by(action="recommendations.generated").count() == 2
    assert db_session.query(AuditLog).filter_by(action="recommendation.updated").count() == 1


def test_recommendations_permissions_and_tenant_isolation(
    client: TestClient, db_session: Session
) -> None:
    org_a = Organisation(name="Rec Tenant A")
    org_b = Organisation(name="Rec Tenant B")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    emp_a = User(
        organisation_id=org_a.id,
        email="emp@reca.local",
        full_name="Emp A",
        password_hash=hash_password("EmpPass123!"),
        role=UserRole.EMPLOYEE.value,
    )
    admin_b = User(
        organisation_id=org_b.id,
        email="admin@recb.local",
        full_name="Admin B",
        password_hash=hash_password("AdminPass123!"),
        role=UserRole.ADMIN.value,
    )
    assessment_a = Assessment(
        organisation_id=org_a.id,
        title="Tenant A Assessment",
        assessment_type="organisation",
    )
    db_session.add_all([emp_a, admin_b, assessment_a])
    db_session.flush()

    rec_a = Recommendation(
        organisation_id=org_a.id,
        assessment_id=assessment_a.id,
        category="backup",
        priority="critical",
        title="Backup hardening",
        description="Enable immutable backups.",
        owner="IT Lead",
        status="open",
        due_date=date(2027, 1, 10),
    )
    db_session.add(rec_a)
    db_session.commit()

    # Employee -> 403
    emp_headers = _headers(emp_a)
    assert client.get("/api/recommendations", headers=emp_headers).status_code == 403
    assert (
        client.post(
            f"/api/recommendations/assessments/{assessment_a.id}/generate",
            headers=emp_headers,
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/recommendations/{rec_a.id}",
            headers=emp_headers,
            json={"status": "completed"},
        ).status_code
        == 403
    )

    # Tenant B admin -> isolated (empty list, 404 on Tenant A resources)
    b_headers = _headers(admin_b)
    assert client.get("/api/recommendations", headers=b_headers).json()["recommendations"] == []
    assert (
        client.post(
            f"/api/recommendations/assessments/{assessment_a.id}/generate",
            headers=b_headers,
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/recommendations/{rec_a.id}",
            headers=b_headers,
            json={"status": "completed"},
        ).status_code
        == 404
    )
