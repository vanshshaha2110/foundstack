from typing import Optional
from fastapi import Depends, HTTPException, Header, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db, apply_tenant_rls_context
from app.core.security import decode_access_token
from app.models.entities import User, Startup, StartupMember

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate user from Bearer JWT token and set tenant RLS context."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Provide a valid Bearer token.",
        )
    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        )
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user account no longer exists or is inactive.",
        )
    apply_tenant_rls_context(db, user.organization_id)
    return user


def get_authorized_startup(
    startup_id: str,
    current_user: User,
    db: Session,
) -> Startup:
    """Verify that the startup exists AND belongs to the current user's organization/membership."""
    startup = db.query(Startup).filter(Startup.id == startup_id).first()
    if not startup:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Startup not found.",
        )
    if startup.organization_id != current_user.organization_id:
        # Strict cross-tenant isolation: never allow one org/founder to access another's startup
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You do not have permission to access this organization's startup.",
        )
    membership = (
        db.query(StartupMember)
        .filter(
            StartupMember.startup_id == startup.id,
            StartupMember.user_id == current_user.id,
        )
        .first()
    )
    if not membership and current_user.organization_id != startup.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You are not a member of this startup.",
        )
    return startup
