from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import create_access_token, hash_password
from app.db.seed_questions import seed_default_questions
from app.db.session import get_db
from app.main import app
from app.models import AuditLog, Base, Organisation, Question, User, UserRole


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


def _setup_org(db: Session, name: str, domain: str) -> dict[str, User]:
    org = Organisation(name=name)
    db.add(org)
    db.flush()

    admin = User(
        organisation_id=org.id,
        email=f"admin@{domain}",
        full_name="Admin User",
        password_hash=hash_password("AdminPass123!"),
        role=UserRole.ADMIN.value,
    )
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
    db.add_all([admin, officer, emp1, emp2])
    db.commit()
    return {"admin": admin, "officer": officer, "emp1": emp1, "emp2": emp2}


def _headers(user: User) -> dict[str, str]:
    token = create_access_token(
        user_id=user.id,
        organisation_id=user.organisation_id,
        role=user.role,
    )
    return {"Authorization": f"Bearer {token}"}


def test_seed_questions_is_idempotent(db_session: Session) -> None:
    first = seed_default_questions(db_session)
    assert first["inserted"] == 24
    assert first["total"] == 24

    second = seed_default_questions(db_session)
    assert second["inserted"] == 0
    assert second["total"] == 24

    org_questions = db_session.query(Question).filter_by(question_type="organisation").all()
    awareness_questions = db_session.query(Question).filter_by(question_type="awareness").all()
    assert len(org_questions) == 18
    assert len(awareness_questions) == 6
    assert {q.category for q in org_questions} == {
        "backup",
        "access_mfa",
        "patching",
        "endpoint",
        "incident_response",
        "awareness",
    }


def test_assign_and_submit_organisation_assessment_with_validation(
    client: TestClient, db_session: Session
) -> None:
    users = _setup_org(db_session, "Org One", "org1.local")
    officer_headers = _headers(users["officer"])

    # Assign organisation assessment (auto-seeds questions)
    assign_res = client.post(
        "/api/assessments",
        headers=officer_headers,
        json={"title": "Q1 Baseline", "assessment_type": "organisation"},
    )
    assert assign_res.status_code == 201
    assessment_id = assign_res.json()["id"]

    detail_res = client.get(
        f"/api/assessments/{assessment_id}",
        headers=officer_headers,
    )
    assert detail_res.status_code == 200
    org_questions = detail_res.json()["questions"]
    assert len(org_questions) == 18

    # Reject awareness-only answer value on organisation assessment
    bad_val = client.post(
        f"/api/assessments/{assessment_id}/submit",
        headers=officer_headers,
        json={
            "answers": [
                {"question_id": org_questions[0]["id"], "answer_value": "correct"}
            ]
        },
    )
    assert bad_val.status_code == 422

    # Reject awareness question ID on organisation assessment
    awareness_q = db_session.query(Question).filter_by(question_type="awareness").first()
    assert awareness_q is not None
    wrong_type = client.post(
        f"/api/assessments/{assessment_id}/submit",
        headers=officer_headers,
        json={"answers": [{"question_id": awareness_q.id, "answer_value": "yes"}]},
    )
    assert wrong_type.status_code == 422

    # Reject duplicate question IDs
    dup_q = client.post(
        f"/api/assessments/{assessment_id}/submit",
        headers=officer_headers,
        json={
            "answers": [
                {"question_id": org_questions[0]["id"], "answer_value": "yes"},
                {"question_id": org_questions[0]["id"], "answer_value": "no"},
            ]
        },
    )
    assert dup_q.status_code == 422

    # Submit valid organisation answers
    submit_res = client.post(
        f"/api/assessments/{assessment_id}/submit",
        headers=officer_headers,
        json={
            "answers": [
                {
                    "question_id": org_questions[0]["id"],
                    "answer_value": "yes",
                    "notes": "Verified immutable backup",
                },
                {"question_id": org_questions[1]["id"], "answer_value": "partial"},
                {"question_id": org_questions[2]["id"], "answer_value": "not_sure"},
            ]
        },
    )
    assert submit_res.status_code == 200
    assert submit_res.json()["submitted_count"] == 3
    assert submit_res.json()["assessment"]["status"] == "submitted"

    assert db_session.query(AuditLog).filter_by(action="assessment.assigned").count() == 1
    assert db_session.query(AuditLog).filter_by(action="assessment.submitted").count() == 1


def test_awareness_submission_and_employee_privacy(
    client: TestClient, db_session: Session
) -> None:
    users = _setup_org(db_session, "Privacy Org", "priv.local")
    admin_headers = _headers(users["admin"])
    emp1_headers = _headers(users["emp1"])
    emp2_headers = _headers(users["emp2"])

    # Employee cannot assign assessments
    emp_assign = client.post(
        "/api/assessments",
        headers=emp1_headers,
        json={"title": "Unauthorized", "assessment_type": "awareness"},
    )
    assert emp_assign.status_code == 403

    # Admin assigns both org and awareness assessments
    org_a = client.post(
        "/api/assessments",
        headers=admin_headers,
        json={"title": "Org Controls", "assessment_type": "organisation"},
    ).json()
    aware_a = client.post(
        "/api/assessments",
        headers=admin_headers,
        json={"title": "Q1 Awareness", "assessment_type": "awareness"},
    ).json()

    # Employee list only shows awareness assessments, never organisation assessments
    emp_list = client.get("/api/assessments", headers=emp1_headers)
    assert emp_list.status_code == 200
    assert [a["id"] for a in emp_list.json()["assessments"]] == [aware_a["id"]]

    # Employee cannot access or submit organisation assessment
    assert client.get(f"/api/assessments/{org_a['id']}", headers=emp1_headers).status_code == 403
    assert (
        client.post(
            f"/api/assessments/{org_a['id']}/submit",
            headers=emp1_headers,
            json={"answers": [{"question_id": 1, "answer_value": "yes"}]},
        ).status_code
        == 403
    )

    # Fetch awareness questions
    detail1 = client.get(f"/api/assessments/{aware_a['id']}", headers=emp1_headers)
    assert detail1.status_code == 200
    q_ids = [q["id"] for q in detail1.json()["questions"]]
    assert len(q_ids) == 6

    # Reject organisation answer value on awareness assessment
    bad_aware = client.post(
        f"/api/assessments/{aware_a['id']}/submit",
        headers=emp1_headers,
        json={"answers": [{"question_id": q_ids[0], "answer_value": "yes"}]},
    )
    assert bad_aware.status_code == 422

    # Employee 1 submits 'correct', Employee 2 submits 'wrong'
    sub1 = client.post(
        f"/api/assessments/{aware_a['id']}/submit",
        headers=emp1_headers,
        json={"answers": [{"question_id": q_ids[0], "answer_value": "correct"}]},
    )
    assert sub1.status_code == 200

    sub2 = client.post(
        f"/api/assessments/{aware_a['id']}/submit",
        headers=emp2_headers,
        json={"answers": [{"question_id": q_ids[0], "answer_value": "wrong"}]},
    )
    assert sub2.status_code == 200

    # Strict privacy: each employee sees ONLY their own answer
    emp1_after = client.get(f"/api/assessments/{aware_a['id']}", headers=emp1_headers).json()
    emp2_after = client.get(f"/api/assessments/{aware_a['id']}", headers=emp2_headers).json()
    assert len(emp1_after["my_answers"]) == 1
    assert emp1_after["my_answers"][0]["answer_value"] == "correct"
    assert emp1_after["my_answers"][0]["user_id"] == users["emp1"].id

    assert len(emp2_after["my_answers"]) == 1
    assert emp2_after["my_answers"][0]["answer_value"] == "wrong"
    assert emp2_after["my_answers"][0]["user_id"] == users["emp2"].id


def test_assessment_tenant_isolation(client: TestClient, db_session: Session) -> None:
    org_a = _setup_org(db_session, "Tenant A", "tenanta.local")
    org_b = _setup_org(db_session, "Tenant B", "tenantb.local")

    created = client.post(
        "/api/assessments",
        headers=_headers(org_a["admin"]),
        json={"title": "Tenant A Private", "assessment_type": "organisation"},
    ).json()

    # Tenant B cannot see or submit to Tenant A's assessment
    b_list = client.get("/api/assessments", headers=_headers(org_b["admin"])).json()
    assert b_list["assessments"] == []

    assert (
        client.get(
            f"/api/assessments/{created['id']}",
            headers=_headers(org_b["admin"]),
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/assessments/{created['id']}/submit",
            headers=_headers(org_b["admin"]),
            json={"answers": [{"question_id": 1, "answer_value": "yes"}]},
        ).status_code
        == 404
    )
