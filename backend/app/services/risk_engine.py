import math
from collections import defaultdict
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Answer,
    AnswerValue,
    Assessment,
    AssessmentStatus,
    Question,
    RiskCategory,
    RiskLevel,
    RiskResult,
)

PROTOTYPE_DISCLAIMER = (
    "Note: These risk scores use rule-based criteria for internal company "
    "readiness assessment and do not represent a certified security standard."
)

FORMULA_NOTE = (
    "likelihood = 1 + floor(4 * weak / total + 0.5); "
    "score = likelihood * impact; "
    "overall score = highest category score "
    "(Low: 1–4, Medium: 5–9, High: 10–16, Critical: 17–25)."
)

CATEGORY_IMPACTS: dict[str, int] = {
    RiskCategory.BACKUP.value: 5,
    RiskCategory.ACCESS_MFA.value: 5,
    RiskCategory.PATCHING.value: 4,
    RiskCategory.ENDPOINT.value: 4,
    RiskCategory.INCIDENT_RESPONSE.value: 4,
    RiskCategory.AWARENESS.value: 3,
}

CATEGORY_LABELS: dict[str, str] = {
    RiskCategory.BACKUP.value: "Backup & Recovery",
    RiskCategory.ACCESS_MFA.value: "Access Control & MFA",
    RiskCategory.PATCHING.value: "Patch Management",
    RiskCategory.ENDPOINT.value: "Endpoint Protection",
    RiskCategory.INCIDENT_RESPONSE.value: "Incident Response",
    RiskCategory.AWARENESS.value: "Security Awareness",
}

ANSWER_WEAKNESS: dict[str, float] = {
    AnswerValue.YES.value: 0.0,
    AnswerValue.PARTIAL.value: 0.5,
    AnswerValue.NO.value: 1.0,
    AnswerValue.NOT_SURE.value: 1.0,
    AnswerValue.CORRECT.value: 0.0,
    AnswerValue.WRONG.value: 1.0,
}


def get_category_impact(category: str) -> int:
    if category not in CATEGORY_IMPACTS:
        raise ValueError(f"Unknown risk category: {category}")
    return CATEGORY_IMPACTS[category]


def get_answer_weakness(answer_value: str) -> float:
    if answer_value not in ANSWER_WEAKNESS:
        raise ValueError(f"Unknown answer value: {answer_value}")
    return ANSWER_WEAKNESS[answer_value]


def calculate_likelihood(weak: float, total: int) -> int:
    if total <= 0:
        raise ValueError("Total answer count must be greater than zero")
    if weak < 0 or weak > total:
        raise ValueError("Weakness total must be between 0 and total")
    return 1 + math.floor(4 * weak / total + 0.5)


def calculate_score(likelihood: int, impact: int) -> int:
    if not (1 <= likelihood <= 5):
        raise ValueError("Likelihood must be between 1 and 5")
    if not (1 <= impact <= 5):
        raise ValueError("Impact must be between 1 and 5")
    return likelihood * impact


def classify_risk_level(score: int) -> str:
    if 1 <= score <= 4:
        return RiskLevel.LOW.value
    if 5 <= score <= 9:
        return RiskLevel.MEDIUM.value
    if 10 <= score <= 16:
        return RiskLevel.HIGH.value
    if 17 <= score <= 25:
        return RiskLevel.CRITICAL.value
    raise ValueError(f"Risk score out of valid range (1–25): {score}")


def build_category_explanation(
    *,
    category: str,
    weak_count: float,
    total_count: int,
    likelihood: int,
    impact: int,
    score: int,
    risk_level: str,
) -> str:
    label = CATEGORY_LABELS.get(category, category)
    weak_str = f"{weak_count:g}"
    ratio_pct = round((weak_count / total_count) * 100) if total_count > 0 else 0
    return (
        f"{label} recorded {weak_str} weakness point(s) out of {total_count} answer(s) "
        f"({ratio_pct}% weakness), producing Likelihood {likelihood}/5 × Impact {impact}/5 "
        f"= Score {score}/25 ({risk_level} risk)."
    )


def build_overall_explanation(
    *,
    overall_score: int,
    overall_risk_level: str,
    categories: list[RiskResult],
) -> str:
    drivers = [
        CATEGORY_LABELS.get(r.category, r.category)
        for r in categories
        if r.score == overall_score
    ]
    driver_text = ", ".join(drivers) if drivers else "the assessed categories"
    return (
        f"Overall risk is {overall_risk_level} ({overall_score}/25), determined by "
        f"the highest-scoring category: {driver_text}."
    )


def calculate_and_save_assessment_risk(
    db: Session,
    assessment: Assessment,
) -> list[RiskResult]:
    rows = db.execute(
        select(Answer.answer_value, Question.category)
        .join(Question, Answer.question_id == Question.id)
        .where(
            Answer.organisation_id == assessment.organisation_id,
            Answer.assessment_id == assessment.id,
        )
    ).all()

    if not rows:
        raise ValueError("Cannot calculate risk: assessment has no submitted answers")

    grouped: dict[str, list[float]] = defaultdict(list)
    for answer_value, category in rows:
        grouped[category].append(get_answer_weakness(answer_value))

    existing_by_category = {
        r.category: r
        for r in db.scalars(
            select(RiskResult).where(
                RiskResult.organisation_id == assessment.organisation_id,
                RiskResult.assessment_id == assessment.id,
            )
        ).all()
    }

    now = datetime.now(UTC)
    saved: list[RiskResult] = []

    # Remove stale categories no longer present in answers
    for stale_category, stale_row in existing_by_category.items():
        if stale_category not in grouped:
            db.delete(stale_row)

    for category, weakness_values in grouped.items():
        total_count = len(weakness_values)
        weak_count = float(sum(weakness_values))
        impact = get_category_impact(category)
        likelihood = calculate_likelihood(weak_count, total_count)
        score = calculate_score(likelihood, impact)
        risk_level = classify_risk_level(score)

        existing = existing_by_category.get(category)
        if existing is not None:
            existing.impact = impact
            existing.likelihood = likelihood
            existing.score = score
            existing.risk_level = risk_level
            existing.weak_count = weak_count
            existing.total_count = total_count
            existing.calculated_at = now
            saved.append(existing)
        else:
            row = RiskResult(
                organisation_id=assessment.organisation_id,
                assessment_id=assessment.id,
                category=category,
                impact=impact,
                likelihood=likelihood,
                score=score,
                risk_level=risk_level,
                weak_count=weak_count,
                total_count=total_count,
                calculated_at=now,
            )
            db.add(row)
            saved.append(row)

    overall_score = max(r.score for r in saved)
    overall_risk_level = classify_risk_level(overall_score)

    assessment.overall_score = overall_score
    assessment.overall_risk_level = overall_risk_level
    assessment.status = AssessmentStatus.COMPLETED.value
    assessment.completed_at = now

    db.flush()
    saved.sort(key=lambda r: (-r.score, -r.impact, r.category))
    return saved
