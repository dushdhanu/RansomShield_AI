"""Seed labelled synthetic company demo data for RansomShield AI.

Run with:
    cd backend
    .venv/Scripts/python.exe -m app.db.seed_demo_company
"""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.seed_questions import seed_default_questions
from app.db.session import SessionLocal
from app.models import (
    Answer,
    Assessment,
    AssessmentStatus,
    AssessmentType,
    Incident,
    IncidentStatus,
    Organisation,
    PriorityLevel,
    Question,
    User,
    UserRole,
)
from app.services.recommendations import generate_recommendations_for_assessment
from app.services.risk_engine import calculate_and_save_assessment_risk

DEMO_ORG_NAME = "Apex Logistics Ltd (Synthetic Demo)"
DEMO_PASSWORD = "DemoPassword123!"


def seed_demo_company(db: Session) -> dict[str, str]:
    seed_default_questions(db)

    org = db.scalar(select(Organisation).where(Organisation.name == DEMO_ORG_NAME))
    if org is not None:
        return {
            "status": "already_seeded",
            "organisation": org.name,
            "admin_email": "admin@apex-demo.local",
        }

    org = Organisation(
        name=DEMO_ORG_NAME,
        industry="Logistics & Supply Chain",
        size_band="51-250",
    )
    db.add(org)
    db.flush()

    admin = User(
        organisation_id=org.id,
        email="admin@apex-demo.local",
        full_name="Kasun Perera (Demo Admin)",
        password_hash=hash_password(DEMO_PASSWORD),
        role=UserRole.ADMIN.value,
        is_active=True,
    )
    officer = User(
        organisation_id=org.id,
        email="officer@apex-demo.local",
        full_name="Nimali Fernando (Demo Security Officer)",
        password_hash=hash_password(DEMO_PASSWORD),
        role=UserRole.SECURITY_OFFICER.value,
        is_active=True,
    )
    employee = User(
        organisation_id=org.id,
        email="employee@apex-demo.local",
        full_name="Ruwan Silva (Demo Employee)",
        password_hash=hash_password(DEMO_PASSWORD),
        role=UserRole.EMPLOYEE.value,
        is_active=True,
    )
    db.add_all([admin, officer, employee])
    db.flush()

    # 1. Create and score a synthetic organisation assessment
    org_assessment = Assessment(
        organisation_id=org.id,
        created_by_user_id=officer.id,
        title="Q1 2026 Company Ransomware Readiness (Synthetic Demo)",
        assessment_type=AssessmentType.ORGANISATION.value,
        status=AssessmentStatus.SUBMITTED.value,
    )
    db.add(org_assessment)
    db.flush()

    org_questions = db.scalars(
        select(Question)
        .where(
            Question.question_type == AssessmentType.ORGANISATION.value,
            Question.is_active.is_(True),
        )
        .order_by(Question.order_index.asc())
    ).all()

    synthetic_answers_by_category = {
        "backup": "no",
        "access_mfa": "partial",
        "patching": "partial",
        "endpoint": "yes",
        "incident_response": "no",
        "awareness": "yes",
    }

    for q in org_questions:
        db.add(
            Answer(
                organisation_id=org.id,
                assessment_id=org_assessment.id,
                question_id=q.id,
                user_id=officer.id,
                answer_value=synthetic_answers_by_category.get(q.category, "partial"),
                notes="Synthetic demo baseline response",
            )
        )
    db.flush()

    calculate_and_save_assessment_risk(db, org_assessment)
    generate_recommendations_for_assessment(db, org_assessment)

    # 2. Assign an awareness assessment for staff
    awareness_assessment = Assessment(
        organisation_id=org.id,
        created_by_user_id=officer.id,
        title="Q1 2026 Staff Phishing & Ransomware Check (Synthetic Demo)",
        assessment_type=AssessmentType.AWARENESS.value,
        status=AssessmentStatus.DRAFT.value,
    )
    db.add(awareness_assessment)

    # 3. Record a labelled synthetic tabletop drill incident
    db.add(
        Incident(
            organisation_id=org.id,
            reported_by_user_id=employee.id,
            title="Synthetic Tabletop Drill — Suspicious Macro Alert",
            description=(
                "Labelled synthetic drill incident: finance workstation received a "
                "simulated macro-enabled invoice attachment and isolated the host."
            ),
            severity=PriorityLevel.HIGH.value,
            status=IncidentStatus.CONTAINED.value,
            detected_at=datetime.now(UTC),
        )
    )

    db.commit()
    return {
        "status": "seeded",
        "organisation": org.name,
        "admin_email": admin.email,
    }


if __name__ == "__main__":
    with SessionLocal() as session:
        info = seed_demo_company(session)
        print(f"Demo company seed result: {info}")
