from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import AnswerValue, AssessmentType


class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category: str
    question_type: str
    prompt: str
    help_text: str | None = None
    order_index: int
    is_active: bool


class QuestionListResponse(BaseModel):
    questions: list[QuestionOut]


class SeedQuestionsResponse(BaseModel):
    inserted: int
    total: int


class CreateAssessmentRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    assessment_type: AssessmentType = AssessmentType.ORGANISATION

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Assessment title must be at least 2 characters")
        return cleaned


class AssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organisation_id: int
    created_by_user_id: int | None = None
    title: str
    assessment_type: str
    status: str
    overall_score: int | None = None
    overall_risk_level: str | None = None
    created_at: datetime
    completed_at: datetime | None = None


class AssessmentListResponse(BaseModel):
    assessments: list[AssessmentOut]


class AnswerIn(BaseModel):
    question_id: int = Field(gt=0)
    answer_value: AnswerValue
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("notes")
    @classmethod
    def strip_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class AnswerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    assessment_id: int
    question_id: int
    user_id: int
    answer_value: str
    notes: str | None = None
    updated_at: datetime


class SubmitAnswersRequest(BaseModel):
    answers: list[AnswerIn] = Field(min_length=1)

    @field_validator("answers")
    @classmethod
    def no_duplicate_questions(cls, value: list[AnswerIn]) -> list[AnswerIn]:
        seen: set[int] = set()
        for item in value:
            if item.question_id in seen:
                raise ValueError(
                    f"Duplicate answer provided for question_id={item.question_id}"
                )
            seen.add(item.question_id)
        return value


class AssessmentDetailResponse(BaseModel):
    assessment: AssessmentOut
    questions: list[QuestionOut]
    my_answers: list[AnswerOut]


class SubmitAnswersResponse(BaseModel):
    assessment: AssessmentOut
    submitted_count: int
    answers: list[AnswerOut]
