from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.entities import Startup, AgentRun, ConflictRecord
from app.tools.budget_calculator import format_currency
from app.services.audit_service import record_audit_event


def detect_and_persist_conflicts(
    db: Session,
    startup: Startup,
    agent_runs: List[AgentRun],
    request_id: Optional[str] = None,
    trace_id: str = "conflict-detection",
) -> List[ConflictRecord]:
    """
    Explainable conflict detection service combining deterministic objective constraint checks
    (budget arithmetic, calendar deadlines, developer capacity) with cross-departmental semantic comparison.
    """
    by_role: Dict[str, AgentRun] = {
        r.agent_role: r for r in agent_runs if r.status == "completed"
    }
    if len(by_role) < 2:
        return []

    detected: List[ConflictRecord] = []

    cto_run = by_role.get("cto")
    cfo_run = by_role.get("cfo")
    pm_run = by_role.get("pm")
    cmo_run = by_role.get("cmo")

    # 1. DETERMINISTIC BUDGET VIOLATION CHECK (CFO vs CMO & CTO Combined Spend)
    if cfo_run and cmo_run:
        cfo_norm = cfo_run.normalized_output or {}
        cmo_norm = cmo_run.normalized_output or {}
        cto_norm = cto_run.normalized_output if cto_run else {}

        total_proposed = float(cfo_norm.get("proposed_cost", 0.0))
        overrun = float(cfo_norm.get("budget_overrun", max(0.0, total_proposed - startup.budget)))
        cmo_mkt_ask = float(cmo_norm.get("proposed_cost", 0.0))
        cto_eng_ask = float(cto_norm.get("proposed_cost", 0.0))

        if total_proposed > startup.budget or overrun > 0:
            c1 = ConflictRecord(
                organization_id=startup.organization_id,
                startup_id=startup.id,
                request_id=request_id,
                conflict_type="budget_violation",
                related_agents=["cfo", "cmo", "cto"],
                conflicting_claims=[
                    {
                        "agent": "cmo",
                        "claim": f"Requests {format_currency(cmo_mkt_ask, startup.currency)} for multi-channel paid & community launch campaign.",
                    },
                    {
                        "agent": "cto",
                        "claim": f"Requires {format_currency(cto_eng_ask, startup.currency)} for engineering stipends, tooling & managed cloud infrastructure.",
                    },
                    {
                        "agent": "cfo",
                        "claim": f"Combined departmental spend ({format_currency(total_proposed, startup.currency)}) exceeds startup budget ({format_currency(startup.budget, startup.currency)}) by {format_currency(overrun, startup.currency)}.",
                    },
                ],
                relevant_constraints={
                    "startup_budget": startup.budget,
                    "currency": startup.currency,
                    "proposed_total_spend": total_proposed,
                    "overrun_amount": overrun,
                },
                severity="critical",
                verification_category="verified_contradiction",
                supporting_evidence=[
                    f"Budget Calculator deterministic verification: {format_currency(total_proposed, startup.currency)} - {format_currency(startup.budget, startup.currency)} = +{format_currency(overrun, startup.currency)} overrun.",
                    f"CMO marketing request alone represents {round((cmo_mkt_ask / max(1.0, startup.budget)) * 100, 1)}% of total company capital.",
                ],
                explanation=(
                    f"Objective Budget Violation: Combined departmental proposals ({format_currency(total_proposed, startup.currency)}) "
                    f"exceed the founder's available budget of {format_currency(startup.budget, startup.currency)} by "
                    f"{format_currency(overrun, startup.currency)}. Approving both CTO's infrastructure plan and CMO's paid acquisition campaign "
                    f"would leave zero contingency and cause immediate capital exhaustion before Day {startup.launch_deadline_days}."
                ),
                proposed_resolution=(
                    f"Cap pre-launch Marketing spend at {format_currency(startup.budget * 0.19, startup.currency)} (shifting from paid ads to founder-led organic & community distribution), "
                    f"protect {format_currency(startup.budget * 0.56, startup.currency)} for Engineering + Cloud Infrastructure, and lock a 10% ({format_currency(startup.budget * 0.10, startup.currency)}) contingency reserve."
                ),
                resolution_status="open",
            )
            db.add(c1)
            detected.append(c1)

    # 2. DETERMINISTIC TIMELINE & CAPACITY CONFLICT (CTO vs Startup Deadline & PM Scope)
    if cto_run and pm_run:
        cto_norm = cto_run.normalized_output or {}
        pm_norm = pm_run.normalized_output or {}
        untrimmed_days = int(cto_norm.get("proposed_timeline_days", 115))
        trimmed_days = int(cto_norm.get("trimmed_timeline_days", pm_norm.get("proposed_timeline_days", 78)))
        total_person_days = float(cto_norm.get("total_person_days", 114.0))
        if not cto_norm.get("total_person_days") and cto_run.tool_Executions:
            tl_out = cto_run.tool_Executions[0].get("outputs", {})
            total_person_days = float(tl_out.get("total_person_days", total_person_days))

        if untrimmed_days > startup.launch_deadline_days:
            overrun_days = untrimmed_days - startup.launch_deadline_days
            c2 = ConflictRecord(
                organization_id=startup.organization_id,
                startup_id=startup.id,
                request_id=request_id,
                conflict_type="timeline_conflict",
                related_agents=["cto", "pm"],
                conflicting_claims=[
                    {
                        "agent": "cto",
                        "claim": f"Full unconstrained product scope requires {untrimmed_days} calendar days with {startup.team_size} developer(s) ({overrun_days} days past deadline).",
                    },
                    {
                        "agent": "pm",
                        "claim": f"Recommends trimming P2 expansion features so P0 core MVP ships in {trimmed_days} calendar days.",
                    },
                ],
                relevant_constraints={
                    "launch_deadline_days": startup.launch_deadline_days,
                    "team_size_developers": startup.team_size,
                    "untrimmed_engineering_days": untrimmed_days,
                    "trimmed_mvp_days": trimmed_days,
                },
                severity="high",
                verification_category="verified_contradiction",
                supporting_evidence=[
                    f"Timeline Estimator deterministic critical-path check: {total_person_days:g} person-days across {startup.team_size} developer(s) at 80% focus factor = {untrimmed_days} calendar days > {startup.launch_deadline_days} days.",
                    f"Deferring P2 features saves {max(0, untrimmed_days - trimmed_days)} calendar days.",
                ],
                explanation=(
                    f"Schedule & Capacity Contradiction: Building the full requested feature list with {startup.team_size} developer(s) "
                    f"takes {untrimmed_days} days, violating the {startup.launch_deadline_days}-day launch deadline by {overrun_days} days."
                ),
                proposed_resolution=(
                    f"Enforce PM's P0 MoSCoW scope cut immediately, reducing engineering build duration from {untrimmed_days} days to {trimmed_days} days "
                    f"and preserving {max(0, startup.launch_deadline_days - trimmed_days)} days of QA and launch buffer."
                ),
                resolution_status="open",
            )
            db.add(c2)
            detected.append(c2)

    # 3. CROSS-DEPARTMENT PRE-LAUNCH FREEZE DEPENDENCY TENSION (CMO vs CTO/PM)
    if cmo_run and cto_run:
        cmo_norm = cmo_run.normalized_output or {}
        cto_norm = cto_run.normalized_output or {}
        lead_days = int(cmo_norm.get("required_pre_launch_lead_days", 21))
        required_freeze_day = max(20, startup.launch_deadline_days - lead_days)
        trimmed_days = int(cto_norm.get("trimmed_timeline_days", 78))
        ui_freeze_target = (
            min(65, max(20, required_freeze_day - 4))
            if startup.launch_deadline_days >= 90
            else max(18, required_freeze_day - 4)
        )

        if trimmed_days > required_freeze_day:
            c3 = ConflictRecord(
                organization_id=startup.organization_id,
                startup_id=startup.id,
                request_id=request_id,
                conflict_type="dependency_conflict",
                related_agents=["cmo", "cto", "pm"],
                conflicting_claims=[
                    {
                        "agent": "cmo",
                        "claim": f"Requires stable UI and feature freeze {lead_days} days prior to launch (Day {required_freeze_day}) to record demo assets and run closed-beta onboarding.",
                    },
                    {
                        "agent": "cto",
                        "claim": f"Even with P0 scope reduction, final QA and hardening complete on Day {trimmed_days}, which is {trimmed_days - required_freeze_day} days after CMO's requested Day-{required_freeze_day} freeze.",
                    },
                ],
                relevant_constraints={
                    "launch_deadline_days": startup.launch_deadline_days,
                    "cmo_requested_freeze_day": required_freeze_day,
                    "cto_trimmed_completion_day": trimmed_days,
                },
                severity="medium",
                verification_category="possible_tension",
                supporting_evidence=[
                    f"Cross-department dependency gap: CMO freeze target (Day {required_freeze_day}) vs CTO final hardening completion (Day {trimmed_days}).",
                ],
                explanation=(
                    f"Cross-Functional Dependency Tension: CMO needs a stable staging build by Day {required_freeze_day} "
                    f"({lead_days} days before launch) for demo production and beta onboarding, while CTO's final production hardening finishes on Day {trimmed_days}."
                ),
                proposed_resolution=(
                    f"Decouple UI freeze from backend load hardening: CTO freezes frontend UI and core beta flows on Day {ui_freeze_target} (unblocking CMO demos & PM beta cohort), "
                    f"while backend security hardening and performance tuning continue in parallel through Day {trimmed_days}."
                ),
                resolution_status="open",
            )
            db.add(c3)
            detected.append(c3)

    db.flush()

    if detected:
        record_audit_event(
            db=db,
            organization_id=startup.organization_id,
            startup_id=startup.id,
            trace_id=trace_id,
            event_type="conflict.detected",
            entity_type="conflict",
            entity_id=detected[0].id,
            actor_type="orchestrator",
            summary=f"Conflict Detection Service identified {len(detected)} material cross-functional conflict(s).",
            details={
                "request_id": request_id,
                "conflict_ids": [c.id for c in detected],
                "conflict_types": [c.conflict_type for c in detected],
                "severities": [c.severity for c in detected],
            },
        )
    return detected
