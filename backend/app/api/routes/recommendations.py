from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models import (
    Assessment,
    AuditLog,
    PriorityLevel,
    Recommendation,
    RecommendationStatus,
    RiskCategory,
    User,
    UserRole,
)
from app.schemas.recommendations import (
    GenerateRecommendationsResponse,
    RecommendationListResponse,
    RecommendationOut,
    UpdateRecommendationRequest,
)
from app.services.recommendations import (
    generate_recommendations_for_assessment,
    sort_recommendations,
)

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.post(
    "/assessments/{assessment_id}/generate",
    response_model=GenerateRecommendationsResponse,
)
def generate_assessment_recommendations(
    assessment_id: int,
    request: Request,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.SECURITY_OFFICER)
    ),
    db: Session = Depends(get_db),
) -> GenerateRecommendationsResponse:
    assessment = db.scalar(
        select(Assessment).where(
            Assessment.id == assessment_id,
            Assessment.organisation_id == current_user.organisation_id,
        )
    )
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assessment not found in your organisation",
        )

    try:
        items = generate_recommendations_for_assessment(db, assessment)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    db.add(
        AuditLog(
            organisation_id=current_user.organisation_id,
            user_id=current_user.id,
            action="recommendations.generated",
            resource_type="assessment",
            resource_id=str(assessment.id),
            details=f"Generated {len(items)} rule-based recommendation(s) for score >= 5 categories",
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    for item in items:
        db.refresh(item)

    return GenerateRecommendationsResponse(
        assessment_id=assessment.id,
        generated_count=len(items),
        recommendations=[RecommendationOut.model_validate(i) for i in items],
    )


@router.get("", response_model=RecommendationListResponse)
def list_recommendations(
    assessment_id: int | None = Query(default=None),
    status_filter: RecommendationStatus | None = Query(default=None, alias="status"),
    priority: PriorityLevel | None = Query(default=None),
    category: RiskCategory | None = Query(default=None),
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.SECURITY_OFFICER)
    ),
    db: Session = Depends(get_db),
) -> RecommendationListResponse:
    stmt = select(Recommendation).where(
        Recommendation.organisation_id == current_user.organisation_id
    )
    if assessment_id is not None:
        stmt = stmt.where(Recommendation.assessment_id == assessment_id)
    if status_filter is not None:
        stmt = stmt.where(Recommendation.status == status_filter.value)
    if priority is not None:
        stmt = stmt.where(Recommendation.priority == priority.value)
    if category is not None:
        stmt = stmt.where(Recommendation.category == category.value)

    items = sort_recommendations(list(db.scalars(stmt).all()))
    return RecommendationListResponse(
        recommendations=[RecommendationOut.model_validate(i) for i in items]
    )


@router.patch("/{recommendation_id}", response_model=RecommendationOut)
def update_recommendation(
    recommendation_id: int,
    payload: UpdateRecommendationRequest,
    request: Request,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.SECURITY_OFFICER)
    ),
    db: Session = Depends(get_db),
) -> RecommendationOut:
    rec = db.scalar(
        select(Recommendation).where(
            Recommendation.id == recommendation_id,
            Recommendation.organisation_id == current_user.organisation_id,
        )
    )
    if rec is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recommendation not found in your organisation",
        )

    fields_set = payload.model_fields_set
    if "owner" in fields_set:
        rec.owner = payload.owner
    if "status" in fields_set and payload.status is not None:
        rec.status = payload.status.value
    if "due_date" in fields_set:
        rec.due_date = payload.due_date
    if "priority" in fields_set and payload.priority is not None:
        rec.priority = payload.priority.value

    db.add(
        AuditLog(
            organisation_id=current_user.organisation_id,
            user_id=current_user.id,
            action="recommendation.updated",
            resource_type="recommendation",
            resource_id=str(rec.id),
            details=(
                f"Updated recommendation status='{rec.status}', "
                f"priority='{rec.priority}', owner='{rec.owner}', due_date='{rec.due_date}'"
            ),
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(rec)

    return RecommendationOut.model_validate(rec)
