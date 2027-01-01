from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models import AuditLog, Organisation, User, UserRole
from app.schemas.auth import (
    AuthMeResponse,
    AuthResponse,
    LoginRequest,
    OrganisationOut,
    RegisterOrgRequest,
    UserOut,
)

router = APIRouter(prefix="/api/auth", tags=["authentication"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_organisation(
    payload: RegisterOrgRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthResponse:
    existing_org = db.scalar(
        select(Organisation).where(
            func.lower(Organisation.name) == payload.organisation_name.lower()
        )
    )
    if existing_org is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An organisation with this name already exists",
        )

    existing_user = db.scalar(
        select(User).where(func.lower(User.email) == payload.email.lower())
    )
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists",
        )

    organisation = Organisation(
        name=payload.organisation_name,
        industry=payload.industry,
        size_band=payload.size_band,
    )
    db.add(organisation)
    db.flush()

    admin_user = User(
        organisation_id=organisation.id,
        email=payload.email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role=UserRole.ADMIN.value,
        is_active=True,
    )
    db.add(admin_user)
    db.flush()

    db.add(
        AuditLog(
            organisation_id=organisation.id,
            user_id=admin_user.id,
            action="auth.register_organisation",
            resource_type="organisation",
            resource_id=str(organisation.id),
            details=f"Registered organisation '{organisation.name}' with initial admin user",
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(organisation)
    db.refresh(admin_user)

    token = create_access_token(
        user_id=admin_user.id,
        organisation_id=organisation.id,
        role=admin_user.role,
    )

    return AuthResponse(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(admin_user),
        organisation=OrganisationOut.model_validate(organisation),
    )


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthResponse:
    user = db.scalar(select(User).where(func.lower(User.email) == payload.email.lower()))

    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if payload.role is not None and user.role != payload.role.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"This account is registered as '{user.role}'. "
                "Please select the matching role to sign in."
            ),
        )

    organisation = db.get(Organisation, user.organisation_id)
    if organisation is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Organisation not found",
        )

    db.add(
        AuditLog(
            organisation_id=organisation.id,
            user_id=user.id,
            action="auth.login",
            resource_type="user",
            resource_id=str(user.id),
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()

    token = create_access_token(
        user_id=user.id,
        organisation_id=organisation.id,
        role=user.role,
    )

    return AuthResponse(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
        organisation=OrganisationOut.model_validate(organisation),
    )


@router.get("/me", response_model=AuthMeResponse)
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AuthMeResponse:
    organisation = db.get(Organisation, current_user.organisation_id)
    if organisation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organisation not found",
        )
    return AuthMeResponse(
        user=UserOut.model_validate(current_user),
        organisation=OrganisationOut.model_validate(organisation),
    )


@router.get("/admin-check")
def admin_check(
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict[str, int | str]:
    return {
        "status": "ok",
        "role": current_user.role,
        "organisation_id": current_user.organisation_id,
    }
