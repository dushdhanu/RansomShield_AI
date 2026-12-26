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
    Answer,
    Assessment,
    AuditLog,
    Base,
    Organisation,
    Question,
    RiskResult,
    User,
    UserRole,
)
from app.services.risk_engine import (
    ANSWER_WEAKNESS,
    CATEGORY_IMPACTS,
    calculate_likelihood,
    calculate_score,
    classify_risk_level,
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


@pytest.mark.parametrize(
    ("weak", "total", "expected"),
    [
        (0.0, 4, 1),      # 1 + floor(0 + 0.5) = 1
        (0.49, 4, 1),     # 1 + floor(0.49 + 0.5) = 1
        (0.5, 4, 2),      # 1 + floor(0.5 + 0.5) = 2
        (1.49, 4, 2),     # 1 + floor(1.49 + 0.5) = 2
        (1.5, 4, 3),      # 1 + floor(1.5 + 0.5) = 3
        (2.0, 4, 3),      # 1 + floor(2.0 + 0.5) = 3
        (2.5, 4, 4),      # 1 + floor(2.5 + 0.5) = 4
        (3.49, 4, 4),     # 1 + floor(3.49 + 0.5) = 4
        (3.5, 4, 5),      # 1 + floor(3.5 + 0.5) = 5
        (4.0, 4, 5),      # 1 + floor(4.0 + 0.5) = 5
    ],
)
def test_calculate_likelihood_boundaries(
    weak: float, total: int, expected: int
) -> None:
    assert calculate_likelihood(weak, total) == expected


def test_calculate_likelihood_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        calculate_likelihood(0.0, 0)
    with pytest.raises(ValueError):
        calculate_likelihood(-0.5, 2)
    with pytest.raises(ValueError):
        calculate_likelihood(3.0, 2)


@pytest.mark.parametrize(
    ("score", "expected_level"),
    [
        (1, "Low"),
        (4, "Low"),
        (5, "Medium"),
        (9, "Medium"),
        (10, "High"),
        (16, "High"),
        (17, "Critical"),
        (25, "Critical"),
    ],
)
def test_classify_risk_level_boundaries(score: int, expected_level: str) -> None:
    assert classify_risk_level(score) == expected_level


def test_classify_risk_level_rejects_out_of_range() -> None:
    with pytest.raises(ValueError):
        classify_risk_level(0)
    with pytest.raises(ValueError):
        classify_risk_level(26)


def test_category_impacts_and_weakness_rules_match_spec() -> None:
    assert CATEGORY_IMPACTS == {
        "backup": 5,
        "access_mfa": 5,
        "patching": 4,
        "endpoint": 4,
        "incident_response": 4,
        "awareness": 3,
    }
    assert ANSWER_WEAKNESS == {
        "yes": 0.0,
        "partial": 0.5,
        "no": 1.0,
        "not_sure": 1.0,
        "correct": 0.0,
        "wrong": 1.0,
    }
    assert calculate_score(5, 5) == 25
    assert calculate_score(1, 3) == 3


def test_calculate_save_recalculate_and_fetch_risk_report(
    client: TestClient, db_session: Session
) -> None:
    org = Organisation(name="Risk Org")
    db_session.add(org)
    db_session.flush()

    officer = User(
        organisation_id=org.id,
        email="officer@risk-org.local",
        full_name="Security Officer",
        password_hash=hash_password("OfficerPass123!"),
        role=UserRole.SECURITY_OFFICER.value,
    )
    db_session.add(officer)
    db_session.flush()

    q_backup_1 = Question(
        category="backup",
        question_type="organisation",
        prompt="Offline backups?",
        order_index=1,
    )
    q_backup_2 = Question(
        category="backup",
        question_type="organisation",
        prompt="Restore tests?",
        order_index=2,
    )
    q_aware_1 = Question(
        category="awareness",
        question_type="organisation",
        prompt="Annual training?",
        order_index=3,
    )
    assessment = Assessment(
        organisation_id=org.id,
        created_by_user_id=officer.id,
        title="Q1 Risk Review",
        assessment_type="organisation",
        status="submitted",
    )
    db_session.add_all([q_backup_1, q_backup_2, q_aware_1, assessment])
    db_session.commit()

    headers = _headers(officer)

    # Cannot calculate before any answers exist
    empty_res = client.post(
        f"/api/risk/assessments/{assessment.id}/calculate",
        headers=headers,
    )
    assert empty_res.status_code == 400

    # Add answers:
    # backup: no (1.0) + not_sure (1.0) => weak=2, total=2 => likelihood=5, impact=5 => score=25 (Critical)
    # awareness: yes (0.0) => weak=0, total=1 => likelihood=1, impact=3 => score=3 (Low)
    a1 = Answer(
        organisation_id=org.id,
        assessment_id=assessment.id,
        question_id=q_backup_1.id,
        user_id=officer.id,
        answer_value="no",
    )
    a2 = Answer(
        organisation_id=org.id,
        assessment_id=assessment.id,
        question_id=q_backup_2.id,
        user_id=officer.id,
        answer_value="not_sure",
    )
    a3 = Answer(
        organisation_id=org.id,
        assessment_id=assessment.id,
        question_id=q_aware_1.id,
        user_id=officer.id,
        answer_value="yes",
    )
    db_session.add_all([a1, a2, a3])
    db_session.commit()

    calc_res = client.post(
        f"/api/risk/assessments/{assessment.id}/calculate",
        headers=headers,
    )
    assert calc_res.status_code == 200
    body = calc_res.json()
    assert body["overall_score"] == 25
    assert body["overall_risk_level"] == "Critical"
    assert body["status"] == "completed"
    assert "Backup & Recovery" in body["overall_explanation"]
    assert len(body["categories"]) == 2
    assert body["categories"][0]["category"] == "backup"
    assert body["categories"][0]["score"] == 25
    assert body["categories"][0]["risk_level"] == "Critical"
    assert body["categories"][1]["category"] == "awareness"
    assert body["categories"][1]["score"] == 3
    assert body["categories"][1]["risk_level"] == "Low"

    # Saved in risk_results + audit_logs
    assert db_session.query(RiskResult).filter_by(assessment_id=assessment.id).count() == 2
    assert db_session.query(AuditLog).filter_by(action="risk.calculated").count() == 1

    # Fetch saved report
    get_res = client.get(f"/api/risk/assessments/{assessment.id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["overall_score"] == 25

    # Update backup answers to partial (0.5) + yes (0.0) => weak=0.5/2 => likelihood=2, impact=5 => score=10 (High)
    a1.answer_value = "partial"
    a2.answer_value = "yes"
    db_session.commit()

    recalc_res = client.post(
        f"/api/risk/assessments/{assessment.id}/calculate",
        headers=headers,
    )
    assert recalc_res.status_code == 200
    assert recalc_res.json()["overall_score"] == 10
    assert recalc_res.json()["overall_risk_level"] == "High"
    # Upserted in place, still 2 rows
    assert db_session.query(RiskResult).filter_by(assessment_id=assessment.id).count() == 2


def test_risk_permissions_and_tenant_isolation(
    client: TestClient, db_session: Session
) -> None:
    org_a = Organisation(name="Risk Tenant A")
    org_b = Organisation(name="Risk Tenant B")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    emp_a = User(
        organisation_id=org_a.id,
        email="emp@riska.local",
        full_name="Employee A",
        password_hash=hash_password("EmpPass123!"),
        role=UserRole.EMPLOYEE.value,
    )
    admin_b = User(
        organisation_id=org_b.id,
        email="admin@riskb.local",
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
    db_session.commit()

    # Employee receives 403 on all risk endpoints
    emp_headers = _headers(emp_a)
    assert client.get("/api/risk/summary", headers=emp_headers).status_code == 403
    assert (
        client.post(
            f"/api/risk/assessments/{assessment_a.id}/calculate",
            headers=emp_headers,
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/risk/assessments/{assessment_a.id}",
            headers=emp_headers,
        ).status_code
        == 403
    )

    # Tenant B admin cannot see or calculate Tenant A's assessment
    b_headers = _headers(admin_b)
    assert client.get("/api/risk/summary", headers=b_headers).json()["assessments"] == []
    assert (
        client.post(
            f"/api/risk/assessments/{assessment_a.id}/calculate",
            headers=b_headers,
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/risk/assessments/{assessment_a.id}",
            headers=b_headers,
        ).status_code
        == 404
    )
