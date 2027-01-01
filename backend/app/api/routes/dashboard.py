from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import (
    Answer,
    Assessment,
    AssessmentStatus,
    AssessmentType,
    Incident,
    IncidentStatus,
    Organisation,
    Question,
    Recommendation,
    RecommendationStatus,
    User,
    UserRole,
)
from app.schemas.dashboard import DashboardSummaryResponse

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummaryResponse:
    org = db.get(Organisation, current_user.organisation_id)
    if org is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organisation not found",
        )

    org_id = current_user.organisation_id
    is_employee = current_user.role == UserRole.EMPLOYEE.value

    awareness_assessments_total = (
        db.scalar(
            select(func.count(Assessment.id)).where(
                Assessment.organisation_id == org_id,
                Assessment.assessment_type == AssessmentType.AWARENESS.value,
            )
        )
        or 0
    )

    awareness_questions_total = (
        db.scalar(
            select(func.count(Question.id)).where(
                Question.question_type == AssessmentType.AWARENESS.value,
                Question.is_active.is_(True),
            )
        )
        or 0
    )

    my_awareness_answered_count = (
        db.scalar(
            select(func.count(Answer.id))
            .join(Assessment, Answer.assessment_id == Assessment.id)
            .where(
                Answer.organisation_id == org_id,
                Answer.user_id == current_user.id,
                Assessment.assessment_type == AssessmentType.AWARENESS.value,
            )
        )
        or 0
    )

    incident_stmt = select(Incident).where(Incident.organisation_id == org_id)
    if is_employee:
        incident_stmt = incident_stmt.where(
            Incident.reported_by_user_id == current_user.id
        )
    incidents = db.scalars(incident_stmt).all()
    open_incidents = sum(1 for i in incidents if i.status == IncidentStatus.OPEN.value)
    active_incidents = sum(
        1 for i in incidents if i.status != IncidentStatus.RESOLVED.value
    )
    resolved_incidents = sum(
        1 for i in incidents if i.status == IncidentStatus.RESOLVED.value
    )

    if is_employee:
        return DashboardSummaryResponse(
            role=current_user.role,
            organisation_name=org.name,
            awareness_assessments_total=awareness_assessments_total,
            awareness_questions_total=awareness_questions_total,
            my_awareness_answered_count=my_awareness_answered_count,
            open_incidents=open_incidents,
            active_incidents=active_incidents,
            resolved_incidents=resolved_incidents,
        )

    org_assessments = db.scalars(
        select(Assessment)
        .where(
            Assessment.organisation_id == org_id,
            Assessment.assessment_type == AssessmentType.ORGANISATION.value,
        )
        .order_by(Assessment.id.desc())
    ).all()

    org_assessments_total = len(org_assessments)
    org_assessments_completed = sum(
        1 for a in org_assessments if a.status == AssessmentStatus.COMPLETED.value
    )

    latest_scored = next(
        (a for a in org_assessments if a.overall_score is not None),
        None,
    )

    recs = db.scalars(
        select(Recommendation).where(Recommendation.organisation_id == org_id)
    ).all()
    open_recs = sum(1 for r in recs if r.status == RecommendationStatus.OPEN.value)
    in_progress_recs = sum(
        1 for r in recs if r.status == RecommendationStatus.IN_PROGRESS.value
    )
    completed_recs = sum(
        1 for r in recs if r.status == RecommendationStatus.COMPLETED.value
    )

    total_users: int | None = None
    if current_user.role == UserRole.ADMIN.value:
        total_users = (
            db.scalar(
                select(func.count(User.id)).where(User.organisation_id == org_id)
            )
            or 0
        )

    return DashboardSummaryResponse(
        role=current_user.role,
        organisation_name=org.name,
        overall_risk_score=latest_scored.overall_score if latest_scored else None,
        overall_risk_level=latest_scored.overall_risk_level if latest_scored else None,
        latest_scored_assessment_title=latest_scored.title if latest_scored else None,
        org_assessments_total=org_assessments_total,
        org_assessments_completed=org_assessments_completed,
        awareness_assessments_total=awareness_assessments_total,
        awareness_questions_total=awareness_questions_total,
        my_awareness_answered_count=my_awareness_answered_count,
        open_recommendations=open_recs,
        in_progress_recommendations=in_progress_recs,
        completed_recommendations=completed_recs,
        open_incidents=open_incidents,
        active_incidents=active_incidents,
        resolved_incidents=resolved_incidents,
        total_users=total_users,
    )
