from datetime import date, datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.entities import Startup, Task, Decision, ConflictRecord
from app.tools.budget_calculator import format_currency
from app.services.audit_service import record_audit_event


def evaluate_proactive_risks(
    db: Session,
    startup: Startup,
    user_id: Optional[str] = None,
    record_audit: bool = False,
) -> Dict[str, Any]:
    """
    Milestone 9 — Proactive Workflow:
    Evaluates live startup constraints, task deadlines, budget reserves, open conflicts,
    and pending approvals to raise justified executive alerts and suggested meetings.
    """
    alerts: List[Dict[str, Any]] = []
    today_iso = date.today().isoformat()

    tasks = db.query(Task).filter(Task.startup_id == startup.id).all()
    open_tasks = [t for t in tasks if t.status != "completed"]
    overdue_tasks = [t for t in open_tasks if t.due_date < today_iso]
    blocked_tasks = [t for t in open_tasks if t.status == "blocked"]

    decisions = db.query(Decision).filter(Decision.startup_id == startup.id).all()
    pending_decisions = [d for d in decisions if d.status == "awaiting_approval"]
    revision_decisions = [d for d in decisions if d.status == "revision_requested"]
    approved_decisions = [d for d in decisions if d.status in ("approved", "executed")]

    open_conflicts = (
        db.query(ConflictRecord)
        .filter(
            ConflictRecord.startup_id == startup.id,
            ConflictRecord.resolution_status == "open",
        )
        .all()
    )

    # 1. Overdue Execution Tasks Condition
    if overdue_tasks:
        overdue_titles = [f"{t.title} (due {t.due_date}, owner {t.owner_role.upper()})" for t in overdue_tasks[:3]]
        alerts.append(
            {
                "alert_id": f"alert-overdue-{startup.id[:8]}",
                "category": "schedule_slippage",
                "severity": "critical" if len(overdue_tasks) >= 2 else "high",
                "agent_role": "cto" if any(t.owner_role == "cto" for t in overdue_tasks) else "pm",
                "title": f"{len(overdue_tasks)} Overdue Execution Task(s) Threaten Day-{startup.launch_deadline_days} Launch",
                "explanation": (
                    f"Deterministic schedule monitor detected {len(overdue_tasks)} uncompleted task(s) past due date "
                    f"({'; '.join(overdue_titles)}). Downstream dependencies and pre-launch freeze windows are at risk."
                ),
                "evidence": overdue_titles,
                "recommended_action": "Re-baseline critical path or trim non-essential scope in an Executive Alignment Meeting.",
                "suggested_meeting": {
                    "title": f"Proactive Recovery: {len(overdue_tasks)} Overdue Task(s) Slippage",
                    "objective": f"Resolve {len(overdue_tasks)} overdue task(s) and protect the {startup.launch_deadline_days}-day launch horizon.",
                    "decision_to_make": "Reallocate developer capacity or defer non-critical deliverables to v1.1.",
                    "participant_roles": ["cto", "pm", "cfo", "cmo"],
                    "max_rounds": 3,
                },
            }
        )

    # 2. Blocked Execution Tasks Condition
    if blocked_tasks:
        blocked_titles = [f"{t.title} ({t.owner_role.upper()})" for t in blocked_tasks[:3]]
        alerts.append(
            {
                "alert_id": f"alert-blocked-{startup.id[:8]}",
                "category": "execution_blocker",
                "severity": "high",
                "agent_role": "pm",
                "title": f"{len(blocked_tasks)} Execution Task(s) Marked Blocked",
                "explanation": (
                    f"Active workflow task(s) are blocked: {', '.join(blocked_titles)}. "
                    f"Unblocking dependencies is required to maintain sprint velocity with {startup.team_size} developer(s)."
                ),
                "evidence": blocked_titles,
                "recommended_action": "Review blocking dependencies in Tasks Board or convene CTO + PM unblock session.",
                "suggested_meeting": {
                    "title": "Proactive Unblock Review for Blocked Tasks",
                    "objective": f"Clear blockers on {', '.join(t.title for t in blocked_tasks[:2])}.",
                    "decision_to_make": "Approve workaround or scope adjustment to unblock critical-path work.",
                    "participant_roles": ["cto", "pm"],
                    "max_rounds": 2,
                },
            }
        )

    # 3. Low Remaining Budget / Reserve Compression Condition
    reserve_ratio = startup.remaining_budget / max(1.0, startup.budget)
    if startup.remaining_budget <= 0 or reserve_ratio < 0.15:
        is_zero = startup.remaining_budget <= 0
        alerts.append(
            {
                "alert_id": f"alert-budget-{startup.id[:8]}",
                "category": "budget_reserve_alert",
                "severity": "critical" if is_zero else "medium",
                "agent_role": "cfo",
                "title": (
                    "Capital Budget Exhausted"
                    if is_zero
                    else f"Low Remaining Capital Buffer ({round(reserve_ratio * 100, 1)}% Remaining)"
                ),
                "explanation": (
                    f"Remaining budget is {format_currency(startup.remaining_budget, startup.currency)} out of "
                    f"{format_currency(startup.budget, startup.currency)} total capital. "
                    + (
                        "Zero contingency remains; pause discretionary spend immediately."
                        if is_zero
                        else "Reserve is at or below the 15% safety threshold; any unplanned vendor or ad spend requires founder approval."
                    )
                ),
                "evidence": [
                    f"Total Budget: {format_currency(startup.budget, startup.currency)}",
                    f"Remaining Uncommitted Buffer: {format_currency(startup.remaining_budget, startup.currency)}",
                ],
                "recommended_action": "Lock remaining reserve and prohibit unapproved paid acquisition or contractor spend.",
                "suggested_meeting": {
                    "title": "CFO Capital Preservation & Runway Review",
                    "objective": f"Protect remaining {format_currency(startup.remaining_budget, startup.currency)} buffer through Day {startup.launch_deadline_days}.",
                    "decision_to_make": "Reallocate departmental caps or freeze discretionary spend.",
                    "participant_roles": ["cfo", "cmo", "cto"],
                    "max_rounds": 2,
                },
            }
        )

    # 4. Pending / Revision Decisions or Open Unresolved Conflicts
    if revision_decisions or open_conflicts:
        alerts.append(
            {
                "alert_id": f"alert-governance-{startup.id[:8]}",
                "category": "unresolved_governance",
                "severity": "high",
                "agent_role": "ceo",
                "title": "Unresolved Executive Conflicts or Revision Requests Require Action",
                "explanation": (
                    f"Detected {len(open_conflicts)} open conflict(s) and {len(revision_decisions)} revision-requested decision(s). "
                    "Execution tasks cannot proceed until conflicts are arbitrated and approved by the founder."
                ),
                "evidence": [
                    f"Open conflicts: {len(open_conflicts)}",
                    f"Revision requested decisions: {len(revision_decisions)}",
                ],
                "recommended_action": "Open Decision Center to finalize revisions or convene an alignment meeting.",
                "suggested_meeting": {
                    "title": "Governance Alignment: Resolve Open Conflicts & Revisions",
                    "objective": "Close open cross-functional conflicts and produce an approvable execution plan.",
                    "decision_to_make": "Finalize revised executive recommendation for founder approval.",
                    "participant_roles": ["cto", "cfo", "pm", "cmo"],
                    "max_rounds": 3,
                },
            }
        )
    elif pending_decisions:
        alerts.append(
            {
                "alert_id": f"alert-approval-gate-{startup.id[:8]}",
                "category": "awaiting_founder_approval",
                "severity": "medium",
                "agent_role": "pm",
                "title": f"{len(pending_decisions)} Executive Decision(s) Waiting at Founder Approval Gate",
                "explanation": (
                    f"'{pending_decisions[0].title}' has completed executive deliberation and is waiting for founder sign-off. "
                    "No execution tasks are created until you explicitly approve."
                ),
                "evidence": [d.title for d in pending_decisions[:3]],
                "recommended_action": "Review options, risks, and unresolved dissent in Decision Center and approve or request revision.",
                "suggested_meeting": None,
            }
        )

    # 5. Tight Launch Horizon with Oversized Scope and No Approved Plan
    if not approved_decisions and not pending_decisions and len(startup.mvp_scope or []) > 3 and startup.team_size <= 2 and startup.launch_deadline_days <= 90:
        alerts.append(
            {
                "alert_id": f"alert-scope-pressure-{startup.id[:8]}",
                "category": "scope_capacity_mismatch",
                "severity": "high",
                "agent_role": "cto",
                "title": f"Untrimmed Scope ({len(startup.mvp_scope)} Features) vs. {startup.team_size}-Dev / {startup.launch_deadline_days}-Day Constraint",
                "explanation": (
                    f"{startup.name} lists {len(startup.mvp_scope)} MVP scope items for {startup.team_size} developer(s) "
                    f"in {startup.launch_deadline_days} days without an approved P0 trim plan."
                ),
                "evidence": list(startup.mvp_scope[:4]),
                "recommended_action": "Run a cross-functional launch feasibility check or convene the AI Executive Team.",
                "suggested_meeting": {
                    "title": f"Proactive Scope & Feasibility Check ({startup.launch_deadline_days}-Day Target)",
                    "objective": f"Can {startup.name} launch {len(startup.mvp_scope)} features in {startup.launch_deadline_days} days with {startup.team_size} developer(s)?",
                    "decision_to_make": "Lock P0 MVP scope and phased delivery milestones.",
                    "participant_roles": ["cto", "cfo", "pm", "cmo"],
                    "max_rounds": 3,
                },
            }
        )

    status_label = "alerts_raised" if alerts else "healthy"
    if record_audit:
        record_audit_event(
            db=db,
            organization_id=startup.organization_id,
            startup_id=startup.id,
            user_id=user_id,
            event_type="proactive.alert.raised" if alerts else "proactive.check.healthy",
            entity_type="startup",
            entity_id=startup.id,
            actor_type="orchestrator",
            summary=(
                f"Proactive monitor raised {len(alerts)} justified alert(s) for '{startup.name}'."
                if alerts
                else f"Proactive monitor checked '{startup.name}' — all monitored conditions healthy."
            ),
            details={"alerts_count": len(alerts), "categories": [a["category"] for a in alerts]},
        )
        db.commit()

    return {
        "startup_id": startup.id,
        "startup_name": startup.name,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "status": status_label,
        "alerts_count": len(alerts),
        "alerts": alerts,
    }
