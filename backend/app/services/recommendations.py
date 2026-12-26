from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Assessment,
    PriorityLevel,
    Recommendation,
    RecommendationStatus,
    RiskCategory,
    RiskResult,
)

MIN_RECOMMENDATION_SCORE = 5

PRIORITY_DUE_DAYS: dict[str, int] = {
    PriorityLevel.CRITICAL.value: 7,
    PriorityLevel.HIGH.value: 14,
    PriorityLevel.MEDIUM.value: 30,
    PriorityLevel.LOW.value: 45,
}

PRIORITY_ORDER: dict[str, int] = {
    PriorityLevel.CRITICAL.value: 0,
    PriorityLevel.HIGH.value: 1,
    PriorityLevel.MEDIUM.value: 2,
    PriorityLevel.LOW.value: 3,
}

CATEGORY_RECOMMENDATION_RULES: dict[str, dict[str, str]] = {
    RiskCategory.BACKUP.value: {
        "title": "Enforce immutable offline backups and regular restore drills",
        "description": (
            "Implement a 3-2-1 backup strategy with at least one air-gapped or "
            "immutable copy, protect backup consoles with dedicated MFA credentials, "
            "and run scheduled restoration tests."
        ),
        "default_owner": "IT Infrastructure Lead",
    },
    RiskCategory.ACCESS_MFA.value: {
        "title": "Enforce MFA and least-privilege access controls",
        "description": (
            "Require phishing-resistant MFA on all VPN, email, and administrative "
            "accounts, separate daily user accounts from admin accounts, and revoke "
            "dormant or departed user access immediately."
        ),
        "default_owner": "Identity & Access Admin",
    },
    RiskCategory.PATCHING.value: {
        "title": "Accelerate vulnerability patching and retire unsupported systems",
        "description": (
            "Patch internet-facing firewalls, VPNs, and servers within 7–14 days, "
            "maintain a complete asset inventory, and decommission or isolate "
            "end-of-life operating systems."
        ),
        "default_owner": "Systems Administrator",
    },
    RiskCategory.ENDPOINT.value: {
        "title": "Harden endpoints, restrict macros, and segment critical networks",
        "description": (
            "Deploy centrally managed endpoint protection/EDR across all devices, "
            "block untrusted Office macros and unauthorized scripts, and segment "
            "servers from user workstations."
        ),
        "default_owner": "Security Operations Lead",
    },
    RiskCategory.INCIDENT_RESPONSE.value: {
        "title": "Maintain an offline ransomware playbook and run tabletop drills",
        "description": (
            "Document clear containment and isolation steps in an offline/printed "
            "playbook, define escalation contacts and roles, and conduct annual "
            "ransomware tabletop exercises."
        ),
        "default_owner": "Security Officer",
    },
    RiskCategory.AWARENESS.value: {
        "title": "Deliver recurring phishing and ransomware awareness training",
        "description": (
            "Provide onboarding and annual ransomware training for all staff, "
            "establish a simple suspicious-email reporting channel, and require "
            "out-of-band verification for urgent credential or payment requests."
        ),
        "default_owner": "Security Awareness Coordinator",
    },
}


def priority_for_risk_score(score: int) -> str | None:
    if score < MIN_RECOMMENDATION_SCORE:
        return None
    if score <= 9:
        return PriorityLevel.MEDIUM.value
    if score <= 16:
        return PriorityLevel.HIGH.value
    return PriorityLevel.CRITICAL.value


def default_due_date_for_priority(
    priority: str,
    reference_date: date | None = None,
) -> date:
    base_date = reference_date or datetime.now(UTC).date()
    days = PRIORITY_DUE_DAYS.get(priority, 30)
    return base_date + timedelta(days=days)


def sort_recommendations(items: list[Recommendation]) -> list[Recommendation]:
    return sorted(
        items,
        key=lambda r: (
            PRIORITY_ORDER.get(r.priority, 99),
            r.due_date or date.max,
            r.id or 0,
        ),
    )


def generate_recommendations_for_assessment(
    db: Session,
    assessment: Assessment,
    reference_date: date | None = None,
) -> list[Recommendation]:
    risk_results = db.scalars(
        select(RiskResult).where(
            RiskResult.organisation_id == assessment.organisation_id,
            RiskResult.assessment_id == assessment.id,
        )
    ).all()

    if not risk_results:
        raise ValueError(
            "Cannot generate recommendations: calculate risk results for this assessment first"
        )

    existing_by_category = {
        rec.category: rec
        for rec in db.scalars(
            select(Recommendation).where(
                Recommendation.organisation_id == assessment.organisation_id,
                Recommendation.assessment_id == assessment.id,
            )
        ).all()
    }

    qualifying: list[Recommendation] = []
    qualifying_categories: set[str] = set()

    for result in risk_results:
        priority = priority_for_risk_score(result.score)
        if priority is None:
            continue

        qualifying_categories.add(result.category)
        rule = CATEGORY_RECOMMENDATION_RULES.get(
            result.category,
            {
                "title": f"Remediate {result.category} ransomware risk",
                "description": (
                    f"Address weaknesses identified in the {result.category} domain "
                    f"(current risk score {result.score}/25)."
                ),
                "default_owner": "Security Officer",
            },
        )

        existing = existing_by_category.get(result.category)
        if existing is not None:
            existing.priority = priority
            if existing.due_date is None:
                existing.due_date = default_due_date_for_priority(
                    priority, reference_date=reference_date
                )
            if not existing.owner:
                existing.owner = rule["default_owner"]
            qualifying.append(existing)
        else:
            rec = Recommendation(
                organisation_id=assessment.organisation_id,
                assessment_id=assessment.id,
                category=result.category,
                priority=priority,
                title=rule["title"],
                description=rule["description"],
                owner=rule["default_owner"],
                status=RecommendationStatus.OPEN.value,
                due_date=default_due_date_for_priority(
                    priority, reference_date=reference_date
                ),
            )
            db.add(rec)
            qualifying.append(rec)

    # Remove previously generated open recommendations for categories that dropped below 5
    for cat, old_rec in existing_by_category.items():
        if cat not in qualifying_categories and old_rec.status == RecommendationStatus.OPEN.value:
            db.delete(old_rec)

    db.flush()
    return sort_recommendations(qualifying)
