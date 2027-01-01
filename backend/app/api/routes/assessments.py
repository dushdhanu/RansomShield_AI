from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.seed_questions import seed_default_questions
from app.db.session import get_db
from app.models import (
    Answer,
    AnswerValue,
    Assessment,
    AssessmentStatus,
    AssessmentType,
    AuditLog,
    Question,
    User,
    UserRole,
)
from app.schemas.assessments import (
    AnswerOut,
    AssessmentDetailResponse,
    AssessmentListResponse,
    AssessmentOut,
    CreateAssessmentRequest,
    QuestionListResponse,
    QuestionOut,
    SeedQuestionsResponse,
    SubmitAnswersRequest,
    SubmitAnswersResponse,
)

router = APIRouter(prefix="/api", tags=["assessments"])

ORG_ANSWER_VALUES = {
    AnswerValue.YES.value,
    AnswerValue.PARTIAL.value,
    AnswerValue.NO.value,
    AnswerValue.NOT_SURE.value,
}
AWARENESS_ANSWER_VALUES = {
    AnswerValue.CORRECT.value,
    AnswerValue.WRONG.value,
}


@router.post("/questions/seed", response_model=SeedQuestionsResponse)
def seed_questions_endpoint(
    request: Request,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.SECURITY_OFFICER)
    ),
    db: Session = Depends(get_db),
) -> SeedQuestionsResponse:
    result = seed_default_questions(db)
    db.add(
        AuditLog(
            organisation_id=current_user.organisation_id,
            user_id=current_user.id,
            action="questions.seeded",
            resource_type="question",
            details=f"Seeded default questions (inserted={result['inserted']}, total={result['total']})",
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    return SeedQuestionsResponse(**result)


@router.get("/questions", response_model=QuestionListResponse)
def list_questions(
    question_type: AssessmentType | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuestionListResponse:
    if (
        current_user.role == UserRole.EMPLOYEE.value
        and question_type == AssessmentType.ORGANISATION
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Employees cannot access organisation assessment questions",
        )

    stmt = select(Question).where(Question.is_active.is_(True))
    if current_user.role == UserRole.EMPLOYEE.value:
        stmt = stmt.where(Question.question_type == AssessmentType.AWARENESS.value)
    elif question_type is not None:
        stmt = stmt.where(Question.question_type == question_type.value)

    questions = db.scalars(
        stmt.order_by(Question.question_type.asc(), Question.order_index.asc(), Question.id.asc())
    ).all()
    return QuestionListResponse(
        questions=[QuestionOut.model_validate(q) for q in questions]
    )


@router.post(
    "/assessments",
    response_model=AssessmentOut,
    status_code=status.HTTP_201_CREATED,
)
def assign_assessment(
    payload: CreateAssessmentRequest,
    request: Request,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.SECURITY_OFFICER)
    ),
    db: Session = Depends(get_db),
) -> AssessmentOut:
    # Ensure default questions exist if the table has not been seeded yet.
    has_questions = db.scalar(
        select(Question.id)
        .where(
            Question.question_type == payload.assessment_type.value,
            Question.is_active.is_(True),
        )
        .limit(1)
    )
    if has_questions is None:
        seed_default_questions(db)

    assessment = Assessment(
        organisation_id=current_user.organisation_id,
        created_by_user_id=current_user.id,
        title=payload.title,
        assessment_type=payload.assessment_type.value,
        status=AssessmentStatus.DRAFT.value,
    )
    db.add(assessment)
    db.flush()

    db.add(
        AuditLog(
            organisation_id=current_user.organisation_id,
            user_id=current_user.id,
            action="assessment.assigned",
            resource_type="assessment",
            resource_id=str(assessment.id),
            details=f"Assigned {assessment.assessment_type} assessment '{assessment.title}'",
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(assessment)
    return AssessmentOut.model_validate(assessment)


@router.get("/assessments", response_model=AssessmentListResponse)
def list_assessments(
    assessment_type: AssessmentType | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentListResponse:
    stmt = select(Assessment).where(
        Assessment.organisation_id == current_user.organisation_id
    )

    if current_user.role == UserRole.EMPLOYEE.value:
        if assessment_type == AssessmentType.ORGANISATION:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Employees cannot view organisation assessments",
            )
        stmt = stmt.where(Assessment.assessment_type == AssessmentType.AWARENESS.value)
    elif assessment_type is not None:
        stmt = stmt.where(Assessment.assessment_type == assessment_type.value)

    assessments = db.scalars(stmt.order_by(Assessment.id.desc())).all()
    return AssessmentListResponse(
        assessments=[AssessmentOut.model_validate(a) for a in assessments]
    )


@router.get("/assessments/{assessment_id}", response_model=AssessmentDetailResponse)
def get_assessment_detail(
    assessment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentDetailResponse:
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

    if (
        current_user.role == UserRole.EMPLOYEE.value
        and assessment.assessment_type != AssessmentType.AWARENESS.value
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Employees can only access awareness assessments",
        )

    questions = db.scalars(
        select(Question)
        .where(
            Question.question_type == assessment.assessment_type,
            Question.is_active.is_(True),
        )
        .order_by(Question.order_index.asc(), Question.id.asc())
    ).all()

    # Strict privacy: return only the authenticated user's own answers.
    my_answers = db.scalars(
        select(Answer)
        .where(
            Answer.organisation_id == current_user.organisation_id,
            Answer.assessment_id == assessment.id,
            Answer.user_id == current_user.id,
        )
        .order_by(Answer.question_id.asc())
    ).all()

    return AssessmentDetailResponse(
        assessment=AssessmentOut.model_validate(assessment),
        questions=[QuestionOut.model_validate(q) for q in questions],
        my_answers=[AnswerOut.model_validate(a) for a in my_answers],
    )


@router.post(
    "/assessments/{assessment_id}/submit",
    response_model=SubmitAnswersResponse,
)
def submit_assessment_answers(
    assessment_id: int,
    payload: SubmitAnswersRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SubmitAnswersResponse:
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

    if (
        assessment.assessment_type == AssessmentType.ORGANISATION.value
        and current_user.role == UserRole.EMPLOYEE.value
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins and security officers can submit organisation assessments",
        )

    allowed_values = (
        ORG_ANSWER_VALUES
        if assessment.assessment_type == AssessmentType.ORGANISATION.value
        else AWARENESS_ANSWER_VALUES
    )

    valid_questions = db.scalars(
        select(Question).where(
            Question.question_type == assessment.assessment_type,
            Question.is_active.is_(True),
        )
    ).all()
    valid_question_ids = {q.id for q in valid_questions}

    for item in payload.answers:
        if item.question_id not in valid_question_ids:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=(
                    f"Question {item.question_id} is not an active "
                    f"{assessment.assessment_type} question"
                ),
            )
        if item.answer_value.value not in allowed_values:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=(
                    f"Answer '{item.answer_value.value}' is not valid for "
                    f"{assessment.assessment_type} assessments"
                ),
            )

    existing_answers = {
        a.question_id: a
        for a in db.scalars(
            select(Answer).where(
                Answer.organisation_id == current_user.organisation_id,
                Answer.assessment_id == assessment.id,
                Answer.user_id == current_user.id,
            )
        ).all()
    }

    saved: list[Answer] = []
    for item in payload.answers:
        existing = existing_answers.get(item.question_id)
        if existing is not None:
            existing.answer_value = item.answer_value.value
            existing.notes = item.notes
            saved.append(existing)
        else:
            new_answer = Answer(
                organisation_id=current_user.organisation_id,
                assessment_id=assessment.id,
                question_id=item.question_id,
                user_id=current_user.id,
                answer_value=item.answer_value.value,
                notes=item.notes,
            )
            db.add(new_answer)
            saved.append(new_answer)

    if assessment.status == AssessmentStatus.DRAFT.value:
        assessment.status = AssessmentStatus.SUBMITTED.value

    db.flush()
    db.add(
        AuditLog(
            organisation_id=current_user.organisation_id,
            user_id=current_user.id,
            action="assessment.submitted",
            resource_type="assessment",
            resource_id=str(assessment.id),
            details=f"Submitted {len(saved)} answer(s) for {assessment.assessment_type} assessment",
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(assessment)
    for ans in saved:
        db.refresh(ans)

    return SubmitAnswersResponse(
        assessment=AssessmentOut.model_validate(assessment),
        submitted_count=len(saved),
        answers=[AnswerOut.model_validate(a) for a in saved],
    )
