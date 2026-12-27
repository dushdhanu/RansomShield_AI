from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import PriorityLevel, RecommendationStatus


class RecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organisation_id: int
    assessment_id: int | None = None
    category: str
    priority: str
    title: str
    description: str
    owner: str | None = None
    status: str
    due_date: date | None = None
    created_at: datetime
    updated_at: datetime


class RecommendationListResponse(BaseModel):
    recommendations: list[RecommendationOut]


class GenerateRecommendationsResponse(BaseModel):
    assessment_id: int
    generated_count: int
    recommendations: list[RecommendationOut]


class UpdateRecommendationRequest(BaseModel):
    owner: str | None = Field(default=None, max_length=150)
    status: RecommendationStatus | None = None
    due_date: date | None = None
    priority: PriorityLevel | None = None

    @field_validator("owner")
    @classmethod
    def strip_owner(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None
