from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.entities import User, AgentRun, FounderRequest, ConflictRecord
from app.schemas.common import FounderRequestCreate
from app.api.deps import get_current_user, get_authorized_startup
from app.services.orchestrator import execute_founder_request
from app.services.audit_service import record_audit_event

router = APIRouter(tags=["Founder Requests & Agent Runs"])


@router.post("/startups/{startup_id}/requests", status_code=status.HTTP_201_CREATED)
def submit_founder_request(
    startup_id: str,
    payload: FounderRequestCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    startup = get_authorized_startup(startup_id, current_user, db)
    trace_id = getattr(request.state, "request_id", None)
    result = execute_founder_request(
        db=db,
        startup=startup,
        prompt=payload.prompt,
        user_id=current_user.id,
        force_meeting=payload.force_meeting,
        requested_agents=payload.requested_agents,
        trace_id=trace_id,
    )
    return result


@router.get("/startups/{startup_id}/requests")
def list_founder_requests(
    startup_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    startup = get_authorized_startup(startup_id, current_user, db)
    rows = (
        db.query(FounderRequest)
        .filter(FounderRequest.startup_id == startup.id)
        .order_by(FounderRequest.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": r.id,
            "trace_id": r.trace_id,
            "prompt": r.prompt,
            "intent_category": r.intent_category,
            "complexity": r.complexity,
            "selected_agents": r.selected_agents,
            "subtasks": r.subtasks,
            "workflow_state": r.workflow_state,
            "meeting_required": r.meeting_required,
            "meeting_id": r.meeting_id,
            "decision_id": r.decision_id,
            "synthesized_summary": r.synthesized_summary,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/startups/{startup_id}/conflicts")
def list_startup_conflicts(
    startup_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    startup = get_authorized_startup(startup_id, current_user, db)
    rows = (
        db.query(ConflictRecord)
        .filter(ConflictRecord.startup_id == startup.id)
        .order_by(ConflictRecord.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": c.id,
            "request_id": c.request_id,
            "meeting_id": c.meeting_id,
            "conflict_type": c.conflict_type,
            "related_agents": c.related_agents,
            "conflicting_claims": c.conflicting_claims,
            "relevant_constraints": c.relevant_constraints,
            "severity": c.severity,
            "verification_category": c.verification_category,
            "supporting_evidence": c.supporting_evidence,
            "explanation": c.explanation,
            "proposed_resolution": c.proposed_resolution,
            "resolution_status": c.resolution_status,
            "created_at": c.created_at.isoformat(),
        }
        for c in rows
    ]


@router.get("/agent-runs/{run_id}")
def get_agent_run(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    run_row = db.query(AgentRun).filter(AgentRun.id == run_id).first()
    if not run_row:
        raise HTTPException(status_code=404, detail="Agent run not found.")
    if run_row.organization_id != current_user.organization_id:
        raise HTTPException(
            status_code=403,
            detail="Access denied: You do not have permission to view this agent run.",
        )
    return {
        "id": run_row.id,
        "startup_id": run_row.startup_id,
        "request_id": run_row.request_id,
        "trace_id": run_row.trace_id,
        "agent_role": run_row.agent_role,
        "subtask_prompt": run_row.subtask_prompt,
        "status": run_row.status,
        "structured_output": run_row.structured_output,
        "normalized_output": run_row.normalized_output,
        "citations": run_row.citations,
        "tool_executions": run_row.tool_Executions,
        "assumptions": run_row.assumptions,
        "risks": run_row.risks,
        "model_provider": run_row.model_provider,
        "model_version": run_row.model_version,
        "prompt_version": run_row.prompt_version,
        "token_usage": run_row.token_usage,
        "latency_ms": run_row.latency_ms,
        "retry_count": run_row.retry_count,
        "error_message": run_row.error_message,
        "created_at": run_row.created_at.isoformat(),
    }


@router.post("/agent-runs/{run_id}/cancel")
def cancel_agent_run(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    run_row = db.query(AgentRun).filter(AgentRun.id == run_id).first()
    if not run_row:
        raise HTTPException(status_code=404, detail="Agent run not found.")
    if run_row.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    run_row.status = "cancelled"
    record_audit_event(
        db=db,
        organization_id=current_user.organization_id,
        startup_id=run_row.startup_id,
        user_id=current_user.id,
        trace_id=run_row.trace_id,
        event_type="agent.run.cancelled",
        entity_type="agent_run",
        entity_id=run_row.id,
        actor_type="user",
        summary=f"Founder cancelled agent run {run_row.id} ({run_row.agent_role}).",
    )
    db.commit()
    return {"id": run_row.id, "status": run_row.status}
