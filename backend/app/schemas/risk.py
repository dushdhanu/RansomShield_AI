from datetime import datetime

from pydantic import BaseModel


class CategoryRiskOut(BaseModel):
    id: int
    category: str
    category_label: str
    impact: int
    likelihood: int
    score: int
    risk_level: str
    weak_count: float
    total_count: int
    explanation: str
    calculated_at: datetime


class RiskReportResponse(BaseModel):
    assessment_id: int
    assessment_title: str
    assessment_type: str
    status: str
    overall_score: int
    overall_risk_level: str
    overall_explanation: str
    formula_note: str
    prototype_disclaimer: str
    categories: list[CategoryRiskOut]


class AssessmentRiskSummaryItem(BaseModel):
    assessment_id: int
    title: str
    assessment_type: str
    status: str
    overall_score: int | None = None
    overall_risk_level: str | None = None
    created_at: datetime
    completed_at: datetime | None = None


class RiskSummaryResponse(BaseModel):
    assessments: list[AssessmentRiskSummaryItem]
