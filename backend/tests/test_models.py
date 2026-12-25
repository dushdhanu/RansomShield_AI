from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session

from app.models import (
    Answer,
    Assessment,
    AuditLog,
    Base,
    Incident,
    Organisation,
    Question,
    Recommendation,
    RiskResult,
    User,
)

EXPECTED_TABLES = {
    "organisations",
    "users",
    "assessments",
    "questions",
    "answers",
    "risk_results",
    "recommendations",
    "incidents",
    "audit_logs",
}


def test_metadata_contains_all_expected_tables() -> None:
    assert EXPECTED_TABLES.issubset(set(Base.metadata.tables.keys()))


def test_alembic_upgrade_and_downgrade(tmp_path: Path) -> None:
    db_file = tmp_path / "test_migration.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(backend_dir / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)

    command.upgrade(alembic_cfg, "head")

    engine = create_engine(db_url)
    inspector = inspect(engine)
    assert EXPECTED_TABLES.issubset(set(inspector.get_table_names()))
    engine.dispose()

    command.downgrade(alembic_cfg, "base")

    engine = create_engine(db_url)
    inspector = inspect(engine)
    remaining = set(inspector.get_table_names()) - {"alembic_version"}
    assert remaining == set()
    engine.dispose()


def test_models_crud_roundtrip() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        org = Organisation(name="Demo Cyber Org", industry="Education", size_band="50-200")
        session.add(org)
        session.flush()

        officer = User(
            organisation_id=org.id,
            email="officer@demo-org.local",
            full_name="Demo Officer",
            password_hash="argon2-placeholder-hash",
            role="security_officer",
        )
        session.add(officer)
        session.flush()

        question = Question(
            category="backup",
            question_type="organisation",
            prompt="Are offline immutable backups tested monthly?",
            order_index=1,
        )
        session.add(question)
        session.flush()

        assessment = Assessment(
            organisation_id=org.id,
            created_by_user_id=officer.id,
            title="Q1 Baseline Assessment",
            assessment_type="organisation",
            status="completed",
            overall_score=15,
            overall_risk_level="High",
        )
        session.add(assessment)
        session.flush()

        answer = Answer(
            organisation_id=org.id,
            assessment_id=assessment.id,
            question_id=question.id,
            user_id=officer.id,
            answer_value="partial",
        )
        risk_result = RiskResult(
            organisation_id=org.id,
            assessment_id=assessment.id,
            category="backup",
            impact=5,
            likelihood=3,
            score=15,
            risk_level="High",
            weak_count=0.5,
            total_count=1,
        )
        recommendation = Recommendation(
            organisation_id=org.id,
            assessment_id=assessment.id,
            category="backup",
            priority="high",
            title="Enable immutable offline backups",
            description="Maintain an air-gapped backup copy and test restoration monthly.",
        )
        incident = Incident(
            organisation_id=org.id,
            reported_by_user_id=officer.id,
            title="Synthetic Ransomware Drill",
            description="Tabletop exercise incident record.",
            severity="medium",
            status="contained",
        )
        audit_log = AuditLog(
            organisation_id=org.id,
            user_id=officer.id,
            action="assessment.completed",
            resource_type="assessment",
            resource_id=str(assessment.id),
        )
        session.add_all([answer, risk_result, recommendation, incident, audit_log])
        session.commit()

        assert session.query(Organisation).count() == 1
        assert session.query(User).count() == 1
        assert session.query(Assessment).count() == 1
        assert session.query(Question).count() == 1
        assert session.query(Answer).count() == 1
        assert session.query(RiskResult).count() == 1
        assert session.query(Recommendation).count() == 1
        assert session.query(Incident).count() == 1
        assert session.query(AuditLog).count() == 1

    engine.dispose()
