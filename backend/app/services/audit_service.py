from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.entities import AuditLog


def record_audit_event(
    db: Session,
    organization_id: str,
    event_type: str,
    entity_type: str,
    summary: str,
    startup_id: Optional[str] = None,
    user_id: Optional[str] = None,
    entity_id: Optional[str] = None,
    trace_id: str = "system-trace",
    actor_type: str = "user",
    actor_role: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    model_version: Optional[str] = None,
    prompt_version: Optional[str] = None,
    duration_ms: Optional[float] = None,
    token_usage: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    """Persist an auditable system or user event without storing hidden chain-of-thought."""
    entry = AuditLog(
        organization_id=organization_id,
        startup_id=startup_id,
        user_id=user_id,
        trace_id=trace_id,
        event_type=event_type,
        entity_type=entity_type,
        entity_id=entity_id,
        actor_type=actor_type,
        actor_role=actor_role,
        summary=summary,
        details=details or {},
        model_version=model_version,
        prompt_version=prompt_version,
        duration_ms=duration_ms,
        token_usage=token_usage,
    )
    db.add(entry)
    db.flush()
    return entry
