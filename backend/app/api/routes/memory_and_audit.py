from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.models.entities import User, MemoryRecord, AuditLog, EvaluationRun
from app.schemas.common import (
    MemoryCreateOrUpdateRequest,
    BudgetCalculationRequest,
    BudgetCalculationResult,
    TimelineEstimateRequest,
    TimelineEstimateResult,
)
from app.api.deps import get_current_user, get_authorized_startup
from app.services.memory_service import create_or_supersede_memory
from app.services.evaluation_service import execute_evaluation_benchmark
from app.tools.budget_calculator import calculate_budget
from app.tools.timeline_estimator import estimate_timeline
from app.seed import seed_aditya_demo

router = APIRouter(tags=["Memory, Audit, Tools, Evaluation & System"])


class EvaluationTriggerRequest(BaseModel):
    startup_id: Optional[str] = None
    scenario_limit: int = Field(default=60, ge=5, le=100)


class RuntimeConfigUpdateRequest(BaseModel):
    default_llm_provider: Optional[str] = None
    openai_api_key: Optional[str] = None
    openai_model: Optional[str] = None
    gemini_api_key: Optional[str] = None
    gemini_model: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    max_meeting_participants: Optional[int] = Field(default=None, ge=2, le=7)
    max_meeting_rounds: Optional[int] = Field(default=None, ge=1, le=5)


@router.get("/memory")
def list_memories(
    startup_id: Optional[str] = None,
    memory_type: Optional[str] = None,
    include_superseded: bool = True,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(MemoryRecord).filter(
        MemoryRecord.organization_id == current_user.organization_id
    )
    if startup_id:
        startup = get_authorized_startup(startup_id, current_user, db)
        q = q.filter(MemoryRecord.startup_id == startup.id)
    if memory_type:
        q = q.filter(MemoryRecord.memory_type == memory_type.strip().lower())
    if not include_superseded:
        q = q.filter(MemoryRecord.approval_status == "approved")

    rows = q.order_by(MemoryRecord.created_at.desc()).limit(100).all()
    return [
        {
            "id": m.id,
            "startup_id": m.startup_id,
            "memory_type": m.memory_type,
            "title": m.title,
            "content": m.content,
            "source_type": m.source_type,
            "source_id": m.source_id,
            "verification_status": m.verification_status,
            "confidence": m.confidence,
            "approval_status": m.approval_status,
            "superseded_by_id": m.superseded_by_id,
            "supersedes_id": m.supersedes_id,
            "metadata_json": m.metadata_json,
            "created_at": m.created_at.isoformat(),
            "updated_at": m.updated_at.isoformat(),
        }
        for m in rows
    ]


@router.post("/memory", status_code=status.HTTP_201_CREATED)
def create_or_update_memory_endpoint(
    payload: MemoryCreateOrUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    startup = get_authorized_startup(payload.startup_id, current_user, db)
    try:
        rec = create_or_supersede_memory(
            db=db,
            organization_id=startup.organization_id,
            startup_id=startup.id,
            memory_type=payload.memory_type.strip().lower(),
            title=payload.title.strip(),
            content=payload.content.strip(),
            verification_status=payload.verification_status.strip().lower(),
            supersedes_id=payload.supersedes_id,
            user_id=current_user.id,
        )
        db.commit()
        db.refresh(rec)
        return {
            "id": rec.id,
            "startup_id": rec.startup_id,
            "memory_type": rec.memory_type,
            "title": rec.title,
            "content": rec.content,
            "source_type": rec.source_type,
            "source_id": rec.source_id,
            "verification_status": rec.verification_status,
            "approval_status": rec.approval_status,
            "supersedes_id": rec.supersedes_id,
            "created_at": rec.created_at.isoformat(),
        }
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/audit")
def list_audit_logs(
    startup_id: Optional[str] = None,
    event_type: Optional[str] = None,
    actor_type: Optional[str] = None,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog).filter(AuditLog.organization_id == current_user.organization_id)
    if startup_id:
        startup = get_authorized_startup(startup_id, current_user, db)
        q = q.filter(AuditLog.startup_id == startup.id)
    if event_type:
        q = q.filter(AuditLog.event_type.ilike(f"%{event_type.strip()}%"))
    if actor_type:
        q = q.filter(AuditLog.actor_type == actor_type.strip().lower())

    rows = q.order_by(AuditLog.created_at.desc()).limit(max(1, min(250, limit))).all()
    return [
        {
            "id": a.id,
            "startup_id": a.startup_id,
            "user_id": a.user_id,
            "trace_id": a.trace_id,
            "event_type": a.event_type,
            "entity_type": a.entity_type,
            "entity_id": a.entity_id,
            "actor_type": a.actor_type,
            "actor_role": a.actor_role,
            "summary": a.summary,
            "details": a.details,
            "model_version": a.model_version,
            "prompt_version": a.prompt_version,
            "duration_ms": a.duration_ms,
            "token_usage": a.token_usage,
            "created_at": a.created_at.isoformat(),
        }
        for a in rows
    ]


@router.post("/tools/budget", response_model=BudgetCalculationResult)
def run_budget_calculator_tool(
    payload: BudgetCalculationRequest,
    current_user: User = Depends(get_current_user),
):
    try:
        return calculate_budget(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/tools/timeline", response_model=TimelineEstimateResult)
def run_timeline_estimator_tool(
    payload: TimelineEstimateRequest,
    current_user: User = Depends(get_current_user),
):
    try:
        return estimate_timeline(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/evaluation/runs")
def list_evaluation_runs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(EvaluationRun)
        .filter(EvaluationRun.organization_id == current_user.organization_id)
        .order_by(EvaluationRun.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": r.id,
            "startup_id": r.startup_id,
            "benchmark_name": r.benchmark_name,
            "scenario_count": r.scenario_count,
            "status": r.status,
            "config_a_metrics": r.config_a_metrics,
            "config_b_metrics": r.config_b_metrics,
            "config_c_metrics": r.config_c_metrics,
            "comparative_summary": r.comparative_summary,
            "scenario_outcomes": r.scenario_outcomes,
            "methodology_notes": r.methodology_notes,
            "limitations_notes": r.limitations_notes,
            "execution_duration_ms": r.execution_duration_ms,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/evaluation/run", status_code=status.HTTP_201_CREATED)
def trigger_evaluation_run(
    payload: EvaluationTriggerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    startup_id = None
    if payload.startup_id:
        s = get_authorized_startup(payload.startup_id, current_user, db)
        startup_id = s.id

    run_rec = execute_evaluation_benchmark(
        db=db,
        organization_id=current_user.organization_id,
        startup_id=startup_id,
        user_id=current_user.id,
        scenario_limit=payload.scenario_limit,
    )
    return {
        "id": run_rec.id,
        "startup_id": run_rec.startup_id,
        "benchmark_name": run_rec.benchmark_name,
        "scenario_count": run_rec.scenario_count,
        "status": run_rec.status,
        "config_a_metrics": run_rec.config_a_metrics,
        "config_b_metrics": run_rec.config_b_metrics,
        "config_c_metrics": run_rec.config_c_metrics,
        "comparative_summary": run_rec.comparative_summary,
        "scenario_outcomes": run_rec.scenario_outcomes,
        "methodology_notes": run_rec.methodology_notes,
        "limitations_notes": run_rec.limitations_notes,
        "execution_duration_ms": run_rec.execution_duration_ms,
        "created_at": run_rec.created_at.isoformat(),
    }


@router.get("/system/config")
def get_system_configuration():
    """Return honest provider and database configuration status without exposing any API secrets."""
    return settings.get_active_provider_info()


@router.post("/system/config")
def update_system_configuration(
    payload: RuntimeConfigUpdateRequest,
    current_user: User = Depends(get_current_user),
):
    """Allow updating provider settings or meeting safeguards in-memory without exposing secrets."""
    if payload.default_llm_provider is not None:
        settings.default_llm_provider = payload.default_llm_provider.strip().lower()
    if payload.openai_api_key is not None and payload.openai_api_key.strip():
        settings.openai_api_key = payload.openai_api_key.strip()
    if payload.openai_model is not None and payload.openai_model.strip():
        settings.openai_model = payload.openai_model.strip()
    if payload.gemini_api_key is not None and payload.gemini_api_key.strip():
        settings.gemini_api_key = payload.gemini_api_key.strip()
    if payload.gemini_model is not None and payload.gemini_model.strip():
        settings.gemini_model = payload.gemini_model.strip()
    if payload.anthropic_api_key is not None and payload.anthropic_api_key.strip():
        settings.anthropic_api_key = payload.anthropic_api_key.strip()
    if payload.max_meeting_participants is not None:
        settings.max_meeting_participants = payload.max_meeting_participants
    if payload.max_meeting_rounds is not None:
        settings.max_meeting_rounds = payload.max_meeting_rounds
    return settings.get_active_provider_info()


@router.post("/demo/seed-aditya")
def seed_aditya_demo_endpoint(
    run_initial_workflow: bool = True,
    reset: bool = False,
    db: Session = Depends(get_db),
):
    """Idempotently seed or load the Aditya demo startup and return login session details."""
    return seed_aditya_demo(
        db=db,
        run_initial_workflow=run_initial_workflow,
        run_benchmark=True,
        reset=reset,
    )
