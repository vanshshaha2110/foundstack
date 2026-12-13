import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.entities import (
    User,
    Meeting,
    MeetingParticipant,
    MeetingEvent,
    ConflictRecord,
)
from app.schemas.common import ManualMeetingCreate
from app.api.deps import get_current_user, get_authorized_startup
from app.services.meeting_engine import run_executive_meeting
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/meetings", tags=["Executive Meetings"])


def _serialize_meeting(db: Session, m: Meeting):
    participants = (
        db.query(MeetingParticipant)
        .filter(MeetingParticipant.meeting_id == m.id)
        .order_by(MeetingParticipant.created_at.asc())
        .all()
    )
    events = (
        db.query(MeetingEvent)
        .filter(MeetingEvent.meeting_id == m.id)
        .order_by(MeetingEvent.sequence_number.asc())
        .all()
    )
    conflicts = (
        db.query(ConflictRecord)
        .filter(ConflictRecord.meeting_id == m.id)
        .all()
    )
    return {
        "id": m.id,
        "startup_id": m.startup_id,
        "request_id": m.request_id,
        "trace_id": m.trace_id,
        "title": m.title,
        "objective": m.objective,
        "trigger_type": m.trigger_type,
        "trigger_explanation": m.trigger_explanation,
        "decision_to_make": m.decision_to_make,
        "agenda": m.agenda,
        "status": m.status,
        "max_rounds": m.max_rounds,
        "rounds_completed": m.rounds_completed,
        "consensus_summary": m.consensus_summary,
        "unresolved_dissent": m.unresolved_dissent,
        "final_recommendation": m.final_recommendation,
        "options_considered": m.options_considered,
        "risks": m.risks,
        "assumptions": m.assumptions,
        "confidence_score": m.confidence_score,
        "decision_id": m.decision_id,
        "model_version": m.model_version,
        "prompt_version": m.prompt_version,
        "created_at": m.created_at.isoformat(),
        "participants": [
            {
                "id": p.id,
                "agent_role": p.agent_role,
                "display_name": p.display_name,
                "selection_reason": p.selection_reason,
                "status": p.status,
                "initial_position": p.initial_position,
                "revised_position": p.revised_position,
            }
            for p in participants
        ],
        "events": [
            {
                "id": e.id,
                "sequence_number": e.sequence_number,
                "round_number": e.round_number,
                "event_type": e.event_type,
                "speaker_role": e.speaker_role,
                "target_role": e.target_role,
                "summary": e.summary,
                "structured_payload": e.structured_payload,
                "citations": e.citations,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ],
        "conflicts": [
            {
                "id": c.id,
                "conflict_type": c.conflict_type,
                "severity": c.severity,
                "related_agents": c.related_agents,
                "explanation": c.explanation,
                "proposed_resolution": c.proposed_resolution,
                "resolution_status": c.resolution_status,
            }
            for c in conflicts
        ],
    }


@router.get("")
def list_meetings(
    startup_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Meeting).filter(Meeting.organization_id == current_user.organization_id)
    if startup_id:
        startup = get_authorized_startup(startup_id, current_user, db)
        q = q.filter(Meeting.startup_id == startup.id)
    rows = q.order_by(Meeting.created_at.desc()).limit(30).all()
    return [_serialize_meeting(db, m) for m in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_manual_meeting(
    payload: ManualMeetingCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    startup = get_authorized_startup(payload.startup_id, current_user, db)
    trace_id = getattr(request.state, "request_id", "manual-meeting")
    meeting = run_executive_meeting(
        db=db,
        startup=startup,
        title=payload.title,
        objective=payload.objective,
        trigger_type="founder_requested",
        trigger_explanation="Convened directly by the founder for cross-departmental executive alignment.",
        decision_to_make=payload.decision_to_make,
        participant_roles=payload.participant_roles,
        user_id=current_user.id,
        trace_id=trace_id,
        max_rounds=payload.max_rounds,
    )
    db.commit()
    db.refresh(meeting)
    return _serialize_meeting(db, meeting)


@router.get("/{meeting_id}")
def get_meeting_detail(
    meeting_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    m = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    if m.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Access denied.")
    return _serialize_meeting(db, m)


@router.get("/{meeting_id}/events")
def get_meeting_events(
    meeting_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    m = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    if m.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Access denied.")
    events = (
        db.query(MeetingEvent)
        .filter(MeetingEvent.meeting_id == m.id)
        .order_by(MeetingEvent.sequence_number.asc())
        .all()
    )
    return [
        {
            "id": e.id,
            "sequence_number": e.sequence_number,
            "round_number": e.round_number,
            "event_type": e.event_type,
            "speaker_role": e.speaker_role,
            "target_role": e.target_role,
            "summary": e.summary,
            "structured_payload": e.structured_payload,
            "citations": e.citations,
            "created_at": e.created_at.isoformat(),
        }
        for e in events
    ]


@router.get("/{meeting_id}/stream")
def stream_meeting_events_sse(
    meeting_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Server-Sent Events (SSE) endpoint streaming genuine persisted meeting events for live UI recovery."""
    m = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    if m.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    events = (
        db.query(MeetingEvent)
        .filter(MeetingEvent.meeting_id == m.id)
        .order_by(MeetingEvent.sequence_number.asc())
        .all()
    )
    serialized = [
        {
            "id": e.id,
            "sequence_number": e.sequence_number,
            "round_number": e.round_number,
            "event_type": e.event_type,
            "speaker_role": e.speaker_role,
            "target_role": e.target_role,
            "summary": e.summary,
            "created_at": e.created_at.isoformat(),
        }
        for e in events
    ]

    def _event_generator():
        for ev in serialized:
            yield f"event: meeting_event\ndata: {json.dumps(ev)}\n\n"
        yield f"event: complete\ndata: {json.dumps({'meeting_id': m.id, 'status': m.status})}\n\n"

    return StreamingResponse(_event_generator(), media_type="text/event-stream")


@router.post("/{meeting_id}/cancel")
def cancel_meeting(
    meeting_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    m = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    if m.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    m.status = "cancelled"
    record_audit_event(
        db=db,
        organization_id=current_user.organization_id,
        startup_id=m.startup_id,
        user_id=current_user.id,
        trace_id=m.trace_id,
        event_type="meeting.cancelled",
        entity_type="meeting",
        entity_id=m.id,
        actor_type="user",
        summary=f"Founder cancelled executive meeting '{m.title}'.",
    )
    db.commit()
    return {"id": m.id, "status": m.status}
