from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models import Assessment, AuditLog, RiskResult, User, UserRole
from app.schemas.risk import (
    AssessmentRiskSummaryItem,
    CategoryRiskOut,
    RiskReportResponse,
    RiskSummaryResponse,
)
from app.services.risk_engine import (
    CATEGORY_LABELS,
    FORMULA_NOTE,
    PROTOTYPE_DISCLAIMER,
    build_category_explanation,
    build_overall_explanation,
    calculate_and_save_assessment_risk,
)

router = APIRouter(prefix="/api/risk", tags=["risk"])


def _build_report_response(
    assessment: Assessment,
    results: list[RiskResult],
) -> RiskReportResponse:
    ordered = sorted(results, key=lambda r: (-r.score, -r.impact, r.category))
    overall_score = assessment.overall_score or max(r.score for r in ordered)
    overall_risk_level = assessment.overall_risk_level or ordered[0].risk_level

    categories = [
        CategoryRiskOut(
            id=r.id,
            category=r.category,
            category_label=CATEGORY_LABELS.get(r.category, r.category),
            impact=r.impact,
            likelihood=r.likelihood,
            score=r.score,
            risk_level=r.risk_level,
            weak_count=r.weak_count,
            total_count=r.total_count,
            explanation=build_category_explanation(
                category=r.category,
                weak_count=r.weak_count,
                total_count=r.total_count,
                likelihood=r.likelihood,
                impact=r.impact,
                score=r.score,
                risk_level=r.risk_level,
            ),
            calculated_at=r.calculated_at,
        )
        for r in ordered
    ]

    return RiskReportResponse(
        assessment_id=assessment.id,
        assessment_title=assessment.title,
        assessment_type=assessment.assessment_type,
        status=assessment.status,
        overall_score=overall_score,
        overall_risk_level=overall_risk_level,
        overall_explanation=build_overall_explanation(
            overall_score=overall_score,
            overall_risk_level=overall_risk_level,
            categories=ordered,
        ),
        formula_note=FORMULA_NOTE,
        prototype_disclaimer=PROTOTYPE_DISCLAIMER,
        categories=categories,
    )


@router.get("/summary", response_model=RiskSummaryResponse)
def get_risk_summary(
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.SECURITY_OFFICER)
    ),
    db: Session = Depends(get_db),
) -> RiskSummaryResponse:
    assessments = db.scalars(
        select(Assessment)
        .where(Assessment.organisation_id == current_user.organisation_id)
        .order_by(Assessment.id.desc())
    ).all()

    return RiskSummaryResponse(
        assessments=[
            AssessmentRiskSummaryItem(
                assessment_id=a.id,
                title=a.title,
                assessment_type=a.assessment_type,
                status=a.status,
                overall_score=a.overall_score,
                overall_risk_level=a.overall_risk_level,
                created_at=a.created_at,
                completed_at=a.completed_at,
            )
            for a in assessments
        ]
    )


@router.post("/assessments/{assessment_id}/calculate", response_model=RiskReportResponse)
def calculate_assessment_risk(
    assessment_id: int,
    request: Request,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.SECURITY_OFFICER)
    ),
    db: Session = Depends(get_db),
) -> RiskReportResponse:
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
        results = calculate_and_save_assessment_risk(db, assessment)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    db.add(
        AuditLog(
            organisation_id=current_user.organisation_id,
            user_id=current_user.id,
            action="risk.calculated",
            resource_type="assessment",
            resource_id=str(assessment.id),
            details=(
                f"Calculated risk score={assessment.overall_score} "
                f"({assessment.overall_risk_level}) across {len(results)} category(ies)"
            ),
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(assessment)
    for row in results:
        db.refresh(row)

    return _build_report_response(assessment, results)


@router.get("/assessments/{assessment_id}", response_model=RiskReportResponse)
def get_assessment_risk_report(
    assessment_id: int,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.SECURITY_OFFICER)
    ),
    db: Session = Depends(get_db),
) -> RiskReportResponse:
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

    results = db.scalars(
        select(RiskResult).where(
            RiskResult.organisation_id == current_user.organisation_id,
            RiskResult.assessment_id == assessment.id,
        )
    ).all()

    if not results:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Risk report has not been calculated for this assessment yet",
        )

    return _build_report_response(assessment, list(results))
