from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.organisation import Organisation


class Assessment(TimestampMixin, Base):
    __tablename__ = "assessments"
    __table_args__ = (
        CheckConstraint(
            "assessment_type IN ('organisation', 'awareness')",
            name="ck_assessments_type",
        ),
        CheckConstraint(
            "status IN ('draft', 'submitted', 'completed')",
            name="ck_assessments_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organisation_id: Mapped[int] = mapped_column(
        ForeignKey("organisations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    assessment_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="organisation",
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    overall_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    overall_risk_level: Mapped[str | None] = mapped_column(String(16), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    organisation: Mapped[Organisation] = relationship(back_populates="assessments")
    answers: Mapped[list[Answer]] = relationship(
        back_populates="assessment",
        cascade="all, delete-orphan",
    )
    risk_results: Mapped[list[RiskResult]] = relationship(
        back_populates="assessment",
        cascade="all, delete-orphan",
    )
    recommendations: Mapped[list[Recommendation]] = relationship(
        back_populates="assessment",
        cascade="all, delete-orphan",
    )


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = (
        CheckConstraint(
            "category IN ('backup', 'access_mfa', 'patching', 'endpoint', 'incident_response', 'awareness')",
            name="ck_questions_category",
        ),
        CheckConstraint(
            "question_type IN ('organisation', 'awareness')",
            name="ck_questions_type",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    category: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    question_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    help_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class Answer(TimestampMixin, Base):
    __tablename__ = "answers"
    __table_args__ = (
        CheckConstraint(
            "answer_value IN ('yes', 'partial', 'no', 'not_sure', 'correct', 'wrong')",
            name="ck_answers_value",
        ),
        UniqueConstraint(
            "assessment_id",
            "question_id",
            "user_id",
            name="uq_answers_assessment_question_user",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organisation_id: Mapped[int] = mapped_column(
        ForeignKey("organisations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    assessment_id: Mapped[int] = mapped_column(
        ForeignKey("assessments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[int] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    answer_value: Mapped[str] = mapped_column(String(16), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    assessment: Mapped[Assessment] = relationship(back_populates="answers")


class RiskResult(Base):
    __tablename__ = "risk_results"
    __table_args__ = (
        CheckConstraint(
            "category IN ('backup', 'access_mfa', 'patching', 'endpoint', 'incident_response', 'awareness')",
            name="ck_risk_results_category",
        ),
        CheckConstraint("impact BETWEEN 1 AND 5", name="ck_risk_results_impact"),
        CheckConstraint("likelihood BETWEEN 1 AND 5", name="ck_risk_results_likelihood"),
        CheckConstraint("score BETWEEN 1 AND 25", name="ck_risk_results_score"),
        CheckConstraint(
            "risk_level IN ('Low', 'Medium', 'High', 'Critical')",
            name="ck_risk_results_level",
        ),
        UniqueConstraint(
            "assessment_id",
            "category",
            name="uq_risk_results_assessment_category",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organisation_id: Mapped[int] = mapped_column(
        ForeignKey("organisations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    assessment_id: Mapped[int] = mapped_column(
        ForeignKey("assessments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    impact: Mapped[int] = mapped_column(Integer, nullable=False)
    likelihood: Mapped[int] = mapped_column(Integer, nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False)
    weak_count: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    total_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    calculated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    organisation: Mapped[Organisation] = relationship(back_populates="risk_results")
    assessment: Mapped[Assessment] = relationship(back_populates="risk_results")


class Recommendation(TimestampMixin, Base):
    __tablename__ = "recommendations"
    __table_args__ = (
        CheckConstraint(
            "category IN ('backup', 'access_mfa', 'patching', 'endpoint', 'incident_response', 'awareness')",
            name="ck_recommendations_category",
        ),
        CheckConstraint(
            "priority IN ('low', 'medium', 'high', 'critical')",
            name="ck_recommendations_priority",
        ),
        CheckConstraint(
            "status IN ('open', 'in_progress', 'completed')",
            name="ck_recommendations_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    organisation_id: Mapped[int] = mapped_column(
        ForeignKey("organisations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    assessment_id: Mapped[int | None] = mapped_column(
        ForeignKey("assessments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    category: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    priority: Mapped[str] = mapped_column(String(16), nullable=False, default="medium")
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    owner: Mapped[str | None] = mapped_column(String(150), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="open")
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    organisation: Mapped[Organisation] = relationship(back_populates="recommendations")
    assessment: Mapped[Assessment | None] = relationship(back_populates="recommendations")
