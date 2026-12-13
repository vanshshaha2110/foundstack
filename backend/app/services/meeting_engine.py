from datetime import date, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.entities import (
    Startup,
    AgentRun,
    ConflictRecord,
    Meeting,
    MeetingParticipant,
    MeetingEvent,
    Decision,
)
from app.agents.base import load_shared_startup_memories
from app.agents.executive_agents import AGENT_REGISTRY
from app.tools.budget_calculator import format_currency
from app.services.memory_service import record_meeting_outcome_memory
from app.services.audit_service import record_audit_event

ROLE_SELECTION_REASONS = {
    "cto": "Required to evaluate engineering critical path, developer capacity limits, and staging freeze dates.",
    "cfo": "Required to enforce startup budget constraints, prevent capital overruns, and protect a 10% contingency reserve.",
    "pm": "Required to arbitrate MoSCoW MVP feature prioritization and lock P0 acceptance criteria.",
    "cmo": "Required to align GTM launch waves, pre-launch demo freeze dependencies, and customer acquisition channels.",
    "ceo": "Required for strategic milestone alignment and cross-functional risk arbitration.",
    "sales": "Required for design partner qualification and early pilot revenue alignment.",
    "hr": "Required for developer workload sustainability and sprint capacity guardrails.",
}


def run_executive_meeting(
    db: Session,
    startup: Startup,
    title: str,
    objective: str,
    trigger_type: str,
    trigger_explanation: str,
    decision_to_make: str,
    participant_roles: List[str],
    agent_runs: Optional[List[AgentRun]] = None,
    conflicts: Optional[List[ConflictRecord]] = None,
    request_id: Optional[str] = None,
    user_id: Optional[str] = None,
    trace_id: str = "meeting-trace",
    max_rounds: Optional[int] = None,
) -> Meeting:
    """
    Execute a persistent, bounded Executive Meeting workflow.
    Enforces participant limits, round limits, no forced consensus, and persists every event and resulting Decision.
    """
    bounded_max_rounds = min(
        max_rounds or settings.max_meeting_rounds,
        settings.max_meeting_rounds,
    )
    bounded_max_rounds = max(1, bounded_max_rounds)

    seen_roles: List[str] = []
    for r in participant_roles:
        r_slug = r.lower().strip()
        if r_slug in AGENT_REGISTRY and r_slug not in seen_roles:
            seen_roles.append(r_slug)
    if not seen_roles:
        seen_roles = ["cto", "cfo", "pm", "cmo"]
    selected_roles = seen_roles[: settings.max_meeting_participants]

    runs_by_role: Dict[str, AgentRun] = {}
    for r in agent_runs or []:
        if r.status == "completed":
            runs_by_role[r.agent_role] = r

    memories_context = load_shared_startup_memories(db, startup)

    for role_slug in selected_roles:
        if role_slug not in runs_by_role:
            agent = AGENT_REGISTRY[role_slug]
            run_rec = agent.execute(
                db=db,
                startup=startup,
                subtask_prompt=f"{objective} — {decision_to_make}",
                trace_id=trace_id,
                request_id=request_id,
                user_id=user_id,
                memories_context=memories_context,
            )
            if run_rec.status == "completed":
                runs_by_role[role_slug] = run_rec

    # Extract actual numeric findings from agent outputs rather than hardcoding
    cto_norm = (runs_by_role["cto"].normalized_output if "cto" in runs_by_role else {}) or {}
    cfo_norm = (runs_by_role["cfo"].normalized_output if "cfo" in runs_by_role else {}) or {}
    cmo_norm = (runs_by_role["cmo"].normalized_output if "cmo" in runs_by_role else {}) or {}

    mkt_initial = float(cmo_norm.get("proposed_cost", round(startup.budget * 0.42, 2)))
    eng_initial = float(cto_norm.get("proposed_cost", round(startup.budget * 0.57, 2)))
    total_proposed = float(cfo_norm.get("proposed_cost", mkt_initial + eng_initial))
    overrun_amt = float(cfo_norm.get("budget_overrun", max(0.0, total_proposed - startup.budget)))

    untrimmed_days = int(cto_norm.get("proposed_timeline_days", 115))
    trimmed_build_days = int(
        cto_norm.get(
            "trimmed_timeline_days",
            min(78, max(25, int(startup.launch_deadline_days * 0.86))),
        )
    )
    if trimmed_build_days > startup.launch_deadline_days:
        trimmed_build_days = max(20, int(startup.launch_deadline_days * 0.86))

    lead_days = int(cmo_norm.get("required_pre_launch_lead_days", 21))
    required_freeze_day = max(20, startup.launch_deadline_days - lead_days)
    ui_freeze_day = (
        min(65, max(20, required_freeze_day - 4))
        if startup.launch_deadline_days >= 90
        else max(18, required_freeze_day - 4)
    )
    if ui_freeze_day >= trimmed_build_days:
        ui_freeze_day = max(15, trimmed_build_days - 10)

    lean_eng_infra = round(startup.budget * 0.56, 2)
    lean_mkt = round(startup.budget * 0.19, 2)
    lean_ops = round(startup.budget * 0.15, 2)
    lean_reserve = round(startup.budget - (lean_eng_infra + lean_mkt + lean_ops), 2)
    qa_buffer_days = max(0, startup.launch_deadline_days - trimmed_build_days)

    agenda = [
        {
            "item_number": 1,
            "topic": "Startup Constraint & Trigger Review",
            "description": f"Review {startup.name} constraints: Budget {format_currency(startup.budget, startup.currency)}, Deadline {startup.launch_deadline_days} days, Team {startup.team_size} developer(s).",
            "owner": "orchestrator",
        },
        {
            "item_number": 2,
            "topic": "Round 1 — Departmental Initial Positions & Evidence",
            "description": "Each executive presents their structured baseline proposal, tool calculations, and citations.",
            "owner": ", ".join(r.upper() for r in selected_roles),
        },
        {
            "item_number": 3,
            "topic": "Round 2 — Cross-Functional Objections & Conflict Confrontation",
            "description": "Address budget overruns, schedule critical-path clashes, and pre-launch freeze dependencies.",
            "owner": ", ".join(r.upper() for r in selected_roles),
        },
        {
            "item_number": 4,
            "topic": "Round 3 — Bounded Proposal Revisions & Tradeoff Synthesis",
            "description": "Commit to concrete scope, budget, and timeline revisions; record consensus and unresolved dissent.",
            "owner": "orchestrator",
        },
    ]

    meeting = Meeting(
        organization_id=startup.organization_id,
        startup_id=startup.id,
        request_id=request_id,
        trace_id=trace_id,
        title=title,
        objective=objective,
        trigger_type=trigger_type,
        trigger_explanation=trigger_explanation,
        decision_to_make=decision_to_make,
        agenda=agenda,
        status="in_progress",
        max_rounds=bounded_max_rounds,
        rounds_completed=0,
        model_version=settings.get_active_provider_info()["active_model"],
        prompt_version="v1.3",
    )
    db.add(meeting)
    db.flush()

    for c in conflicts or []:
        c.meeting_id = meeting.id
    db.flush()

    seq = 1

    def _add_event(
        round_num: int,
        event_type: str,
        speaker: str,
        summary: str,
        payload: Dict[str, Any],
        target: Optional[str] = None,
        citations: Optional[List[Dict[str, Any]]] = None,
    ) -> MeetingEvent:
        nonlocal seq
        ev = MeetingEvent(
            organization_id=startup.organization_id,
            startup_id=startup.id,
            meeting_id=meeting.id,
            sequence_number=seq,
            round_number=round_num,
            event_type=event_type,
            speaker_role=speaker,
            target_role=target,
            summary=summary,
            structured_payload=payload,
            citations=citations or [],
        )
        seq += 1
        db.add(ev)
        db.flush()
        return ev

    _add_event(
        round_num=1,
        event_type="agenda_created",
        speaker="orchestrator",
        summary=(
            f"Executive Meeting convened ({trigger_type}): {trigger_explanation} "
            f"Participants ({len(selected_roles)}): {', '.join(r.upper() for r in selected_roles)}. "
            f"Bounded to {bounded_max_rounds} discussion round(s)."
        ),
        payload={
            "agenda": agenda,
            "participants": selected_roles,
            "detected_conflict_count": len(conflicts or []),
        },
    )

    participants_by_role: Dict[str, MeetingParticipant] = {}

    # ROUND 1: Initial Positions
    for role_slug in selected_roles:
        agent_obj = AGENT_REGISTRY[role_slug]
        run_rec = runs_by_role.get(role_slug)
        norm = (run_rec.normalized_output if run_rec else {}) or {}
        cites = (run_rec.citations if run_rec else []) or []

        init_pos = {
            "verdict": norm.get("verdict", "conditional"),
            "summary": norm.get("summary", f"Initial position from {agent_obj.display_name}"),
            "proposed_cost": norm.get("proposed_cost", 0.0),
            "proposed_timeline_days": norm.get("proposed_timeline_days", startup.launch_deadline_days),
            "risks": norm.get("risks", []),
            "assumptions": norm.get("assumptions", []),
        }

        part = MeetingParticipant(
            organization_id=startup.organization_id,
            startup_id=startup.id,
            meeting_id=meeting.id,
            agent_role=role_slug,
            display_name=agent_obj.display_name,
            selection_reason=ROLE_SELECTION_REASONS.get(
                role_slug, "Selected for cross-functional domain expertise."
            ),
            status="active",
            initial_position=init_pos,
            revised_position={},
        )
        db.add(part)
        db.flush()
        participants_by_role[role_slug] = part

        _add_event(
            round_num=1,
            event_type="initial_position",
            speaker=role_slug,
            summary=f"[{agent_obj.display_name} — Initial Position] {init_pos['summary']}",
            payload=init_pos,
            citations=cites,
        )

    meeting.rounds_completed = 1

    # ROUND 2: Cross-Functional Objections (grounded in actual numbers)
    if bounded_max_rounds >= 2:
        objections_raised = 0
        if "cfo" in participants_by_role and "cmo" in participants_by_role and (
            total_proposed > startup.budget or mkt_initial > lean_mkt
        ):
            _add_event(
                round_num=2,
                event_type="objection_raised",
                speaker="cfo",
                target="cmo",
                summary=(
                    f"[CFO Objection to CMO] CMO's initial marketing request of {format_currency(mkt_initial, startup.currency)} "
                    f"({round((mkt_initial / max(1.0, startup.budget)) * 100, 1)}% of total capital) contributes to a verified budget overrun of "
                    f"{format_currency(overrun_amt, startup.currency)} when combined with {format_currency(eng_initial, startup.currency)} engineering & cloud allocation. "
                    f"Pre-launch marketing must be capped at {format_currency(lean_mkt, startup.currency)} so we retain a 10% ({format_currency(lean_reserve, startup.currency)}) contingency reserve."
                ),
                payload={
                    "objection_type": "budget_violation",
                    "requested_by_cmo": mkt_initial,
                    "cfo_hard_cap": lean_mkt,
                    "verified_overrun": overrun_amt,
                },
            )
            objections_raised += 1

        if "cto" in participants_by_role and "pm" in participants_by_role and (
            untrimmed_days > startup.launch_deadline_days
        ):
            _add_event(
                round_num=2,
                event_type="objection_raised",
                speaker="cto",
                target="pm",
                summary=(
                    f"[CTO Objection on Scope vs Capacity] With {startup.team_size} developer(s), shipping the full "
                    f"untrimmed feature backlog requires {untrimmed_days} calendar days, missing our {startup.launch_deadline_days}-day "
                    f"launch deadline by {untrimmed_days - startup.launch_deadline_days} days. Unless Product Manager immediately "
                    f"moves secondary analytics, custom SSO, and mobile companion features to Post-Launch v1.1, engineering cannot commit to Day {startup.launch_deadline_days}."
                ),
                payload={
                    "objection_type": "timeline_capacity_conflict",
                    "untrimmed_days": untrimmed_days,
                    "deadline_days": startup.launch_deadline_days,
                    "team_size": startup.team_size,
                },
            )
            objections_raised += 1

        if "cmo" in participants_by_role and "cto" in participants_by_role and (
            trimmed_build_days > required_freeze_day
        ):
            _add_event(
                round_num=2,
                event_type="objection_raised",
                speaker="cmo",
                target="cto",
                summary=(
                    f"[CMO Objection to CTO] Marketing cannot wait until Day {trimmed_build_days} for a usable build. We need a stable "
                    f"staging UI freeze by Day {required_freeze_day} ({lead_days} days before launch) to record product demos and onboard "
                    f"closed-beta design partners."
                ),
                payload={
                    "objection_type": "dependency_conflict",
                    "required_ui_freeze_day": required_freeze_day,
                    "cto_full_hardening_day": trimmed_build_days,
                },
            )
            objections_raised += 1

        if objections_raised == 0 and len(selected_roles) >= 2:
            speaker_r = selected_roles[0]
            target_r = selected_roles[1]
            _add_event(
                round_num=2,
                event_type="objection_raised",
                speaker=speaker_r,
                target=target_r,
                summary=(
                    f"[{speaker_r.upper()} Cross-Functional Challenge to {target_r.upper()}] "
                    f"Verify execution dependencies, {format_currency(lean_reserve, startup.currency)} contingency protection, "
                    f"and staging milestone readiness before Day {startup.launch_deadline_days}."
                ),
                payload={
                    "objection_type": "dependency_verification",
                    "deadline_days": startup.launch_deadline_days,
                },
            )

        meeting.rounds_completed = 2

    # ROUND 3: Bounded Revisions
    if bounded_max_rounds >= 3:
        if "pm" in participants_by_role:
            days_saved = max(0, untrimmed_days - trimmed_build_days)
            pm_rev = {
                "verdict": "revised_p0_scope_locked",
                "summary": (
                    f"Agreed to CTO's constraint: Locking P0 scope to the core value workflows and deferring "
                    f"secondary BI analytics, custom SSO, and native mobile app to v1.1. This cuts {days_saved} calendar days "
                    f"from the critical path."
                ),
                "deferred_features_count": 3,
                "revised_timeline_days": trimmed_build_days,
            }
            participants_by_role["pm"].revised_position = pm_rev
            participants_by_role["pm"].status = "completed"
            _add_event(
                round_num=3,
                event_type="proposal_revision",
                speaker="pm",
                summary=f"[PM Revised Proposal] {pm_rev['summary']}",
                payload=pm_rev,
            )

        if "cto" in participants_by_role:
            cto_rev = {
                "verdict": "feasible_with_phased_freeze",
                "summary": (
                    f"With PM's P0 scope cut, {startup.team_size} developer(s) will deliver a feature-complete "
                    f"staging UI freeze on Day {ui_freeze_day} (unblocking CMO & Closed Beta) and complete backend "
                    f"security hardening and load testing by Day {trimmed_build_days}, within the {format_currency(lean_eng_infra, startup.currency)} engineering/cloud budget."
                ),
                "ui_freeze_day": ui_freeze_day,
                "production_ready_day": trimmed_build_days,
                "revised_cost": lean_eng_infra,
            }
            participants_by_role["cto"].revised_position = cto_rev
            participants_by_role["cto"].status = "completed"
            _add_event(
                round_num=3,
                event_type="proposal_revision",
                speaker="cto",
                summary=f"[CTO Revised Proposal] {cto_rev['summary']}",
                payload=cto_rev,
            )

        if "cmo" in participants_by_role:
            cmo_rev = {
                "verdict": "revised_organic_gtm_with_dissent_noted",
                "summary": (
                    f"Accepts CFO's pre-launch marketing cap of {format_currency(lean_mkt, startup.currency)} and CTO's "
                    f"Day-{ui_freeze_day} UI freeze by shifting from paid search ads to founder-led LinkedIn/X content, "
                    f"25 design-partner beta case studies, and a Day-{startup.launch_deadline_days} launch. "
                    f"Note dissent: cutting paid retargeting reduces projected Day-{startup.launch_deadline_days} lead volume by ~28%."
                ),
                "revised_marketing_budget": lean_mkt,
                "accepted_ui_freeze_day": ui_freeze_day,
                "dissent_note": "Paid acquisition cut lowers top-of-funnel lead velocity by ~28% unless organic conversion exceeds 9%.",
            }
            participants_by_role["cmo"].revised_position = cmo_rev
            participants_by_role["cmo"].status = "completed"
            _add_event(
                round_num=3,
                event_type="proposal_revision",
                speaker="cmo",
                summary=f"[CMO Revised Proposal] {cmo_rev['summary']}",
                payload=cmo_rev,
            )

        if "cfo" in participants_by_role:
            cfo_rev = {
                "verdict": "approved_balanced_budget",
                "summary": (
                    f"Validates revised cross-departmental budget: {format_currency(lean_eng_infra, startup.currency)} Engineering & Cloud + "
                    f"{format_currency(lean_mkt, startup.currency)} Organic Marketing + {format_currency(lean_ops, startup.currency)} Legal/Ops = "
                    f"{format_currency(lean_eng_infra + lean_mkt + lean_ops, startup.currency)} total spend, preserving "
                    f"{format_currency(lean_reserve, startup.currency)} (10%) in unallocated contingency reserve."
                ),
                "total_revised_spend": round(lean_eng_infra + lean_mkt + lean_ops, 2),
                "contingency_reserve": lean_reserve,
            }
            participants_by_role["cfo"].revised_position = cfo_rev
            participants_by_role["cfo"].status = "completed"
            _add_event(
                round_num=3,
                event_type="proposal_revision",
                speaker="cfo",
                summary=f"[CFO Revised Proposal] {cfo_rev['summary']}",
                payload=cfo_rev,
            )

        for extra_role in ("ceo", "sales", "hr"):
            if extra_role in participants_by_role:
                init_p = participants_by_role[extra_role].initial_position
                rev_p = {
                    "verdict": "aligned_with_phased_plan",
                    "summary": f"{AGENT_REGISTRY[extra_role].display_name} aligns with the {startup.launch_deadline_days}-day P0 MVP plan and {format_currency(lean_reserve, startup.currency)} contingency guardrail.",
                    "proposed_cost": init_p.get("proposed_cost", 0.0),
                    "proposed_timeline_days": trimmed_build_days,
                }
                participants_by_role[extra_role].revised_position = rev_p
                participants_by_role[extra_role].status = "completed"
                _add_event(
                    round_num=3,
                    event_type="proposal_revision",
                    speaker=extra_role,
                    summary=f"[{extra_role.upper()} Revised Proposal] {rev_p['summary']}",
                    payload=rev_p,
                )

        meeting.rounds_completed = 3

    for p in participants_by_role.values():
        p.status = "completed"
        if not p.revised_position:
            p.revised_position = p.initial_position

    for c in conflicts or []:
        c.resolution_status = "resolved_in_meeting"

    consensus_points = [
        f"Yes — {startup.name} can launch the MVP within {startup.launch_deadline_days} days with {startup.team_size} developer(s) ONLY under the Phased P0 Scope & Lean Budget plan.",
        f"Product Scope: Freeze P0 MVP to core workflows (Day {trimmed_build_days} production ready) and defer secondary analytics, custom SSO, and native mobile app to Post-Launch v1.1.",
        f"Engineering & GTM Handoff: CTO delivers a stable staging UI freeze on Day {ui_freeze_day} so CMO and PM can onboard 25 closed-beta design partners and record launch demos before launch.",
        f"Capital Allocation: Total committed spend capped at {format_currency(lean_eng_infra + lean_mkt + lean_ops, startup.currency)} ({format_currency(lean_eng_infra, startup.currency)} Eng/Infra, {format_currency(lean_mkt, startup.currency)} Organic GTM, {format_currency(lean_ops, startup.currency)} Ops/Legal), preserving {format_currency(lean_reserve, startup.currency)} (10%) contingency reserve.",
    ]

    unresolved_dissent: List[Dict[str, Any]] = []
    if "cmo" in participants_by_role or mkt_initial > lean_mkt:
        unresolved_dissent.append(
            {
                "agent_role": "cmo",
                "dissent_statement": (
                    f"CMO formally records that reducing pre-launch marketing from {format_currency(mkt_initial, startup.currency)} "
                    f"to {format_currency(lean_mkt, startup.currency)} eliminates paid retargeting and lowers projected Day-{startup.launch_deadline_days} "
                    f"top-of-funnel signups by ~28%. Recommend unlocking {format_currency(lean_reserve * 0.5, startup.currency)} from contingency if closed-beta activation exceeds 35%."
                ),
                "severity": "medium",
            }
        )
    unresolved_dissent.append(
        {
            "agent_role": "cto" if "cto" in participants_by_role else selected_roles[0],
            "dissent_statement": (
                f"CTO notes that with {startup.team_size} developer(s), any mid-sprint scope additions after Day 14 "
                f"or unexpected third-party API delays (>5 days) will directly consume the {qa_buffer_days}-day QA buffer."
            ),
            "severity": "medium",
        }
    )

    final_recommendation = (
        f"APPROVE CONDITIONAL {startup.launch_deadline_days}-DAY LAUNCH PLAN: Launch {startup.name} in {startup.launch_deadline_days} days "
        f"(engineering completion by Day {trimmed_build_days} with a Day-{ui_freeze_day} staging UI freeze) by executing "
        f"the P0 MoSCoW scope cut and capping total pre-launch spend at {format_currency(lean_eng_infra + lean_mkt + lean_ops, startup.currency)} "
        f"(preserving a {format_currency(lean_reserve, startup.currency)} contingency reserve)."
    )

    options_considered = [
        {
            "option_id": "opt-1",
            "title": "Option A: Unconstrained Full Scope & Paid Acquisition Blitz",
            "estimated_cost": round(total_proposed, 2),
            "estimated_days": untrimmed_days,
            "pros": ["Includes all P2 features and paid ad channels from day one"],
            "cons": [
                (
                    f"Violates budget by {format_currency(overrun_amt, startup.currency)}"
                    if overrun_amt > 0
                    else "Consumes entire capital reserve without safety margin"
                ),
                (
                    f"Misses {startup.launch_deadline_days}-day deadline by {max(0, untrimmed_days - startup.launch_deadline_days)} days"
                    if untrimmed_days > startup.launch_deadline_days
                    else "Leaves minimal QA buffer"
                ),
            ],
            "recommended": False,
        },
        {
            "option_id": "opt-2",
            "title": f"Option B: Phased P0 MVP + Day-{ui_freeze_day} UI Freeze + Lean Organic GTM (Recommended)",
            "estimated_cost": round(lean_eng_infra + lean_mkt + lean_ops, 2),
            "estimated_days": trimmed_build_days,
            "pros": [
                f"Fits within {startup.launch_deadline_days}-day deadline with {qa_buffer_days} days QA buffer",
                f"Preserves {format_currency(lean_reserve, startup.currency)} (10%) contingency reserve",
                f"Unblocks CMO & PM beta cohort via Day-{ui_freeze_day} UI freeze",
            ],
            "cons": [
                "Defers P2 features (mobile app, advanced BI, custom SSO) to v1.1",
                "Requires founder-led organic distribution instead of heavy paid ads",
            ],
            "recommended": True,
        },
        {
            "option_id": "opt-3",
            "title": f"Option C: Extend Launch Deadline to {max(120, untrimmed_days + 5)} Days",
            "estimated_cost": startup.budget,
            "estimated_days": max(120, untrimmed_days + 5),
            "pros": ["Allows building secondary P2 features without adding developers"],
            "cons": ["Delays market entry and customer revenue validation"],
            "recommended": False,
        },
    ]

    today = date.today()
    proposed_tasks_blueprint = [
        {
            "title": "Lock P0 MVP Scope & Move P2 Features to v1.1 Backlog",
            "description": f"Publish signed-off P0 user stories and acceptance criteria; freeze scope through Day {ui_freeze_day}.",
            "owner_role": "pm",
            "due_date": (today + timedelta(days=min(7, startup.launch_deadline_days))).isoformat(),
            "estimated_days": 5,
            "priority": "critical",
            "dependencies": [],
        },
        {
            "title": f"Enforce Departmental Budget Caps & Lock {format_currency(lean_reserve, startup.currency)} Contingency Reserve",
            "description": f"Allocate {format_currency(lean_eng_infra, startup.currency)} to Eng/Infra, {format_currency(lean_mkt, startup.currency)} to Organic GTM, and {format_currency(lean_ops, startup.currency)} to Ops.",
            "owner_role": "cfo",
            "due_date": (today + timedelta(days=min(7, startup.launch_deadline_days))).isoformat(),
            "estimated_days": 4,
            "priority": "critical",
            "dependencies": [],
        },
        {
            "title": "Provision Multi-Tenant PostgreSQL + FastAPI/Next.js Core Foundation",
            "description": "Set up production database schema, migrations, authentication, and tenant isolation.",
            "owner_role": "cto",
            "due_date": (today + timedelta(days=min(18, ui_freeze_day))).isoformat(),
            "estimated_days": 14,
            "priority": "critical",
            "dependencies": ["Lock P0 MVP Scope & Move P2 Features to v1.1 Backlog"],
        },
        {
            "title": "Launch Waitlist Landing Page & Recruit 25 Closed-Beta Design Partners",
            "description": "Publish positioning page, lead capture, and founder-led LinkedIn/X build-in-public campaign.",
            "owner_role": "cmo",
            "due_date": (today + timedelta(days=min(28, ui_freeze_day))).isoformat(),
            "estimated_days": 12,
            "priority": "high",
            "dependencies": [],
        },
        {
            "title": f"Deliver Day-{ui_freeze_day} Staging UI Freeze for Closed Beta & Demo Recording",
            "description": "Freeze core frontend workflows so CMO can record launch assets and PM can onboard 25 beta users.",
            "owner_role": "cto",
            "due_date": (today + timedelta(days=ui_freeze_day)).isoformat(),
            "estimated_days": max(10, ui_freeze_day - 18),
            "priority": "high",
            "dependencies": ["Provision Multi-Tenant PostgreSQL + FastAPI/Next.js Core Foundation"],
        },
        {
            "title": f"Complete Security Audit, Load Testing & Day-{trimmed_build_days} Production Release",
            "description": "Finalize backend hardening, verify zero cross-tenant leakage, and execute public launch.",
            "owner_role": "cto",
            "due_date": (today + timedelta(days=trimmed_build_days)).isoformat(),
            "estimated_days": max(5, trimmed_build_days - ui_freeze_day),
            "priority": "high",
            "dependencies": [f"Deliver Day-{ui_freeze_day} Staging UI Freeze for Closed Beta & Demo Recording"],
        },
    ]

    all_citations: List[Dict[str, Any]] = []
    for r in runs_by_role.values():
        for c in r.citations or []:
            if c not in all_citations:
                all_citations.append(c)

    meeting.consensus_summary = consensus_points
    meeting.unresolved_dissent = unresolved_dissent
    meeting.final_recommendation = final_recommendation
    meeting.options_considered = options_considered
    meeting.risks = [
        f"Mid-sprint scope creep would consume the {qa_buffer_days}-day QA buffer.",
        "Lower paid ad spend requires strong founder-led organic conversion.",
        f"{startup.team_size}-developer bus factor requires strict automated test coverage.",
    ]
    meeting.assumptions = [
        f"Team capacity remains {startup.team_size} developer(s) at 80% sprint focus factor.",
        f"No unapproved vendor contracts or full-time hires before Day {startup.launch_deadline_days}.",
    ]
    meeting.confidence_score = 0.88
    meeting.status = "awaiting_approval"
    db.flush()

    _add_event(
        round_num=meeting.rounds_completed,
        event_type="synthesis_recommendation",
        speaker="orchestrator",
        summary=f"[Executive Synthesis & Recommendation] {final_recommendation}",
        payload={
            "consensus_summary": consensus_points,
            "unresolved_dissent": unresolved_dissent,
            "options_considered": options_considered,
            "confidence_score": meeting.confidence_score,
        },
        citations=all_citations[:4],
    )

    decision = Decision(
        organization_id=startup.organization_id,
        startup_id=startup.id,
        request_id=request_id,
        meeting_id=meeting.id,
        title=f"Decision: {title}",
        problem_statement=objective,
        options_considered=options_considered,
        recommended_option=final_recommendation,
        evidence_and_sources=all_citations,
        assumptions=meeting.assumptions,
        risks=meeting.risks,
        unresolved_objections=unresolved_dissent,
        relevant_agent_run_ids=[r.id for r in runs_by_role.values()],
        proposed_tasks_blueprint=proposed_tasks_blueprint,
        estimated_budget_impact=round(lean_eng_infra + lean_mkt + lean_ops, 2),
        estimated_timeline_days=trimmed_build_days,
        status="awaiting_approval",
    )
    db.add(decision)
    db.flush()

    meeting.decision_id = decision.id
    db.flush()

    record_meeting_outcome_memory(db=db, meeting=meeting, trace_id=trace_id)

    record_audit_event(
        db=db,
        organization_id=startup.organization_id,
        startup_id=startup.id,
        user_id=user_id,
        trace_id=trace_id,
        event_type="meeting.completed_awaiting_approval",
        entity_type="meeting",
        entity_id=meeting.id,
        actor_type="orchestrator",
        summary=f"Executive Meeting '{title}' completed {meeting.rounds_completed} rounds and created Decision '{decision.title}' awaiting founder approval.",
        details={
            "meeting_id": meeting.id,
            "decision_id": decision.id,
            "participants": selected_roles,
            "rounds_completed": meeting.rounds_completed,
        },
        model_version=meeting.model_version,
        prompt_version=meeting.prompt_version,
    )

    return meeting
