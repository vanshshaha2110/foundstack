from datetime import datetime, timezone, date, timedelta
from typing import Optional, Tuple, List
from sqlalchemy.orm import Session
from app.models.entities import Decision, Task, Meeting, MeetingEvent, Startup
from app.services.memory_service import record_approved_decision_memory
from app.services.audit_service import record_audit_event


def approve_decision(
    db: Session,
    decision: Decision,
    user_id: str,
    reason: str,
    idempotency_key: Optional[str] = None,
    trace_id: str = "decision-approve",
) -> Tuple[Decision, List[Task], bool]:
    """
    Server-side approval gate with idempotency protection.
    Returns (decision, tasks, was_already_approved).
    """
    # Idempotency check: if already approved/executed, return existing tasks without duplicating
    if decision.status in ("approved", "executed"):
        existing_tasks = (
            db.query(Task)
            .filter(
                Task.decision_id == decision.id,
                Task.organization_id == decision.organization_id,
                Task.startup_id == decision.startup_id,
            )
            .all()
        )
        return decision, existing_tasks, True

    if idempotency_key and decision.idempotency_key == idempotency_key and decision.resulting_task_ids:
        existing_tasks = (
            db.query(Task)
            .filter(Task.decision_id == decision.id)
            .all()
        )
        return decision, existing_tasks, True

    decision.status = "approved"
    decision.approval_or_rejection_reason = reason
    decision.decided_by_user_id = user_id
    decision.decided_at = datetime.now(timezone.utc)
    if idempotency_key:
        decision.idempotency_key = idempotency_key

    blueprint = decision.proposed_tasks_blueprint or []
    if not blueprint:
        today = date.today()
        blueprint = [
            {
                "title": f"Execute Approved Decision: {decision.title[:120]}",
                "description": decision.recommended_option,
                "owner_role": "cto",
                "due_date": (today + timedelta(days=14)).isoformat(),
                "estimated_days": 10,
                "priority": "high",
                "dependencies": [],
            }
        ]

    created_tasks: List[Task] = []
    for item in blueprint:
        task_row = Task(
            organization_id=decision.organization_id,
            startup_id=decision.startup_id,
            decision_id=decision.id,
            title=item.get("title", "Execution Task"),
            description=item.get("description", decision.recommended_option),
            owner_role=item.get("owner_role", "cto"),
            due_date=item.get("due_date", (date.today() + timedelta(days=14)).isoformat()),
            estimated_days=int(item.get("estimated_days", 5)),
            priority=item.get("priority", "high"),
            status="todo",
            dependencies=item.get("dependencies", []),
        )
        db.add(task_row)
        db.flush()
        created_tasks.append(task_row)

    decision.resulting_task_ids = [t.id for t in created_tasks]
    db.flush()

    # Update startup remaining budget if applicable
    startup = db.query(Startup).filter(Startup.id == decision.startup_id).first()
    if startup and decision.estimated_budget_impact > 0:
        startup.remaining_budget = round(
            max(0.0, startup.budget - decision.estimated_budget_impact), 2
        )
        db.flush()

    # Update linked meeting if present
    if decision.meeting_id:
        meeting = db.query(Meeting).filter(Meeting.id == decision.meeting_id).first()
        if meeting:
            meeting.status = "completed"
            max_seq = (
                db.query(MeetingEvent)
                .filter(MeetingEvent.meeting_id == meeting.id)
                .count()
            )
            db.add(
                MeetingEvent(
                    organization_id=decision.organization_id,
                    startup_id=decision.startup_id,
                    meeting_id=meeting.id,
                    sequence_number=max_seq + 1,
                    round_number=meeting.rounds_completed,
                    event_type="founder_decision",
                    speaker_role="founder",
                    summary=f"[Founder Approved Decision] {reason} ({len(created_tasks)} execution tasks created).",
                    structured_payload={
                        "decision_id": decision.id,
                        "status": "approved",
                        "reason": reason,
                        "tasks_created": len(created_tasks),
                    },
                )
            )
            db.flush()

    # Record authoritative decision memory
    record_approved_decision_memory(
        db=db, decision=decision, user_id=user_id, trace_id=trace_id
    )

    record_audit_event(
        db=db,
        organization_id=decision.organization_id,
        startup_id=decision.startup_id,
        user_id=user_id,
        trace_id=trace_id,
        event_type="decision.approved",
        entity_type="decision",
        entity_id=decision.id,
        actor_type="user",
        actor_role="founder",
        summary=f"Founder approved decision '{decision.title}' and generated {len(created_tasks)} persisted execution task(s).",
        details={
            "decision_id": decision.id,
            "reason": reason,
            "resulting_task_ids": decision.resulting_task_ids,
        },
    )

    return decision, created_tasks, False


def reject_decision(
    db: Session,
    decision: Decision,
    user_id: str,
    reason: str,
    trace_id: str = "decision-reject",
) -> Decision:
    """Reject a decision with a mandatory reason. Never creates tasks or authoritative decision memory."""
    if decision.status in ("approved", "executed"):
        raise ValueError("Cannot reject a decision that has already been approved and converted into tasks.")

    decision.status = "rejected"
    decision.approval_or_rejection_reason = reason
    decision.decided_by_user_id = user_id
    decision.decided_at = datetime.now(timezone.utc)
    db.flush()

    if decision.meeting_id:
        meeting = db.query(Meeting).filter(Meeting.id == decision.meeting_id).first()
        if meeting:
            meeting.status = "completed"
            max_seq = (
                db.query(MeetingEvent)
                .filter(MeetingEvent.meeting_id == meeting.id)
                .count()
            )
            db.add(
                MeetingEvent(
                    organization_id=decision.organization_id,
                    startup_id=decision.startup_id,
                    meeting_id=meeting.id,
                    sequence_number=max_seq + 1,
                    round_number=meeting.rounds_completed,
                    event_type="founder_decision",
                    speaker_role="founder",
                    summary=f"[Founder Rejected Decision] Reason: {reason}",
                    structured_payload={
                        "decision_id": decision.id,
                        "status": "rejected",
                        "reason": reason,
                    },
                )
            )
            db.flush()

    record_audit_event(
        db=db,
        organization_id=decision.organization_id,
        startup_id=decision.startup_id,
        user_id=user_id,
        trace_id=trace_id,
        event_type="decision.rejected",
        entity_type="decision",
        entity_id=decision.id,
        actor_type="user",
        actor_role="founder",
        summary=f"Founder rejected decision '{decision.title}'. Reason: {reason}",
        details={"decision_id": decision.id, "reason": reason},
    )
    return decision


def request_decision_revision(
    db: Session,
    decision: Decision,
    user_id: str,
    reason: str,
    trace_id: str = "decision-revision",
) -> Decision:
    """Mark a decision as revision_requested with founder feedback."""
    if decision.status in ("approved", "executed"):
        raise ValueError("Cannot request revision on an already approved decision.")

    decision.status = "revision_requested"
    decision.approval_or_rejection_reason = reason
    decision.decided_by_user_id = user_id
    decision.decided_at = datetime.now(timezone.utc)
    db.flush()

    record_audit_event(
        db=db,
        organization_id=decision.organization_id,
        startup_id=decision.startup_id,
        user_id=user_id,
        trace_id=trace_id,
        event_type="decision.revision_requested",
        entity_type="decision",
        entity_id=decision.id,
        actor_type="user",
        actor_role="founder",
        summary=f"Founder requested revisions on decision '{decision.title}': {reason}",
        details={"decision_id": decision.id, "revision_feedback": reason},
    )
    return decision
