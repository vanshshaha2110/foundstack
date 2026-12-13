import re
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from app.models.entities import (
    Startup,
    FounderRequest,
    AgentRun,
    Decision,
    AgentConfig,
)
from app.agents.base import load_shared_startup_memories
from app.agents.executive_agents import AGENT_REGISTRY, ensure_startup_agent_configs
from app.services.conflict_detector import detect_and_persist_conflicts
from app.services.meeting_engine import run_executive_meeting
from app.services.audit_service import record_audit_event


def classify_intent_and_select_agents(
    prompt: str,
    requested_agents: Optional[List[str]] = None,
    force_meeting: bool = False,
) -> Tuple[str, str, List[str], List[Dict[str, str]]]:
    """
    Classify request intent & complexity, select relevant agents, and decompose into bounded subtasks.
    Simple single-domain questions use ONE appropriate agent; cross-functional/launch questions use multiple agents.
    """
    text = prompt.lower().strip()

    if requested_agents:
        valid = [r.lower().strip() for r in requested_agents if r.lower().strip() in AGENT_REGISTRY]
        if valid:
            complexity = "cross_functional" if len(valid) > 1 or force_meeting else "single_agent"
            subtasks = [
                {
                    "agent_role": r,
                    "subtask": f"[{r.upper()} Subtask] Analyze from {AGENT_REGISTRY[r].department} perspective: {prompt}",
                }
                for r in valid
            ]
            return "custom_selection", complexity, valid, subtasks

    # Cross-functional triggers (e.g., "Can we launch the MVP in 90 days with ₹5 lakh?", full launch plan, multi-department tradeoff)
    cross_functional_patterns = [
        r"can\s+we\s+launch",
        r"launch.*mvp",
        r"mvp.*launch",
        r"launch\s+plan",
        r"90\s*days",
        r"cross-functional",
        r"executive\s+meeting",
        r"company\s+plan",
        r"go-to-market\s+and\s+engineering",
        r"budget.*and.*timeline",
        r"timeline.*and.*budget",
        r"overall\s+readiness",
        r"can\s+we\s+ship",
    ]
    is_cross_functional = force_meeting or any(
        re.search(pat, text) for pat in cross_functional_patterns
    )

    domain_keywords = {
        "cto": [
            "architecture",
            "stack",
            "database",
            "postgres",
            "backend",
            "frontend",
            "security",
            "api",
            "technical",
            "engineering",
            "infrastructure",
            "code",
            "deployment",
        ],
        "cfo": [
            "budget",
            "cost",
            "runway",
            "burn",
            "finance",
            "financial",
            "pricing",
            "capital",
            "expense",
            "revenue",
            "margin",
            "₹",
            "inr",
            "usd",
            "lakh",
        ],
        "pm": [
            "feature",
            "backlog",
            "user story",
            "user stories",
            "prioritiz",
            "acceptance criteria",
            "scope",
            "product roadmap",
            "persona",
            "moscow",
        ],
        "cmo": [
            "marketing",
            "campaign",
            "acquisition",
            "positioning",
            "messaging",
            "channel",
            "waitlist",
            "growth",
            "seo",
            "social",
            "brand",
        ],
        "ceo": ["vision", "moat", "investor", "board", "long-term strategy"],
        "sales": ["outbound", "sales", "pipeline", "prospect", "crm", "closing"],
        "hr": ["hiring", "recruit", "talent", "contractor", "culture", "headcount"],
    }

    matched_roles: List[Tuple[str, int]] = []
    for role, kw_list in domain_keywords.items():
        hits = sum(1 for kw in kw_list if kw in text)
        if hits > 0:
            matched_roles.append((role, hits))

    matched_roles.sort(key=lambda item: item[1], reverse=True)

    if is_cross_functional:
        selected = ["cto", "cfo", "pm", "cmo"]
        subtasks = [
            {
                "agent_role": "cto",
                "subtask": f"Evaluate technical feasibility, critical-path engineering duration, and developer capacity for: {prompt}",
            },
            {
                "agent_role": "cfo",
                "subtask": f"Calculate deterministic budget allocation, overrun risks, and 10% contingency requirements for: {prompt}",
            },
            {
                "agent_role": "pm",
                "subtask": f"Define P0 Must-Have MVP scope vs Deferred P2 backlog to meet the launch window for: {prompt}",
            },
            {
                "agent_role": "cmo",
                "subtask": f"Design positioning, acquisition channels, pre-launch freeze lead time, and GTM campaign for: {prompt}",
            },
        ]
        return "cross_functional_launch_assessment", "cross_functional", selected, subtasks

    if len(matched_roles) >= 2 and matched_roles[1][1] >= 1:
        selected = [r for r, _ in matched_roles[:4]]
        subtasks = [
            {
                "agent_role": r,
                "subtask": f"Assess from {AGENT_REGISTRY[r].display_name} perspective: {prompt}",
            }
            for r in selected
        ]
        return "multi_department_analysis", "multi_agent", selected, subtasks

    # Simple single-domain request -> select ONLY the single best agent
    single_role = matched_roles[0][0] if matched_roles else "cto"
    subtasks = [
        {
            "agent_role": single_role,
            "subtask": prompt,
        }
    ]
    return f"{single_role}_domain_query", "single_agent", [single_role], subtasks


def execute_founder_request(
    db: Session,
    startup: Startup,
    prompt: str,
    user_id: Optional[str] = None,
    force_meeting: bool = False,
    requested_agents: Optional[List[str]] = None,
    trace_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Central Orchestrator workflow (Steps 1–14):
    1. Receive founder request
    2. Load authorized startup context & approved memories
    3. Identify intent & complexity
    4. Select relevant agents
    5. Decompose into bounded subtasks
    6. Execute selected agents (in parallel when multi-agent, persisting sequentially on DB session)
    7. Validate outputs (Pydantic)
    8. Capture citations, assumptions, risks, tool executions
    9. Normalize outputs
    10. Detect conflicts & dependencies
    11. Decide if executive meeting is justified
    12. Initiate executive meeting OR create direct decision recommendation
    13. Persist all records & audit events
    14. Return structured payload to founder
    """
    active_trace_id = trace_id or f"orch-{uuid.uuid4().hex[:12]}"

    ensure_startup_agent_configs(db, startup)
    memories_context = load_shared_startup_memories(db, startup)

    intent_category, complexity, selected_agents, subtasks = classify_intent_and_select_agents(
        prompt=prompt,
        requested_agents=requested_agents,
        force_meeting=force_meeting,
    )

    # Filter out disabled agents unless explicitly forced
    enabled_configs = {
        c.role_slug: c.is_enabled
        for c in db.query(AgentConfig).filter(AgentConfig.startup_id == startup.id).all()
    }
    active_selected = [
        r for r in selected_agents if enabled_configs.get(r, True)
    ] or selected_agents

    req_row = FounderRequest(
        organization_id=startup.organization_id,
        startup_id=startup.id,
        user_id=user_id,
        trace_id=active_trace_id,
        prompt=prompt,
        intent_category=intent_category,
        complexity=complexity,
        selected_agents=active_selected,
        subtasks=subtasks,
        workflow_state="executing_agents",
        meeting_required=False,
    )
    db.add(req_row)
    db.flush()

    record_audit_event(
        db=db,
        organization_id=startup.organization_id,
        startup_id=startup.id,
        user_id=user_id,
        trace_id=active_trace_id,
        event_type="orchestrator.request.received",
        entity_type="founder_request",
        entity_id=req_row.id,
        actor_type="orchestrator",
        summary=f"Orchestrator classified request ({intent_category}, {complexity}) and routed to {', '.join(r.upper() for r in active_selected)}.",
        details={
            "prompt": prompt,
            "selected_agents": active_selected,
            "subtasks": subtasks,
        },
    )

    # Prepare DB-backed inputs on main thread, then run stateless inference in parallel
    subtask_map = {item["agent_role"]: item["subtask"] for item in subtasks}
    prepared_list: List[Tuple[str, Any, Dict[str, Any]]] = []
    for role_slug in active_selected:
        agent = AGENT_REGISTRY[role_slug]
        sub_prompt = subtask_map.get(role_slug, prompt)
        prepared = agent.prepare_execution_inputs(
            db=db,
            startup=startup,
            subtask_prompt=sub_prompt,
            memories_context=memories_context,
        )
        prepared_list.append((role_slug, agent, prepared))

    if len(prepared_list) > 1:
        with ThreadPoolExecutor(max_workers=min(4, len(prepared_list))) as pool:
            futures = [
                pool.submit(agent.run_inference_stateless, startup, prepared)
                for _, agent, prepared in prepared_list
            ]
            inference_results = [f.result() for f in futures]
    else:
        inference_results = [
            agent.run_inference_stateless(startup, prepared)
            for _, agent, prepared in prepared_list
        ]

    agent_runs: List[AgentRun] = []
    for (role_slug, agent, prepared), inf_res in zip(prepared_list, inference_results):
        run_rec = agent.persist_execution_result(
            db=db,
            startup=startup,
            prepared=prepared,
            result=inf_res,
            trace_id=active_trace_id,
            request_id=req_row.id,
            user_id=user_id,
        )
        agent_runs.append(run_rec)

    # Step 10: Detect conflicts and cross-functional dependencies
    req_row.workflow_state = "detecting_conflicts"
    db.flush()

    conflicts = detect_and_persist_conflicts(
        db=db,
        startup=startup,
        agent_runs=agent_runs,
        request_id=req_row.id,
        trace_id=active_trace_id,
    )

    # Step 11: Decide whether an executive meeting is justified
    should_convene_meeting = (
        force_meeting
        or len(conflicts) > 0
        or complexity == "cross_functional"
    )

    meeting_obj = None
    decision_obj = None

    if should_convene_meeting and len(active_selected) >= 2:
        req_row.meeting_required = True
        req_row.workflow_state = "in_executive_meeting"
        db.flush()

        trigger_type = (
            "material_disagreement"
            if conflicts
            else ("founder_requested" if force_meeting else "high_impact_decision")
        )
        trigger_explanation = (
            f"Detected {len(conflicts)} cross-departmental conflict(s) ({', '.join(c.conflict_type for c in conflicts)}) "
            f"requiring executive arbitration across {', '.join(r.upper() for r in active_selected)}."
            if conflicts
            else f"High-impact cross-functional request requiring synchronized decision across {', '.join(r.upper() for r in active_selected)}."
        )

        meeting_obj = run_executive_meeting(
            db=db,
            startup=startup,
            title=f"Executive Alignment: {prompt[:90]}",
            objective=prompt,
            trigger_type=trigger_type,
            trigger_explanation=trigger_explanation,
            decision_to_make=f"Determine the coordinated execution plan for: {prompt}",
            participant_roles=active_selected,
            agent_runs=agent_runs,
            conflicts=conflicts,
            request_id=req_row.id,
            user_id=user_id,
            trace_id=active_trace_id,
        )
        req_row.meeting_id = meeting_obj.id
        req_row.decision_id = meeting_obj.decision_id
        req_row.synthesized_summary = meeting_obj.final_recommendation
        req_row.workflow_state = "awaiting_founder_approval"
        db.flush()

        if meeting_obj.decision_id:
            decision_obj = db.query(Decision).filter(Decision.id == meeting_obj.decision_id).first()
    else:
        primary_run = agent_runs[0]
        norm = primary_run.normalized_output or {}
        summary_text = norm.get("summary", "Agent analysis completed.")
        proposed_tasks = norm.get("proposed_tasks", [])

        decision_obj = Decision(
            organization_id=startup.organization_id,
            startup_id=startup.id,
            request_id=req_row.id,
            meeting_id=None,
            title=f"{AGENT_REGISTRY[primary_run.agent_role].display_name} Recommendation: {prompt[:80]}",
            problem_statement=prompt,
            options_considered=[
                {
                    "option_id": "opt-direct-1",
                    "title": f"Adopt {primary_run.agent_role.upper()} Recommendation",
                    "estimated_cost": float(norm.get("proposed_cost", 0.0)),
                    "estimated_days": int(norm.get("proposed_timeline_days", 14)),
                    "pros": ["Directly addresses domain request with validated schema"],
                    "cons": ["Single-department scope"],
                    "recommended": True,
                }
            ],
            recommended_option=summary_text,
            evidence_and_sources=primary_run.citations or [],
            assumptions=primary_run.assumptions or [],
            risks=primary_run.risks or [],
            unresolved_objections=[],
            relevant_agent_run_ids=[r.id for r in agent_runs],
            proposed_tasks_blueprint=proposed_tasks,
            estimated_budget_impact=float(norm.get("proposed_cost", 0.0)),
            estimated_timeline_days=int(norm.get("proposed_timeline_days", 14)),
            status="awaiting_approval",
        )
        db.add(decision_obj)
        db.flush()

        req_row.decision_id = decision_obj.id
        req_row.synthesized_summary = summary_text
        req_row.workflow_state = "completed"
        db.flush()

    db.commit()

    return {
        "request_id": req_row.id,
        "trace_id": active_trace_id,
        "prompt": req_row.prompt,
        "intent_category": req_row.intent_category,
        "complexity": req_row.complexity,
        "selected_agents": req_row.selected_agents,
        "subtasks": req_row.subtasks,
        "workflow_state": req_row.workflow_state,
        "meeting_required": req_row.meeting_required,
        "synthesized_summary": req_row.synthesized_summary,
        "agent_runs": [
            {
                "id": r.id,
                "agent_role": r.agent_role,
                "display_name": AGENT_REGISTRY[r.agent_role].display_name,
                "status": r.status,
                "structured_output": r.structured_output,
                "normalized_output": r.normalized_output,
                "citations": r.citations,
                "tool_executions": r.tool_Executions,
                "assumptions": r.assumptions,
                "risks": r.risks,
                "model_provider": r.model_provider,
                "model_version": r.model_version,
                "prompt_version": r.prompt_version,
                "latency_ms": r.latency_ms,
                "created_at": r.created_at.isoformat(),
            }
            for r in agent_runs
        ],
        "conflicts": [
            {
                "id": c.id,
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
            }
            for c in conflicts
        ],
        "meeting_id": meeting_obj.id if meeting_obj else None,
        "decision_id": decision_obj.id if decision_obj else None,
    }
