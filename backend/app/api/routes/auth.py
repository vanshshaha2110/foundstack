import re
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import hash_password, verify_password, create_access_token
from app.models.entities import User, Organization
from app.schemas.common import (
    RegisterRequest,
    LoginRequest,
    AuthTokenResponse,
    UserResponse,
)
from app.api.deps import get_current_user
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "org"
    return f"{base}-{uuid.uuid4().hex[:6]}"


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register_founder(payload: RegisterRequest, db: Session = Depends(get_db)):
    email_norm = payload.email.lower().strip()
    if "@" not in email_norm or "." not in email_norm.split("@")[-1]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please provide a valid email address.",
        )

    existing = db.query(User).filter(User.email == email_norm).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    org_name = (
        payload.organization_name.strip()
        if payload.organization_name and payload.organization_name.strip()
        else f"{payload.full_name.strip()}'s Venture Organization"
    )
    org = Organization(
        name=org_name,
        slug=_slugify(org_name),
        plan_tier="founder_pro",
    )
    db.add(org)
    db.flush()

    user = User(
        organization_id=org.id,
        email=email_norm,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="founder",
        is_active=True,
    )
    db.add(user)
    db.flush()

    record_audit_event(
        db=db,
        organization_id=org.id,
        user_id=user.id,
        event_type="auth.user.registered",
        entity_type="user",
        entity_id=user.id,
        actor_type="user",
        actor_role="founder",
        summary=f"Founder '{user.full_name}' ({user.email}) registered organization '{org.name}'.",
        details={"email": user.email, "organization_id": org.id},
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(
        subject=user.id,
        organization_id=org.id,
        email=user.email,
    )
    return AuthTokenResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
        organization_name=org.name,
    )


@router.post("/login", response_model=AuthTokenResponse)
def login_founder(payload: LoginRequest, db: Session = Depends(get_db)):
    email_norm = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email_norm).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled.",
        )

    org = db.query(Organization).filter(Organization.id == user.organization_id).first()
    record_audit_event(
        db=db,
        organization_id=user.organization_id,
        user_id=user.id,
        event_type="auth.user.login",
        entity_type="user",
        entity_id=user.id,
        actor_type="user",
        actor_role=user.role,
        summary=f"Founder '{user.full_name}' logged in.",
        details={"email": user.email},
    )
    db.commit()

    token = create_access_token(
        subject=user.id,
        organization_id=user.organization_id,
        email=user.email,
    )
    return AuthTokenResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
        organization_name=org.name if org else "Organization",
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse.model_validate(current_user)


@router.post("/logout")
def logout_founder(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record_audit_event(
        db=db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        event_type="auth.user.logout",
        entity_type="user",
        entity_id=current_user.id,
        actor_type="user",
        actor_role=current_user.role,
        summary=f"Founder '{current_user.full_name}' logged out.",
    )
    db.commit()
    return {"status": "logged_out", "message": "Session terminated."}
