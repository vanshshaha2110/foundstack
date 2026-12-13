from datetime import date, timedelta
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.entities import (
    User,
    Startup,
    StartupMember,
    AgentConfig,
    AgentRun,
    Decision,
    Meeting,
    Task,
    AuditLog,
    ConflictRecord,
    Document,
    MemoryRecord,
)
from app.schemas.common import (
    StartupCreateRequest,
    StartupUpdateRequest,
    StartupResponse,
    AgentConfigUpdateRequest,
)
from app.api.deps import get_current_user, get_authorized_startup
from app.agents.executive_agents import ensure_startup_agent_configs
from app.services.memory_service import seed_startup_profile_memories
from app.services.proactive_monitor import evaluate_proactive_risks
from app.services.audit_service import record_audit_event
from app.tools.budget_calculator import format_currency

router = APIRouter(prefix="/startups", tags=["Startups & Onboarding"])


@router.post("", response_model=StartupResponse, status_code=status.HTTP_201_CREATED)
def create_startup(
    payload: StartupCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    deadline_date = payload.launch_deadline_date or (
        date.today() + timedelta(days=payload.launch_deadline_days)
    ).isoformat()

    startup = Startup(
        organization_id=current_user.organization_id,
        created_by_user_id=current_user.id,
        name=payload.name.strip(),
        tagline=payload.tagline,
        problem_statement=payload.problem_statement.strip(),
        business_idea=payload.business_idea.strip(),
        target_users=payload.target_users.strip(),
        target_market=payload.target_market.strip(),
        current_stage=payload.current_stage.strip(),
        budget=payload.budget,
        remaining_budget=payload.budget,
        currency=payload.currency.upper().strip(),
        launch_deadline_days=payload.launch_deadline_days,
        launch_deadline_date=deadline_date,
        team_size=payload.team_size,
        available_skills=payload.available_skills,
        business_goals=payload.business_goals,
        mvp_scope=payload.mvp_scope,
        constraints_and_risks=payload.constraints_and_risks,
        is_demo=payload.is_demo,
    )
    db.add(startup)
    db.flush()

    membership = StartupMember(
        organization_id=current_user.organization_id,
        startup_id=startup.id,
        user_id=current_user.id,
        member_role="owner",
    )
    db.add(membership)
    db.flush()

    ensure_startup_agent_configs(db, startup)
    seed_startup_profile_memories(db, startup, user_id=current_user.id)

    record_audit_event(
        db=db,
        organization_id=current_user.organization_id,
        startup_id=startup.id,
        user_id=current_user.id,
        event_type="startup.created",
        entity_type="startup",
        entity_id=startup.id,
        actor_type="user",
        actor_role="founder",
        summary=f"Created startup '{startup.name}' (Budget: {format_currency(startup.budget, startup.currency)}, Deadline: {startup.launch_deadline_days} days, Team: {startup.team_size}).",
        details={
            "budget": startup.budget,
            "currency": startup.currency,
            "launch_deadline_days": startup.launch_deadline_days,
            "team_size": startup.team_size,
        },
    )
    db.commit()
    db.refresh(startup)
    return StartupResponse.model_validate(startup)


@router.get("", response_model=List[StartupResponse])
def list_startups(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Startup)
        .filter(Startup.organization_id == current_user.organization_id)
        .order_by(Startup.created_at.desc())
        .all()
    )
    return [StartupResponse.model_validate(r) for r in rows]


@router.get("/{startup_id}", response_model=StartupResponse)
def get_startup(
    startup_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    startup = get_authorized_startup(startup_id, current_user, db)
    return StartupResponse.model_validate(startup)


@router.patch("/{startup_id}", response_model=StartupResponse)
def update_startup(
    startup_id: str,
    payload: StartupUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    startup = get_authorized_startup(startup_id, current_user, db)
    update_data = payload.model_dump(exclude_unset=True)
    for field_name, val in update_data.items():
        setattr(startup, field_name, val)

    if "launch_deadline_days" in update_data and "launch_deadline_date" not in update_data:
        startup.launch_deadline_date = (
            date.today() + timedelta(days=startup.launch_deadline_days)
        ).isoformat()

    db.flush()
    # Update agent prompts and supersede startup profile memories so future runs use updated facts
    for cfg in db.query(AgentConfig).filter(AgentConfig.startup_id == startup.id).all():
        from app.agents.executive_agents import AGENT_REGISTRY

        if cfg.role_slug in AGENT_REGISTRY:
            cfg.system_prompt = AGENT_REGISTRY[cfg.role_slug].get_system_prompt(startup)

    seed_startup_profile_memories(db, startup, user_id=current_user.id)

    record_audit_event(
        db=db,
        organization_id=current_user.organization_id,
        startup_id=startup.id,
        user_id=current_user.id,
        event_type="startup.updated",
        entity_type="startup",
        entity_id=startup.id,
        actor_type="user",
        actor_role="founder",
        summary=f"Updated startup profile for '{startup.name}'.",
        details={"updated_fields": list(update_data.keys())},
    )
    db.commit()
    db.refresh(startup)
    return StartupResponse.model_validate(startup)


@router.get("/{startup_id}/dashboard")
def get_startup_dashboard(
    startup_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return derived, persisted dashboard metrics for the Founder Dashboard screen."""
    startup = get_authorized_startup(startup_id, current_user, db)
    ensure_startup_agent_configs(db, startup)

    decisions = (
        db.query(Decision)
        .filter(Decision.startup_id == startup.id)
        .order_by(Decision.created_at.desc())
        .all()
    )
    pending_decisions = [d for d in decisions if d.status == "awaiting_approval"]
    approved_decisions = [d for d in decisions if d.status in ("approved", "executed")]

    meetings = (
        db.query(Meeting)
        .filter(Meeting.startup_id == startup.id)
        .order_by(Meeting.created_at.desc())
        .all()
    )
    active_meetings = [m for m in meetings if m.status in ("in_progress", "awaiting_approval")]

    tasks = (
        db.query(Task)
        .filter(Task.startup_id == startup.id)
        .order_by(Task.due_date.asc())
        .all()
    )
    open_tasks = [t for t in tasks if t.status != "completed"]
    completed_tasks = [t for t in tasks if t.status == "completed"]
    today_iso = date.today().isoformat()
    overdue_tasks = [t for t in open_tasks if t.due_date < today_iso]

    conflicts = (
        db.query(ConflictRecord)
        .filter(ConflictRecord.startup_id == startup.id)
        .order_by(ConflictRecord.created_at.desc())
        .limit(10)
        .all()
    )

    recent_audit = (
        db.query(AuditLog)
        .filter(AuditLog.startup_id == startup.id)
        .order_by(AuditLog.created_at.desc())
        .limit(12)
        .all()
    )

    agent_configs = (
        db.query(AgentConfig)
        .filter(AgentConfig.startup_id == startup.id)
        .order_by(AgentConfig.is_mvp_core.desc(), AgentConfig.role_slug.asc())
        .all()
    )
    agent_runs = (
        db.query(AgentRun)
        .filter(AgentRun.startup_id == startup.id)
        .order_by(AgentRun.created_at.desc())
        .limit(30)
        .all()
    )
    doc_count = db.query(Document).filter(Document.startup_id == startup.id).count()
    mem_count = (
        db.query(MemoryRecord)
        .filter(MemoryRecord.startup_id == startup.id, MemoryRecord.approval_status == "approved")
        .count()
    )

    latest_run_by_role = {}
    for r in agent_runs:
        if r.agent_role not in latest_run_by_role:
            latest_run_by_role[r.agent_role] = r

    return {
        "startup": StartupResponse.model_validate(startup).model_dump(),
        "formatted_budget": format_currency(startup.budget, startup.currency),
        "formatted_remaining_budget": format_currency(startup.remaining_budget, startup.currency),
        "counts": {
            "pending_decisions": len(pending_decisions),
            "approved_decisions": len(approved_decisions),
            "active_meetings": len(active_meetings),
            "total_meetings": len(meetings),
            "open_tasks": len(open_tasks),
            "completed_tasks": len(completed_tasks),
            "overdue_tasks": len(overdue_tasks),
            "documents_indexed": doc_count,
            "active_memories": mem_count,
        },
        "pending_decisions": [
            {
                "id": d.id,
                "title": d.title,
                "recommended_option": d.recommended_option,
                "estimated_budget_impact": d.estimated_budget_impact,
                "estimated_timeline_days": d.estimated_timeline_days,
                "status": d.status,
                "meeting_id": d.meeting_id,
                "created_at": d.created_at.isoformat(),
            }
            for d in pending_decisions[:5]
        ],
        "active_meetings": [
            {
                "id": m.id,
                "title": m.title,
                "trigger_type": m.trigger_type,
                "status": m.status,
                "rounds_completed": m.rounds_completed,
                "decision_id": m.decision_id,
                "created_at": m.created_at.isoformat(),
            }
            for m in active_meetings[:5]
        ],
        "upcoming_tasks": [
            {
                "id": t.id,
                "title": t.title,
                "owner_role": t.owner_role,
                "due_date": t.due_date,
                "priority": t.priority,
                "status": t.status,
                "is_overdue": t.due_date < today_iso and t.status != "completed",
            }
            for t in open_tasks[:8]
        ],
        "important_risks": (startup.constraints_and_risks or [])
        + [c.explanation for c in conflicts[:3]],
        "ai_team_status": [
            {
                "role_slug": cfg.role_slug,
                "display_name": cfg.display_name,
                "department": cfg.department,
                "is_mvp_core": cfg.is_mvp_core,
                "is_enabled": cfg.is_enabled,
                "allowed_tools": cfg.allowed_tools,
                "last_run_status": (
                    latest_run_by_role[cfg.role_slug].status
                    if cfg.role_slug in latest_run_by_role
                    else "idle"
                ),
                "last_run_at": (
                    latest_run_by_role[cfg.role_slug].created_at.isoformat()
                    if cfg.role_slug in latest_run_by_role
                    else None
                ),
            }
            for cfg in agent_configs
        ],
        "recent_activity": [
            {
                "id": a.id,
                "event_type": a.event_type,
                "actor_type": a.actor_type,
                "actor_role": a.actor_role,
                "summary": a.summary,
                "created_at": a.created_at.isoformat(),
            }
            for a in recent_audit
        ],
    }


@router.get("/{startup_id}/agents")
def list_startup_agents(
    startup_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    startup = get_authorized_startup(startup_id, current_user, db)
    configs = ensure_startup_agent_configs(db, startup)
    db.commit()

    runs = (
        db.query(AgentRun)
        .filter(AgentRun.startup_id == startup.id)
        .order_by(AgentRun.created_at.desc())
        .limit(50)
        .all()
    )

    result = []
    for cfg in configs:
        role_runs = [r for r in runs if r.agent_role == cfg.role_slug][:5]
        result.append(
            {
                "id": cfg.id,
                "role_slug": cfg.role_slug,
                "display_name": cfg.display_name,
                "department": cfg.department,
                "is_mvp_core": cfg.is_mvp_core,
                "is_enabled": cfg.is_enabled,
                "system_prompt": cfg.system_prompt,
                "prompt_version": cfg.prompt_version,
                "model_provider": cfg.model_provider,
                "model_name": cfg.model_name,
                "temperature": cfg.temperature,
                "allowed_tools": cfg.allowed_tools,
                "retrieval_scopes": cfg.retrieval_scopes,
                "responsibilities": cfg.responsibilities,
                "recent_runs": [
                    {
                        "id": r.id,
                        "status": r.status,
                        "subtask_prompt": r.subtask_prompt,
                        "latency_ms": r.latency_ms,
                        "model_version": r.model_version,
                        "structured_output": r.structured_output,
                        "normalized_output": r.normalized_output,
                        "created_at": r.created_at.isoformat(),
                    }
                    for r in role_runs
                ],
            }
        )
    return result


@router.patch("/{startup_id}/agents/{role_slug}")
def update_startup_agent_config(
    startup_id: str,
    role_slug: str,
    payload: AgentConfigUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    startup = get_authorized_startup(startup_id, current_user, db)
    ensure_startup_agent_configs(db, startup)
    cfg = (
        db.query(AgentConfig)
        .filter(
            AgentConfig.startup_id == startup.id,
            AgentConfig.role_slug == role_slug.lower().strip(),
        )
        .first()
    )
    if not cfg:
        raise HTTPException(status_code=404, detail=f"Agent role '{role_slug}' not found.")

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(cfg, k, v)
    db.flush()

    record_audit_event(
        db=db,
        organization_id=startup.organization_id,
        startup_id=startup.id,
        user_id=current_user.id,
        event_type="agent.config.updated",
        entity_type="agent_config",
        entity_id=cfg.id,
        actor_type="user",
        actor_role="founder",
        summary=f"Updated configuration for {cfg.display_name}.",
        details={"role_slug": cfg.role_slug, "updated_fields": list(updates.keys())},
    )
    db.commit()
    db.refresh(cfg)
    return {
        "id": cfg.id,
        "role_slug": cfg.role_slug,
        "display_name": cfg.display_name,
        "is_enabled": cfg.is_enabled,
        "system_prompt": cfg.system_prompt,
        "temperature": cfg.temperature,
        "allowed_tools": cfg.allowed_tools,
        "retrieval_scopes": cfg.retrieval_scopes,
    }


@router.get("/{startup_id}/proactive-alerts")
def get_proactive_alerts(
    startup_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Evaluate proactive startup risk conditions and return justified executive alerts."""
    startup = get_authorized_startup(startup_id, current_user, db)
    return evaluate_proactive_risks(db=db, startup=startup, user_id=current_user.id, record_audit=False)


@router.post("/{startup_id}/proactive-check")
def run_proactive_check(
    startup_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Explicitly run proactive risk monitoring and record an auditable system event."""
    startup = get_authorized_startup(startup_id, current_user, db)
    return evaluate_proactive_risks(db=db, startup=startup, user_id=current_user.id, record_audit=True)
