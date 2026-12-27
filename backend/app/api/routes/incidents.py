from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models import (
    AuditLog,
    Incident,
    IncidentStatus,
    PriorityLevel,
    User,
    UserRole,
)
from app.schemas.incidents import (
    CreateIncidentRequest,
    IncidentListResponse,
    IncidentOut,
    UpdateIncidentRequest,
)

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


@router.post("", response_model=IncidentOut, status_code=status.HTTP_201_CREATED)
def create_incident(
    payload: CreateIncidentRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentOut:
    incident = Incident(
        organisation_id=current_user.organisation_id,
        reported_by_user_id=current_user.id,
        title=payload.title,
        description=payload.description,
        severity=payload.severity.value,
        status=IncidentStatus.OPEN.value,
        detected_at=payload.detected_at or datetime.now(UTC),
    )
    db.add(incident)
    db.flush()

    db.add(
        AuditLog(
            organisation_id=current_user.organisation_id,
            user_id=current_user.id,
            action="incident.created",
            resource_type="incident",
            resource_id=str(incident.id),
            details=f"Reported incident '{incident.title}' with severity '{incident.severity}'",
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(incident)

    return IncidentOut.model_validate(incident)


@router.get("", response_model=IncidentListResponse)
def list_incidents(
    status_filter: IncidentStatus | None = Query(default=None, alias="status"),
    severity: PriorityLevel | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentListResponse:
    stmt = select(Incident).where(
        Incident.organisation_id == current_user.organisation_id
    )
    if current_user.role == UserRole.EMPLOYEE.value:
        stmt = stmt.where(Incident.reported_by_user_id == current_user.id)
    if status_filter is not None:
        stmt = stmt.where(Incident.status == status_filter.value)
    if severity is not None:
        stmt = stmt.where(Incident.severity == severity.value)

    items = db.scalars(stmt.order_by(Incident.id.desc())).all()
    return IncidentListResponse(
        incidents=[IncidentOut.model_validate(item) for item in items]
    )


@router.get("/{incident_id}", response_model=IncidentOut)
def get_incident(
    incident_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentOut:
    incident = db.scalar(
        select(Incident).where(
            Incident.id == incident_id,
            Incident.organisation_id == current_user.organisation_id,
        )
    )
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found in your organisation",
        )

    if (
        current_user.role == UserRole.EMPLOYEE.value
        and incident.reported_by_user_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Employees can only view incidents they reported",
        )

    return IncidentOut.model_validate(incident)


@router.patch("/{incident_id}", response_model=IncidentOut)
def update_incident(
    incident_id: int,
    payload: UpdateIncidentRequest,
    request: Request,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.SECURITY_OFFICER)
    ),
    db: Session = Depends(get_db),
) -> IncidentOut:
    incident = db.scalar(
        select(Incident).where(
            Incident.id == incident_id,
            Incident.organisation_id == current_user.organisation_id,
        )
    )
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found in your organisation",
        )

    fields_set = payload.model_fields_set
    if "title" in fields_set and payload.title is not None:
        incident.title = payload.title
    if "description" in fields_set and payload.description is not None:
        incident.description = payload.description
    if "severity" in fields_set and payload.severity is not None:
        incident.severity = payload.severity.value
    if "detected_at" in fields_set:
        incident.detected_at = payload.detected_at
    if "status" in fields_set and payload.status is not None:
        incident.status = payload.status.value
        if payload.status == IncidentStatus.RESOLVED:
            incident.resolved_at = incident.resolved_at or datetime.now(UTC)
        else:
            incident.resolved_at = None

    db.add(
        AuditLog(
            organisation_id=current_user.organisation_id,
            user_id=current_user.id,
            action="incident.updated",
            resource_type="incident",
            resource_id=str(incident.id),
            details=(
                f"Updated incident status='{incident.status}', "
                f"severity='{incident.severity}'"
            ),
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(incident)

    return IncidentOut.model_validate(incident)
