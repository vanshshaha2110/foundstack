from datetime import date, datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.entities import User, Task, Decision
from app.schemas.common import TaskCreateRequest, TaskUpdateRequest
from app.api.deps import get_current_user, get_authorized_startup
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/tasks", tags=["Task Management & Execution"])


def _serialize_task(t: Task, decision_title: Optional[str] = None):
    today_iso = date.today().isoformat()
    is_overdue = t.due_date < today_iso and t.status != "completed"
    return {
        "id": t.id,
        "startup_id": t.startup_id,
        "decision_id": t.decision_id,
        "decision_title": decision_title,
        "title": t.title,
        "description": t.description,
        "owner_role": t.owner_role,
        "due_date": t.due_date,
        "estimated_days": t.estimated_days,
        "priority": t.priority,
        "status": t.status,
        "is_overdue": is_overdue,
        "dependencies": t.dependencies,
        "completion_notes": t.completion_notes,
        "completed_at": t.completed_at.isoformat() if t.completed_at else None,
        "created_at": t.created_at.isoformat(),
        "updated_at": t.updated_at.isoformat(),
    }


@router.get("")
def list_tasks(
    startup_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    priority: Optional[str] = None,
    owner_role: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: str = "due_date",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Task).filter(Task.organization_id == current_user.organization_id)
    if startup_id:
        startup = get_authorized_startup(startup_id, current_user, db)
        q = q.filter(Task.startup_id == startup.id)
    if status_filter:
        q = q.filter(Task.status == status_filter.strip().lower())
    if priority:
        q = q.filter(Task.priority == priority.strip().lower())
    if owner_role:
        q = q.filter(Task.owner_role == owner_role.strip().lower())
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        q = q.filter(Task.title.ilike(pattern) | Task.description.ilike(pattern))

    if sort_by == "priority":
        q = q.order_by(Task.priority.asc(), Task.due_date.asc())
    elif sort_by == "created_at":
        q = q.order_by(Task.created_at.desc())
    else:
        q = q.order_by(Task.due_date.asc())

    rows = q.limit(100).all()
    decision_ids = list({t.decision_id for t in rows if t.decision_id})
    decisions_map = {}
    if decision_ids:
        for d in db.query(Decision).filter(Decision.id.in_(decision_ids)).all():
            decisions_map[d.id] = d.title

    return [_serialize_task(t, decisions_map.get(t.decision_id)) for t in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Create an execution task linked to a Decision.
    Enforces Section 14 rule: Only founder-approved decisions may create execution tasks.
    """
    startup = get_authorized_startup(payload.startup_id, current_user, db)
    decision = (
        db.query(Decision)
        .filter(
            Decision.id == payload.decision_id,
            Decision.startup_id == startup.id,
            Decision.organization_id == current_user.organization_id,
        )
        .first()
    )
    if not decision:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Originating decision not found for this startup.",
        )
    if decision.status not in ("approved", "executed"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot create execution tasks for a decision in status '{decision.status}'. Only founder-approved decisions may create tasks.",
        )

    t = Task(
        organization_id=startup.organization_id,
        startup_id=startup.id,
        decision_id=decision.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        owner_role=payload.owner_role.strip().lower(),
        due_date=payload.due_date.strip(),
        estimated_days=payload.estimated_days,
        priority=payload.priority.strip().lower(),
        status="todo",
        dependencies=payload.dependencies,
    )
    db.add(t)
    db.flush()

    existing_ids = list(decision.resulting_task_ids or [])
    if t.id not in existing_ids:
        existing_ids.append(t.id)
        decision.resulting_task_ids = existing_ids
        db.flush()

    record_audit_event(
        db=db,
        organization_id=startup.organization_id,
        startup_id=startup.id,
        user_id=current_user.id,
        event_type="task.created",
        entity_type="task",
        entity_id=t.id,
        actor_type="user",
        summary=f"Created task '{t.title}' linked to approved decision '{decision.title}'.",
        details={"decision_id": decision.id, "owner_role": t.owner_role},
    )
    db.commit()
    db.refresh(t)
    return _serialize_task(t, decision.title)


@router.get("/{task_id}")
def get_task_detail(
    task_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    t = db.query(Task).filter(Task.id == task_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Task not found.")
    if t.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Access denied.")
    d = db.query(Decision).filter(Decision.id == t.decision_id).first()
    return _serialize_task(t, d.title if d else None)


@router.patch("/{task_id}")
def update_task(
    task_id: str,
    payload: TaskUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    t = db.query(Task).filter(Task.id == task_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Task not found.")
    if t.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(t, k, v)

    if updates.get("status") == "completed" and not t.completed_at:
        t.completed_at = datetime.now(timezone.utc)
    elif "status" in updates and updates["status"] != "completed":
        t.completed_at = None

    db.flush()
    record_audit_event(
        db=db,
        organization_id=t.organization_id,
        startup_id=t.startup_id,
        user_id=current_user.id,
        event_type="task.updated",
        entity_type="task",
        entity_id=t.id,
        actor_type="user",
        summary=f"Updated task '{t.title}' (status={t.status}, due={t.due_date}).",
        details={"updated_fields": list(updates.keys()), "status": t.status},
    )
    db.commit()
    db.refresh(t)
    d = db.query(Decision).filter(Decision.id == t.decision_id).first()
    return _serialize_task(t, d.title if d else None)
