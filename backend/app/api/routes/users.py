import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.security import hash_password
from app.db.session import get_db
from app.models import AuditLog, User, UserRole
from app.schemas.auth import UserOut
from app.schemas.users import CreateUserRequest, CreateUserResponse, UserListResponse

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=UserListResponse)
def list_users(
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> UserListResponse:
    users = db.scalars(
        select(User)
        .where(User.organisation_id == current_user.organisation_id)
        .order_by(User.id.asc())
    ).all()
    return UserListResponse(users=[UserOut.model_validate(u) for u in users])


@router.post("", response_model=CreateUserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: CreateUserRequest,
    request: Request,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> CreateUserResponse:
    existing = db.scalar(
        select(User).where(func.lower(User.email) == payload.email.lower())
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists",
        )

    temp_password = payload.temporary_password or secrets.token_urlsafe(12)

    new_user = User(
        organisation_id=current_user.organisation_id,
        email=payload.email,
        full_name=payload.full_name,
        password_hash=hash_password(temp_password),
        role=payload.role.value,
        is_active=True,
    )
    db.add(new_user)
    db.flush()

    db.add(
        AuditLog(
            organisation_id=current_user.organisation_id,
            user_id=current_user.id,
            action="user.created",
            resource_type="user",
            resource_id=str(new_user.id),
            details=f"Created user '{new_user.email}' with role '{new_user.role}'",
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(new_user)

    return CreateUserResponse(
        user=UserOut.model_validate(new_user),
        temporary_password=temp_password,
    )


@router.patch("/{user_id}/deactivate", response_model=UserOut)
def deactivate_user(
    user_id: int,
    request: Request,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> UserOut:
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own admin account",
        )

    target = db.scalar(
        select(User).where(
            User.id == user_id,
            User.organisation_id == current_user.organisation_id,
        )
    )
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found in your organisation",
        )

    target.is_active = False
    db.add(
        AuditLog(
            organisation_id=current_user.organisation_id,
            user_id=current_user.id,
            action="user.deactivated",
            resource_type="user",
            resource_id=str(target.id),
            details=f"Deactivated user '{target.email}'",
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(target)

    return UserOut.model_validate(target)
