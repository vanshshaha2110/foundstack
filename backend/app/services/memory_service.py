from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.entities import MemoryRecord, Startup, Decision, Meeting
from app.services.audit_service import record_audit_event

VALID_MEMORY_TYPES = {
    "startup_fact",
    "approved_decision",
    "agent_summary",
    "founder_preference",
    "meeting_outcome",
}


def seed_startup_profile_memories(
    db: Session, startup: Startup, user_id: Optional[str] = None
) -> List[MemoryRecord]:
    """Create or supersede startup_fact memories when a startup profile is created or updated."""
    facts = [
        (
            "Startup Mission & Problem Statement",
            f"{startup.name} solves '{startup.problem_statement}' for {startup.target_users} in {startup.target_market}.",
        ),
        (
            "Capital & Launch Deadline Constraints",
            f"Budget: {startup.currency} {startup.budget:,.0f} | Launch Deadline: {startup.launch_deadline_days} days | Team Capacity: {startup.team_size} developer(s).",
        ),
        (
            "Target MVP Scope & Known Risks",
            f"MVP Scope: {', '.join(startup.mvp_scope or ['Core MVP'])}. Constraints/Risks: {', '.join(startup.constraints_and_risks or ['Strict deadline & budget'])}.",
        ),
    ]
    created_records: List[MemoryRecord] = []

    for title, content in facts:
        existing = (
            db.query(MemoryRecord)
            .filter(
                MemoryRecord.organization_id == startup.organization_id,
                MemoryRecord.startup_id == startup.id,
                MemoryRecord.memory_type == "startup_fact",
                MemoryRecord.title == title,
                MemoryRecord.approval_status == "approved",
            )
            .first()
        )
        if existing and existing.content == content:
            created_records.append(existing)
            continue

        new_rec = MemoryRecord(
            organization_id=startup.organization_id,
            startup_id=startup.id,
            memory_type="startup_fact",
            title=title,
            content=content,
            source_type="onboarding",
            source_id=startup.id,
            verification_status="founder_provided",
            confidence=1.0,
            approval_status="approved",
            supersedes_id=existing.id if existing else None,
            metadata_json={"stage": startup.current_stage, "team_size": startup.team_size},
        )
        db.add(new_rec)
        db.flush()

        if existing:
            existing.approval_status = "superseded"
            existing.superseded_by_id = new_rec.id
            db.flush()

        created_records.append(new_rec)

    return created_records


def record_approved_decision_memory(
    db: Session,
    decision: Decision,
    user_id: Optional[str] = None,
    trace_id: str = "decision-approval",
) -> MemoryRecord:
    """
    Persist an authoritative approved_decision memory record.
    Enforces the rule: ONLY founder-approved decisions may become authoritative decision memory.
    """
    if decision.status not in ("approved", "executed"):
        raise ValueError(
            "Cannot create authoritative decision memory for a decision that has not been approved by the founder."
        )

    mem = MemoryRecord(
        organization_id=decision.organization_id,
        startup_id=decision.startup_id,
        memory_type="approved_decision",
        title=f"Approved Decision: {decision.title}",
        content=(
            f"Recommended & Approved Option: {decision.recommended_option}\n"
            f"Approval Rationale: {decision.approval_or_rejection_reason or 'Approved by founder.'}\n"
            f"Resulting Tasks Created: {len(decision.resulting_task_ids or [])}"
        ),
        source_type="decision",
        source_id=decision.id,
        verification_status="approved_authority",
        confidence=1.0,
        approval_status="approved",
        metadata_json={
            "decision_id": decision.id,
            "meeting_id": decision.meeting_id,
            "estimated_budget_impact": decision.estimated_budget_impact,
            "estimated_timeline_days": decision.estimated_timeline_days,
            "resulting_task_ids": decision.resulting_task_ids or [],
        },
    )
    db.add(mem)
    db.flush()

    record_audit_event(
        db=db,
        organization_id=decision.organization_id,
        startup_id=decision.startup_id,
        user_id=user_id,
        trace_id=trace_id,
        event_type="memory.decision_recorded",
        entity_type="memory",
        entity_id=mem.id,
        actor_type="system",
        summary=f"Recorded approved decision '{decision.title}' into Organizational Memory.",
        details={"decision_id": decision.id, "memory_id": mem.id},
    )
    return mem


def record_meeting_outcome_memory(
    db: Session, meeting: Meeting, trace_id: str = "meeting-outcome"
) -> MemoryRecord:
    """Record a meeting_outcome memory entry linking back to the executive meeting."""
    mem = MemoryRecord(
        organization_id=meeting.organization_id,
        startup_id=meeting.startup_id,
        memory_type="meeting_outcome",
        title=f"Executive Meeting Outcome: {meeting.title}",
        content=(
            f"Objective: {meeting.objective}\n"
            f"Final Recommendation: {meeting.final_recommendation or 'Pending'}\n"
            f"Unresolved Dissent Count: {len(meeting.unresolved_dissent or [])}"
        ),
        source_type="meeting",
        source_id=meeting.id,
        verification_status="verified_fact",
        confidence=meeting.confidence_score,
        approval_status="approved",
        metadata_json={
            "meeting_id": meeting.id,
            "decision_id": meeting.decision_id,
            "rounds_completed": meeting.rounds_completed,
        },
    )
    db.add(mem)
    db.flush()
    return mem


def create_or_supersede_memory(
    db: Session,
    organization_id: str,
    startup_id: str,
    memory_type: str,
    title: str,
    content: str,
    verification_status: str = "founder_provided",
    supersedes_id: Optional[str] = None,
    user_id: Optional[str] = None,
) -> MemoryRecord:
    """Allow founders to inspect, correct, and supersede outdated facts."""
    if memory_type not in VALID_MEMORY_TYPES:
        raise ValueError(f"Invalid memory_type '{memory_type}'. Must be one of {VALID_MEMORY_TYPES}.")
    if memory_type == "approved_decision":
        raise ValueError(
            "Authoritative approved_decision memory can only be created through the Decision Approval Gate."
        )

    old_rec: Optional[MemoryRecord] = None
    if supersedes_id:
        old_rec = (
            db.query(MemoryRecord)
            .filter(
                MemoryRecord.id == supersedes_id,
                MemoryRecord.organization_id == organization_id,
                MemoryRecord.startup_id == startup_id,
            )
            .first()
        )
        if not old_rec:
            raise ValueError("Memory record to supersede was not found in this startup.")

    new_rec = MemoryRecord(
        organization_id=organization_id,
        startup_id=startup_id,
        memory_type=memory_type,
        title=title,
        content=content,
        source_type="founder_input",
        source_id=old_rec.id if old_rec else None,
        verification_status=verification_status,
        confidence=1.0,
        approval_status="approved",
        supersedes_id=old_rec.id if old_rec else None,
        metadata_json={"updated_by_user_id": user_id},
    )
    db.add(new_rec)
    db.flush()

    if old_rec:
        old_rec.approval_status = "superseded"
        old_rec.superseded_by_id = new_rec.id
        db.flush()

    record_audit_event(
        db=db,
        organization_id=organization_id,
        startup_id=startup_id,
        user_id=user_id,
        event_type="memory.fact.updated" if old_rec else "memory.fact.created",
        entity_type="memory",
        entity_id=new_rec.id,
        actor_type="user",
        summary=f"Founder {'superseded' if old_rec else 'added'} memory record '{title}'.",
        details={"memory_type": memory_type, "supersedes_id": supersedes_id},
    )
    return new_rec
