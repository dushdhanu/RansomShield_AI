from pydantic import BaseModel


class DashboardSummaryResponse(BaseModel):
    role: str
    organisation_name: str
    overall_risk_score: int | None = None
    overall_risk_level: str | None = None
    latest_scored_assessment_title: str | None = None
    org_assessments_total: int = 0
    org_assessments_completed: int = 0
    awareness_assessments_total: int = 0
    awareness_questions_total: int = 0
    my_awareness_answered_count: int = 0
    open_recommendations: int = 0
    in_progress_recommendations: int = 0
    completed_recommendations: int = 0
    open_incidents: int = 0
    active_incidents: int = 0
    resolved_incidents: int = 0
    total_users: int | None = None
