from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Header, Request, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.entities import User, Decision, Task, Startup
from app.schemas.common import DecisionActionRequest
from app.api.deps import get_current_user, get_authorized_startup
from app.services.decision_service import (
    approve_decision,
    reject_decision,
    request_decision_revision,
)
from app.services.orchestrator import execute_founder_request

router = APIRouter(prefix="/decisions", tags=["Decision Center & Approval Gates"])


def _serialize_decision(db: Session, d: Decision):
    tasks = (
        db.query(Task)
        .filter(Task.decision_id == d.id)
        .order_by(Task.due_date.asc())
        .all()
    )
    return {
        "id": d.id,
        "startup_id": d.startup_id,
        "request_id": d.request_id,
        "meeting_id": d.meeting_id,
        "title": d.title,
        "problem_statement": d.problem_statement,
        "options_considered": d.options_considered,
        "recommended_option": d.recommended_option,
        "evidence_and_sources": d.evidence_and_sources,
        "assumptions": d.assumptions,
        "risks": d.risks,
        "unresolved_objections": d.unresolved_objections,
        "relevant_agent_run_ids": d.relevant_agent_run_ids,
        "proposed_tasks_blueprint": d.proposed_tasks_blueprint,
        "estimated_budget_impact": d.estimated_budget_impact,
        "estimated_timeline_days": d.estimated_timeline_days,
        "status": d.status,
        "approval_or_rejection_reason": d.approval_or_rejection_reason,
        "decided_by_user_id": d.decided_by_user_id,
        "decided_at": d.decided_at.isoformat() if d.decided_at else None,
        "idempotency_key": d.idempotency_key,
        "resulting_task_ids": d.resulting_task_ids,
        "created_at": d.created_at.isoformat(),
        "updated_at": d.updated_at.isoformat(),
        "resulting_tasks": [
            {
                "id": t.id,
                "title": t.title,
                "description": t.description,
                "owner_role": t.owner_role,
                "due_date": t.due_date,
                "estimated_days": t.estimated_days,
                "priority": t.priority,
                "status": t.status,
                "dependencies": t.dependencies,
            }
            for t in tasks
        ],
    }


@router.get("")
def list_decisions(
    startup_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Decision).filter(Decision.organization_id == current_user.organization_id)
    if startup_id:
        startup = get_authorized_startup(startup_id, current_user, db)
        q = q.filter(Decision.startup_id == startup.id)
    if status_filter:
        q = q.filter(Decision.status == status_filter.strip().lower())

    rows = q.order_by(Decision.created_at.desc()).limit(50).all()
    return [_serialize_decision(db, d) for d in rows]


@router.get("/{decision_id}")
def get_decision_detail(
    decision_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    d = db.query(Decision).filter(Decision.id == decision_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Decision not found.")
    if d.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=403,
            detail="Access denied: Cross-tenant decision access is prohibited.",
        )
    return _serialize_decision(db, d)


@router.post("/{decision_id}/approve")
def approve_decision_endpoint(
    decision_id: str,
    payload: DecisionActionRequest,
    request: Request,
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    d = db.query(Decision).filter(Decision.id == decision_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Decision not found.")
    if d.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    idem = idempotency_key or payload.idempotency_key
    trace_id = getattr(request.state, "request_id", "decision-approve")
    updated_decision, tasks, was_already_approved = approve_decision(
        db=db,
        decision=d,
        user_id=current_user.id,
        reason=payload.reason,
        idempotency_key=idem,
        trace_id=trace_id,
    )
    db.commit()
    db.refresh(updated_decision)
    out = _serialize_decision(db, updated_decision)
    out["idempotent_replay"] = was_already_approved
    return out


@router.post("/{decision_id}/reject")
def reject_decision_endpoint(
    decision_id: str,
    payload: DecisionActionRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    d = db.query(Decision).filter(Decision.id == decision_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Decision not found.")
    if d.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    trace_id = getattr(request.state, "request_id", "decision-reject")
    try:
        updated_decision = reject_decision(
            db=db,
            decision=d,
            user_id=current_user.id,
            reason=payload.reason,
            trace_id=trace_id,
        )
        db.commit()
        db.refresh(updated_decision)
        return _serialize_decision(db, updated_decision)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/{decision_id}/request-revision")
def request_revision_endpoint(
    decision_id: str,
    payload: DecisionActionRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    d = db.query(Decision).filter(Decision.id == decision_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Decision not found.")
    if d.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    trace_id = getattr(request.state, "request_id", "decision-revision")
    try:
        updated_decision = request_decision_revision(
            db=db,
            decision=d,
            user_id=current_user.id,
            reason=payload.reason,
            trace_id=trace_id,
        )
        db.commit()
        db.refresh(updated_decision)
        return _serialize_decision(db, updated_decision)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/{decision_id}/revise-and-rerun")
def revise_and_rerun_decision(
    decision_id: str,
    payload: DecisionActionRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Record founder revision feedback and re-run the orchestrator/executive meeting to produce a revised decision."""
    d = db.query(Decision).filter(Decision.id == decision_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Decision not found.")
    if d.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    startup = db.query(Startup).filter(Startup.id == d.startup_id).first()
    if not startup:
        raise HTTPException(status_code=404, detail="Startup not found.")

    trace_id = getattr(request.state, "request_id", "decision-revise-rerun")
    try:
        request_decision_revision(
            db=db,
            decision=d,
            user_id=current_user.id,
            reason=payload.reason,
            trace_id=trace_id,
        )
        db.commit()
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    revised_prompt = (
        f"{d.problem_statement} (Founder Revision Feedback: {payload.reason})"
    )
    workflow = execute_founder_request(
        db=db,
        startup=startup,
        prompt=revised_prompt,
        user_id=current_user.id,
        force_meeting=True,
        trace_id=trace_id,
    )
    return workflow
