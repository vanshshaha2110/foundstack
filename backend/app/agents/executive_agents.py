from datetime import date, timedelta
from typing import Dict, Any, List, Tuple
from pydantic import BaseModel
from app.agents.base import BaseAgent
from app.models.entities import Startup, AgentConfig
from app.schemas.common import (
    SourceCitation,
    CTOAgentOutput,
    CFOAgentOutput,
    ProductManagerAgentOutput,
    CMOAgentOutput,
    ExtendedRoleAgentOutput,
    BudgetCalculationRequest,
    BudgetExpenseItem,
    TimelineEstimateRequest,
    TimelineTaskInput,
)
from app.tools.budget_calculator import calculate_budget, format_currency
from app.tools.timeline_estimator import estimate_timeline


class CTOAgent(BaseAgent):
    role_slug = "cto"
    display_name = "CTO / VP of Engineering"
    department = "Technology & Architecture"
    is_mvp_core = True
    prompt_version = "v1.2"
    allowed_tools = ["timeline_estimator", "knowledge_retrieval"]
    retrieval_scopes = ["general", "role", "startup"]
    responsibilities = [
        "Technical architecture & stack selection",
        "Development timeline & critical-path planning",
        "Technical feasibility & engineering capacity analysis",
        "Security risks, tenant isolation & infrastructure dependencies",
    ]
    output_schema = CTOAgentOutput

    def get_system_prompt(self, startup: Startup) -> str:
        return (
            f"You are the CTO of {startup.name}. Your responsibility is technical architecture, stack selection, "
            f"engineering feasibility, security, and realistic delivery scheduling for a team of {startup.team_size} "
            f"developer(s) targeting a {startup.launch_deadline_days}-day launch window."
        )

    def build_structured_output(
        self,
        startup: Startup,
        subtask_prompt: str,
        citations: List[SourceCitation],
        memories_context: List[Dict[str, Any]],
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        scope_items = startup.mvp_scope or [
            "Core multi-tenant SaaS authentication & onboarding",
            "Primary customer workflow & dashboard",
            "Automated billing & subscription gateway",
            "Advanced analytics & custom reporting suite",
            "Native mobile companion app & third-party webhooks",
        ]

        # Build deterministic timeline tasks based on startup's actual scope & team size
        tasks_input = [
            TimelineTaskInput(
                id="eng-1",
                title="Foundation, Auth, Multi-Tenant DB & CI/CD Pipeline",
                owner_role="cto",
                estimated_person_days=16.0,
                dependencies=[],
                is_mvp_critical=True,
            ),
            TimelineTaskInput(
                id="eng-2",
                title=f"Core Domain Engine: {scope_items[0] if scope_items else 'Primary Workflow'}",
                owner_role="cto",
                estimated_person_days=28.0,
                dependencies=["eng-1"],
                is_mvp_critical=True,
            ),
            TimelineTaskInput(
                id="eng-3",
                title="Frontend Application, Dashboard & Customer Onboarding Flow",
                owner_role="cto",
                estimated_person_days=22.0,
                dependencies=["eng-1"],
                is_mvp_critical=True,
            ),
            TimelineTaskInput(
                id="eng-4",
                title="Security Hardening, Load Testing, QA & Production Deployment",
                owner_role="cto",
                estimated_person_days=14.0,
                dependencies=["eng-2", "eng-3"],
                is_mvp_critical=True,
            ),
            TimelineTaskInput(
                id="eng-5",
                title="Secondary Integrations, Custom BI Reporting & Mobile Companion",
                owner_role="cto",
                estimated_person_days=34.0,
                dependencies=["eng-2"],
                is_mvp_critical=False,
            ),
        ]

        tl_req = TimelineEstimateRequest(
            deadline_days=startup.launch_deadline_days,
            team_size=startup.team_size,
            productive_days_per_week=5,
            focus_factor=0.80,
            tasks=tasks_input,
        )
        tl_res = estimate_timeline(tl_req)

        eng_infra_cost = round(startup.budget * 0.57, 2)
        verdict = (
            "feasible"
            if tl_res.is_feasible_within_deadline
            else (
                "conditional_on_scope_reduction"
                if tl_res.is_mvp_trimmed_feasible
                else "infeasible_without_more_developers"
            )
        )

        today = date.today()
        output_dict = {
            "agent_role": "cto",
            "executive_summary": (
                f"With {startup.team_size} developer(s) and a {startup.launch_deadline_days}-day deadline, "
                f"the full unconstrained feature set requires {tl_res.estimated_calendar_days_untrimmed} calendar days "
                f"({tl_res.schedule_overrun_days} days over deadline). However, scoping strictly to the P0 MVP core "
                f"reduces engineering delivery to {tl_res.estimated_calendar_days_mvp_trimmed} calendar days, leaving "
                f"{tl_res.slack_days} days for QA, security audit, and launch readiness."
            ),
            "feasibility_verdict": verdict,
            "recommended_stack": {
                "frontend": "Next.js 14 (TypeScript, Tailwind CSS, App Router)",
                "backend": "Python FastAPI + Pydantic v2 + SQLAlchemy 2.0",
                "database": "Managed PostgreSQL 16 + pgvector with Row-Level Security",
                "infrastructure": "Managed Container Hosting + Managed Postgres + Cloudflare WAF",
            },
            "architecture_recommendations": [
                "Adopt a modular monolith architecture in FastAPI + Next.js to eliminate microservice deployment overhead for a 2-developer team.",
                "Enforce tenant isolation at both the FastAPI dependency layer and PostgreSQL Row-Level Security (RLS) policy layer.",
                f"Freeze schema and core API contracts by Day {min(30, max(14, startup.launch_deadline_days // 3))} to unblock frontend integration and beta testing.",
            ],
            "technical_roadmap_phases": [
                {
                    "phase": "Phase 1 (Days 1–20): Foundation & Multi-Tenant Core",
                    "deliverables": ["Database schema & migrations", "Auth & RBAC", "CI/CD & staging environment"],
                    "estimated_days": 20,
                },
                {
                    "phase": "Phase 2 (Days 21–58): Core MVP Workflow & Integrations",
                    "deliverables": ["Primary domain services", "Customer dashboard", "Payment/onboarding flow"],
                    "estimated_days": 38,
                },
                {
                    "phase": f"Phase 3 (Days 59–{tl_res.estimated_calendar_days_mvp_trimmed}): Hardening, QA & Production Launch",
                    "deliverables": ["Security audit & penetration checklist", "Beta bug triage", "Production cutover"],
                    "estimated_days": max(10, tl_res.estimated_calendar_days_mvp_trimmed - 58),
                },
            ],
            "estimated_engineering_days": tl_res.estimated_calendar_days_untrimmed,
            "required_developers": startup.team_size,
            "estimated_infra_and_dev_cost": eng_infra_cost,
            "security_and_technical_risks": [
                f"Full scope ({tl_res.estimated_calendar_days_untrimmed} days) exceeds the {startup.launch_deadline_days}-day deadline by {tl_res.schedule_overrun_days} days if secondary features are not deferred.",
                f"Bus-factor risk with {startup.team_size} developer(s); mitigated via strict automated pytest coverage and managed database backups.",
                "Cross-tenant data exposure risk if authorization checks are not enforced server-side on every endpoint.",
            ],
            "engineering_dependencies": [
                "Product Manager must lock P0 MVP acceptance criteria by Day 7.",
                "CFO must approve cloud & API infrastructure allocation of "
                + format_currency(eng_infra_cost, startup.currency)
                + ".",
                "CMO beta campaign must wait until staging environment is ready on Day 60.",
            ],
            "proposed_tasks": [
                {
                    "title": "Provision PostgreSQL + pgvector & execute initial Alembic migrations",
                    "description": "Set up production-grade relational schema with tenant isolation constraints and automated backups.",
                    "owner_role": "cto",
                    "due_date": (today + timedelta(days=10)).isoformat(),
                    "estimated_days": 10,
                    "priority": "critical",
                },
                {
                    "title": "Implement Core MVP Backend Services & Security Middleware",
                    "description": "Build primary business workflow endpoints, rate limiting, and audit logging.",
                    "owner_role": "cto",
                    "due_date": (today + timedelta(days=45)).isoformat(),
                    "estimated_days": 35,
                    "priority": "high",
                },
                {
                    "title": "Execute End-to-End QA, Security Audit & Production Cutover",
                    "description": "Verify tenant isolation, load performance, and deploy release candidate.",
                    "owner_role": "cto",
                    "due_date": (today + timedelta(days=min(82, startup.launch_deadline_days - 5))).isoformat(),
                    "estimated_days": 14,
                    "priority": "high",
                },
            ],
            "assumptions": tl_res.assumptions,
            "citations": [c.model_dump() for c in citations],
        }

        memory_notes = [
            f"Shared Memory ({m.get('type')}): {m.get('title')} — {m.get('content')}"
            for m in memories_context
            if m.get("type") in ("approved_decision", "founder_preference")
        ][:2]

        tool_records = [
            {
                "tool_name": "timeline_estimator",
                "inputs": tl_req.model_dump(),
                "outputs": tl_res.model_dump(),
                "status": "success",
            }
        ]
        output_dict["assumptions"] = list(output_dict["assumptions"]) + memory_notes
        return output_dict, tool_records

    def normalize_output(self, validated_output: BaseModel, startup: Startup) -> Dict[str, Any]:
        out: CTOAgentOutput = validated_output  # type: ignore
        tl_trimmed = estimate_timeline(
            TimelineEstimateRequest(
                deadline_days=startup.launch_deadline_days,
                team_size=startup.team_size,
                productive_days_per_week=5,
                focus_factor=0.80,
                tasks=[
                    TimelineTaskInput(
                        id="eng-1",
                        title="Foundation & Auth",
                        owner_role="cto",
                        estimated_person_days=16.0,
                        dependencies=[],
                        is_mvp_critical=True,
                    ),
                    TimelineTaskInput(
                        id="eng-2",
                        title="Core Domain Engine",
                        owner_role="cto",
                        estimated_person_days=28.0,
                        dependencies=["eng-1"],
                        is_mvp_critical=True,
                    ),
                    TimelineTaskInput(
                        id="eng-3",
                        title="Frontend & Onboarding",
                        owner_role="cto",
                        estimated_person_days=22.0,
                        dependencies=["eng-1"],
                        is_mvp_critical=True,
                    ),
                    TimelineTaskInput(
                        id="eng-4",
                        title="QA & Hardening",
                        owner_role="cto",
                        estimated_person_days=14.0,
                        dependencies=["eng-2", "eng-3"],
                        is_mvp_critical=True,
                    ),
                    TimelineTaskInput(
                        id="eng-5",
                        title="Post-MVP Scope",
                        owner_role="cto",
                        estimated_person_days=34.0,
                        dependencies=["eng-2"],
                        is_mvp_critical=False,
                    ),
                ],
            )
        )
        return {
            "agent_role": "cto",
            "verdict": out.feasibility_verdict,
            "summary": out.executive_summary,
            "proposed_cost": out.estimated_infra_and_dev_cost,
            "proposed_timeline_days": out.estimated_engineering_days,
            "trimmed_timeline_days": tl_trimmed.estimated_calendar_days_mvp_trimmed,
            "total_person_days": tl_trimmed.total_person_days,
            "required_developers": out.required_developers,
            "dependencies": out.engineering_dependencies,
            "risks": out.security_and_technical_risks,
            "assumptions": out.assumptions,
            "proposed_tasks": out.proposed_tasks,
        }


class CFOAgent(BaseAgent):
    role_slug = "cfo"
    display_name = "CFO / VP of Finance"
    department = "Finance & Capital Allocation"
    is_mvp_core = True
    prompt_version = "v1.2"
    allowed_tools = ["budget_calculator", "knowledge_retrieval"]
    retrieval_scopes = ["general", "role", "startup"]
    responsibilities = [
        "Startup budget governance & cost breakdown",
        "Runway estimation & burn rate optimization",
        "Pricing model & unit economics validation",
        "Cross-departmental capital allocation & overrun prevention",
    ]
    output_schema = CFOAgentOutput

    def get_system_prompt(self, startup: Startup) -> str:
        return (
            f"You are the CFO of {startup.name}. You enforce strict capital discipline across a total budget "
            f"of {format_currency(startup.budget, startup.currency)} over a {startup.launch_deadline_days}-day launch horizon. "
            f"Always use deterministic arithmetic via the budget_calculator tool."
        )

    def build_structured_output(
        self,
        startup: Startup,
        subtask_prompt: str,
        citations: List[SourceCitation],
        memories_context: List[Dict[str, Any]],
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        # Unconstrained combined departmental asks exceed total budget by ~14% (e.g. ₹5,70,000 vs ₹5,00,000)
        eng_ask = round(startup.budget * 0.45, 2)
        infra_ask = round(startup.budget * 0.12, 2)
        mkt_ask = round(startup.budget * 0.42, 2)
        ops_ask = round(startup.budget * 0.15, 2)

        expense_items = [
            BudgetExpenseItem(
                name="Core Engineering & Product Development Stipends/Tooling",
                category="engineering",
                amount=eng_ask,
                is_recurring_monthly=False,
                months=1,
            ),
            BudgetExpenseItem(
                name="Cloud Hosting, Managed PostgreSQL, LLM APIs & Security",
                category="infrastructure",
                amount=round(infra_ask / 3.0, 2),
                is_recurring_monthly=True,
                months=3,
            ),
            BudgetExpenseItem(
                name="Pre-Launch Paid Acquisition, Influencer & Launch Campaigns",
                category="marketing",
                amount=mkt_ask,
                is_recurring_monthly=False,
                months=1,
            ),
            BudgetExpenseItem(
                name="Legal Incorporation, Compliance, Payment Gateway & Contingency",
                category="legal_ops",
                amount=ops_ask,
                is_recurring_monthly=False,
                months=1,
            ),
        ]

        b_req = BudgetCalculationRequest(
            total_budget=startup.budget,
            currency=startup.currency,
            expense_items=expense_items,
            compare_lean_scenario=True,
        )
        b_res = calculate_budget(b_req)

        lean_mkt = round(startup.budget * 0.19, 2)
        lean_eng = round(startup.budget * 0.45, 2)
        lean_infra = round(startup.budget * 0.11, 2)
        lean_ops = round(startup.budget * 0.15, 2)
        lean_reserve = round(
            startup.budget - (lean_mkt + lean_eng + lean_infra + lean_ops), 2
        )

        today = date.today()
        output_dict = {
            "agent_role": "cfo",
            "executive_summary": (
                f"Deterministic budget audit shows that unconstrained departmental demands total "
                f"{b_res.formatted_proposed_spend}, which exceeds our available capital of "
                f"{b_res.formatted_total_budget} by {b_res.formatted_overrun_amount}. "
                f"To launch safely within {startup.launch_deadline_days} days without exhausting runway, "
                f"we must cap pre-launch marketing at {format_currency(lean_mkt, startup.currency)}, "
                f"allocate {format_currency(lean_eng + lean_infra, startup.currency)} to Engineering + Cloud Infrastructure, "
                f"and lock {format_currency(lean_reserve, startup.currency)} (10%) as an unallocated contingency reserve."
            ),
            "financial_verdict": (
                "within_budget"
                if b_res.is_within_budget
                else "over_budget_requires_reallocation"
            ),
            "budget_table": [
                {
                    "category": "Engineering & Development",
                    "initial_ask": eng_ask,
                    "recommended_allocation": lean_eng,
                    "formatted_recommended": format_currency(lean_eng, startup.currency),
                    "notes": "Protected core allocation for 2 developers & essential tooling.",
                },
                {
                    "category": "Cloud & AI Infrastructure",
                    "initial_ask": infra_ask,
                    "recommended_allocation": lean_infra,
                    "formatted_recommended": format_currency(lean_infra, startup.currency),
                    "notes": "Managed PostgreSQL + pgvector starter tier + bounded API usage.",
                },
                {
                    "category": "Marketing & Customer Acquisition",
                    "initial_ask": mkt_ask,
                    "recommended_allocation": lean_mkt,
                    "formatted_recommended": format_currency(lean_mkt, startup.currency),
                    "notes": "Reduced by 55%; shift from paid ads to founder-led organic & beta waitlist.",
                },
                {
                    "category": "Legal, Compliance & Operations",
                    "initial_ask": ops_ask,
                    "recommended_allocation": lean_ops,
                    "formatted_recommended": format_currency(lean_ops, startup.currency),
                    "notes": "Gateway setup, terms of service, and accounting compliance.",
                },
                {
                    "category": "Contingency Reserve (10%)",
                    "initial_ask": 0.0,
                    "recommended_allocation": lean_reserve,
                    "formatted_recommended": format_currency(lean_reserve, startup.currency),
                    "notes": "Mandatory buffer for launch overrun or post-launch hotfixes.",
                },
            ],
            "total_estimated_spend": b_res.total_proposed_spend,
            "remaining_budget": b_res.remaining_budget,
            "budget_overrun": b_res.overrun_amount,
            "monthly_burn_estimate": b_res.monthly_burn_rate,
            "runway_months_estimate": b_res.estimated_runway_months,
            "cost_scenarios": b_res.scenarios,
            "pricing_recommendations": [
                {
                    "tier": "Starter Self-Serve",
                    "price": format_currency(2499 if startup.currency == "INR" else 29, startup.currency) + "/month",
                    "target_segment": "Early solopreneurs & indie founders",
                    "gross_margin_target": "82%",
                },
                {
                    "tier": "Growth Pro",
                    "price": format_currency(6999 if startup.currency == "INR" else 79, startup.currency) + "/month",
                    "target_segment": "Seed-stage startups & small teams",
                    "gross_margin_target": "86%",
                },
            ],
            "spending_guardrails": [
                f"Hard cap on pre-launch paid marketing at {format_currency(lean_mkt, startup.currency)} until MVP activation rate exceeds 25%.",
                f"Maintain a minimum {format_currency(lean_reserve, startup.currency)} contingency reserve through Day {startup.launch_deadline_days}.",
                "Require founder approval before committing to any annual SaaS vendor contracts.",
            ],
            "financial_assumptions": b_res.assumptions,
            "financial_risks": b_res.warnings,
            "proposed_tasks": [
                {
                    "title": "Enforce Departmental Budget Caps & 10% Contingency Lock",
                    "description": f"Configure cost alerts and lock {format_currency(lean_reserve, startup.currency)} in contingency reserve.",
                    "owner_role": "cfo",
                    "due_date": (today + timedelta(days=7)).isoformat(),
                    "estimated_days": 4,
                    "priority": "critical",
                },
                {
                    "title": "Configure Early-Adopter Pricing Tiers & Checkout Billing",
                    "description": "Set up Starter and Growth subscription plans to generate day-1 launch revenue.",
                    "owner_role": "cfo",
                    "due_date": (today + timedelta(days=55)).isoformat(),
                    "estimated_days": 6,
                    "priority": "high",
                },
            ],
            "citations": [c.model_dump() for c in citations],
        }

        memory_notes = [
            f"Shared Memory ({m.get('type')}): {m.get('title')} — {m.get('content')}"
            for m in memories_context
            if m.get("type") in ("approved_decision", "founder_preference")
        ][:2]
        output_dict["financial_assumptions"] = list(output_dict["financial_assumptions"]) + memory_notes

        tool_records = [
            {
                "tool_name": "budget_calculator",
                "inputs": b_req.model_dump(),
                "outputs": b_res.model_dump(),
                "status": "success",
            }
        ]
        return output_dict, tool_records

    def normalize_output(self, validated_output: BaseModel, startup: Startup) -> Dict[str, Any]:
        out: CFOAgentOutput = validated_output  # type: ignore
        return {
            "agent_role": "cfo",
            "verdict": out.financial_verdict,
            "summary": out.executive_summary,
            "proposed_cost": out.total_estimated_spend,
            "recommended_capped_cost": round(startup.budget * 0.90, 2),
            "budget_overrun": out.budget_overrun,
            "proposed_timeline_days": startup.launch_deadline_days,
            "dependencies": [
                "CMO must reduce paid campaign spend by 55% during pre-launch.",
                "CTO must keep infrastructure on starter managed tiers until revenue launch.",
            ],
            "risks": out.financial_risks,
            "assumptions": out.financial_assumptions,
            "proposed_tasks": out.proposed_tasks,
        }


class ProductManagerAgent(BaseAgent):
    role_slug = "pm"
    display_name = "VP of Product / Product Manager"
    department = "Product Strategy & Scope"
    is_mvp_core = True
    prompt_version = "v1.2"
    allowed_tools = ["timeline_estimator", "knowledge_retrieval"]
    retrieval_scopes = ["general", "role", "startup"]
    responsibilities = [
        "Customer problem validation & persona alignment",
        "MVP definition & ruthless feature prioritization (MoSCoW / RICE)",
        "User stories & testable acceptance criteria",
        "Scope reduction to guarantee deadline adherence",
    ]
    output_schema = ProductManagerAgentOutput

    def get_system_prompt(self, startup: Startup) -> str:
        return (
            f"You are the Product Manager of {startup.name}. Your job is to protect customer value while "
            f"ruthlessly trimming scope so {startup.team_size} developer(s) can ship a high-signal MVP within "
            f"{startup.launch_deadline_days} days."
        )

    def build_structured_output(
        self,
        startup: Startup,
        subtask_prompt: str,
        citations: List[SourceCitation],
        memories_context: List[Dict[str, Any]],
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        raw_scope = startup.mvp_scope or [
            "Guided onboarding & problem profiling",
            "Core workflow execution & automated recommendations",
            "Decision approval gate & task tracker",
            "Advanced multi-region analytics & custom BI builder",
            "Native iOS/Android mobile app",
        ]
        must_haves = raw_scope[:3] if len(raw_scope) >= 3 else raw_scope
        deferred = (
            raw_scope[3:]
            if len(raw_scope) > 3
            else [
                "Custom enterprise SSO & SAML directory sync",
                "Native mobile companion applications (iOS/Android)",
                "White-label agency portal & custom report builder",
            ]
        )

        trimmed_days = max(30, int(startup.launch_deadline_days * 0.85))
        today = date.today()

        output_dict = {
            "agent_role": "pm",
            "executive_summary": (
                f"To hit the {startup.launch_deadline_days}-day launch target with {startup.team_size} developer(s), "
                f"we must enforce a strict P0 MVP cut: ship the {len(must_haves)} core value-delivery workflows by Day {trimmed_days} "
                f"and explicitly defer {len(deferred)} secondary expansion features to Post-Launch v1.1."
            ),
            "scope_verdict": "over_scoped_needs_trimming",
            "customer_problem_validation": (
                f"Target users ({startup.target_users}) urgently need {startup.problem_statement[:180]}. "
                f"Early adopters judge the MVP by time-to-first-value (<10 minutes), not secondary reporting bells and whistles."
            ),
            "mvp_must_have_features": [
                {
                    "feature": item,
                    "priority": "P0 — Must Have",
                    "rice_score": 92 - (idx * 6),
                    "rationale": "Directly solves core user pain point and validates willingness to pay.",
                }
                for idx, item in enumerate(must_haves)
            ],
            "deferred_post_mvp_features": [
                {
                    "feature": item,
                    "priority": "P2 — Defer to v1.1 (Post-Day 90)",
                    "days_saved": 12 + (idx * 5),
                    "rationale": "High engineering effort with low impact on initial cohort activation.",
                }
                for idx, item in enumerate(deferred)
            ],
            "user_stories_with_acceptance": [
                {
                    "id": "US-01",
                    "story": f"As a {startup.target_users}, I can complete onboarding and configure my workspace in under 5 minutes.",
                    "acceptance_criteria": [
                        "All required profile constraints are validated and persisted to PostgreSQL.",
                        "Empty states guide the user to their first core action immediately.",
                    ],
                },
                {
                    "id": "US-02",
                    "story": "As a user, I can execute the core product workflow and receive traceable, source-backed outputs.",
                    "acceptance_criteria": [
                        "End-to-end workflow completes reliably with clear status feedback.",
                        "All generated action items persist across page refreshes.",
                    ],
                },
            ],
            "product_milestones": [
                {"milestone": "M1: P0 PRD & Wireframe Freeze", "target_day": 7},
                {"milestone": "M2: Internal Alpha (Core Loop Functional)", "target_day": 45},
                {"milestone": "M3: Closed Beta Cohort (25 Design Partners)", "target_day": 68},
                {"milestone": f"M4: Public MVP Launch", "target_day": startup.launch_deadline_days},
            ],
            "estimated_mvp_build_days": trimmed_days,
            "product_risks": [
                "Scope creep during weeks 4–8 if founder or marketing adds unplanned features mid-sprint.",
                "Insufficient beta feedback window if closed beta slips past Day 70.",
            ],
            "assumptions": [
                "Design partner beta users are comfortable with a responsive web app rather than a native mobile app.",
                "Manual concierge support can substitute for automated self-serve billing edge cases during the first 30 days.",
            ],
            "proposed_tasks": [
                {
                    "title": "Lock P0 MVP Scope & Freeze Deferred v1.1 Backlog",
                    "description": "Publish signed-off P0 acceptance criteria and move P2 features to post-launch backlog.",
                    "owner_role": "pm",
                    "due_date": (today + timedelta(days=7)).isoformat(),
                    "estimated_days": 5,
                    "priority": "critical",
                },
                {
                    "title": "Onboard 25 Closed-Beta Design Partners for Day-68 Usability Testing",
                    "description": "Conduct structured onboarding sessions and measure time-to-first-value.",
                    "owner_role": "pm",
                    "due_date": (today + timedelta(days=min(68, startup.launch_deadline_days - 15))).isoformat(),
                    "estimated_days": 10,
                    "priority": "high",
                },
            ],
            "citations": [c.model_dump() for c in citations],
        }
        memory_notes = [
            f"Shared Memory ({m.get('type')}): {m.get('title')} — {m.get('content')}"
            for m in memories_context
            if m.get("type") in ("approved_decision", "founder_preference")
        ][:2]
        output_dict["assumptions"] = list(output_dict["assumptions"]) + memory_notes
        return output_dict, []

    def normalize_output(self, validated_output: BaseModel, startup: Startup) -> Dict[str, Any]:
        out: ProductManagerAgentOutput = validated_output  # type: ignore
        return {
            "agent_role": "pm",
            "verdict": out.scope_verdict,
            "summary": out.executive_summary,
            "proposed_cost": 0.0,
            "proposed_timeline_days": out.estimated_mvp_build_days,
            "dependencies": [
                "CTO must commit to Day-68 Closed Beta build freeze.",
                "CMO must recruit 25 design partners aligned with P0 scope rather than deferred P2 features.",
            ],
            "risks": out.product_risks,
            "assumptions": out.assumptions,
            "proposed_tasks": out.proposed_tasks,
        }


class CMOAgent(BaseAgent):
    role_slug = "cmo"
    display_name = "CMO / VP of Marketing & Growth"
    department = "Marketing, Positioning & GTM"
    is_mvp_core = True
    prompt_version = "v1.2"
    allowed_tools = ["budget_calculator", "knowledge_retrieval"]
    retrieval_scopes = ["general", "role", "startup"]
    responsibilities = [
        "Market positioning & messaging architecture",
        "Customer acquisition channels & launch campaigns",
        "Pre-launch waitlist & beta cohort recruitment",
        "Growth experiments & conversion funnel metrics",
    ]
    output_schema = CMOAgentOutput

    def get_system_prompt(self, startup: Startup) -> str:
        return (
            f"You are the CMO of {startup.name}. You design positioning, launch campaigns, customer acquisition "
            f"channels, and growth experiments to acquire target users ({startup.target_users}) within the "
            f"{startup.launch_deadline_days}-day launch window."
        )

    def build_structured_output(
        self,
        startup: Startup,
        subtask_prompt: str,
        citations: List[SourceCitation],
        memories_context: List[Dict[str, Any]],
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        initial_mkt_budget = round(startup.budget * 0.42, 2)
        lean_mkt_budget = round(startup.budget * 0.19, 2)
        pre_launch_lead_days = 21
        today = date.today()

        output_dict = {
            "agent_role": "cmo",
            "executive_summary": (
                f"To generate strong Day-{startup.launch_deadline_days} launch traction for {startup.name}, "
                f"Marketing proposes a 3-wave GTM strategy requiring a {pre_launch_lead_days}-day pre-launch asset "
                f"and beta freeze (by Day {max(30, startup.launch_deadline_days - pre_launch_lead_days)}). "
                f"Our initial multi-channel campaign plan requests {format_currency(initial_mkt_budget, startup.currency)}, "
                f"though if CFO enforces capital constraints, we can pivot to a Lean Organic + Community GTM at "
                f"{format_currency(lean_mkt_budget, startup.currency)}."
            ),
            "gtm_verdict": "requires_product_freeze_lead_time",
            "positioning_statement": (
                f"For {startup.target_users} struggling with {startup.problem_statement[:120]}, "
                f"{startup.name} is the {startup.target_market} platform that delivers measurable outcomes in days rather than months."
            ),
            "messaging_pillars": [
                "Speed to Value: Go from onboarding to actionable execution in under 10 minutes.",
                "Built for Lean Teams: Enterprise-grade reliability without enterprise bloat.",
                "Transparent ROI: Measurable time and budget savings from week one.",
            ],
            "acquisition_channels": [
                {
                    "channel": "Founder-Led LinkedIn & X (Twitter) Build-in-Public Content",
                    "estimated_cac": format_currency(450 if startup.currency == "INR" else 8, startup.currency),
                    "budget_share": "25%",
                    "expected_conversions": "40% of initial beta signups",
                },
                {
                    "channel": "Product Hunt, IndieHackers & Niche Founder Communities",
                    "estimated_cac": format_currency(300 if startup.currency == "INR" else 5, startup.currency),
                    "budget_share": "20%",
                    "expected_conversions": "35% of launch week traffic",
                },
                {
                    "channel": "Targeted Search & Retargeting Ads (Subject to CFO Approval)",
                    "estimated_cac": format_currency(2200 if startup.currency == "INR" else 35, startup.currency),
                    "budget_share": "55%",
                    "expected_conversions": "25% of paid trial signups",
                },
            ],
            "campaign_plan": [
                {
                    "wave": "Wave 1 (Days 1–35): Problem Awareness & Waitlist Landing Page",
                    "goal": "Capture 300 qualified waitlist leads and validate messaging hooks.",
                },
                {
                    "wave": "Wave 2 (Days 36–69): Closed Beta Case Studies & Demo Video Production",
                    "goal": "Onboard 25 design partners and record 3 verified customer proof points.",
                },
                {
                    "wave": f"Wave 3 (Days 70–{startup.launch_deadline_days}): Public Launch & Community Blitz",
                    "goal": "Execute coordinated Product Hunt + community launch to convert waitlist to paid tiers.",
                },
            ],
            "growth_experiments": [
                {
                    "experiment": "Interactive ROI / Readiness Assessment Magnet",
                    "hypothesis": "Offering an instant readiness score on the landing page will lift visitor-to-signup conversion from 4% to 11%.",
                    "metric": "Landing page signup conversion rate",
                },
                {
                    "experiment": "Founder Concierge Onboarding Call for First 50 Signups",
                    "hypothesis": "15-minute guided setup calls will increase Day-7 retention above 65%.",
                    "metric": "7-day workspace activation rate",
                },
            ],
            "launch_checklist": [
                "High-converting waitlist & pricing landing page live by Day 14.",
                "Interactive product demo video recorded from stable staging build by Day 69.",
                "25 beta design partner testimonials and onboarding sequence ready by Day 78.",
                "Launch day community assets, email sequences, and analytics tracking verified by Day 85.",
            ],
            "estimated_marketing_budget": initial_mkt_budget,
            "required_pre_launch_lead_days": pre_launch_lead_days,
            "marketing_risks": [
                f"Initial campaign budget ({format_currency(initial_mkt_budget, startup.currency)}) conflicts with CFO's {format_currency(lean_mkt_budget, startup.currency)} cap if paid ads are not trimmed.",
                f"Requires UI/feature freeze {pre_launch_lead_days} days before launch (Day {max(30, startup.launch_deadline_days - pre_launch_lead_days)}) to record accurate launch demos; engineering delays past Day 75 will compress launch traction.",
            ],
            "assumptions": [
                "CTO and PM deliver a stable staging environment with frozen core UI at least 21 days prior to launch.",
                "Founder can dedicate 4 hours/week to founder-led content and beta user interviews.",
            ],
            "proposed_tasks": [
                {
                    "title": "Launch Waitlist Landing Page & Founder Content Engine",
                    "description": "Publish positioning page, lead capture form, and weekly build-in-public updates.",
                    "owner_role": "cmo",
                    "due_date": (today + timedelta(days=14)).isoformat(),
                    "estimated_days": 7,
                    "priority": "high",
                },
                {
                    "title": "Produce Launch Demo Assets & Execute Day-90 Community Launch Blitz",
                    "description": "Record product walkthrough from beta build and run coordinated community launch.",
                    "owner_role": "cmo",
                    "due_date": (today + timedelta(days=max(20, startup.launch_deadline_days - 5))).isoformat(),
                    "estimated_days": 12,
                    "priority": "high",
                },
            ],
            "citations": [c.model_dump() for c in citations],
        }
        memory_notes = [
            f"Shared Memory ({m.get('type')}): {m.get('title')} — {m.get('content')}"
            for m in memories_context
            if m.get("type") in ("approved_decision", "founder_preference")
        ][:2]
        output_dict["assumptions"] = list(output_dict["assumptions"]) + memory_notes
        return output_dict, []

    def normalize_output(self, validated_output: BaseModel, startup: Startup) -> Dict[str, Any]:
        out: CMOAgentOutput = validated_output  # type: ignore
        return {
            "agent_role": "cmo",
            "verdict": out.gtm_verdict,
            "summary": out.executive_summary,
            "proposed_cost": out.estimated_marketing_budget,
            "required_pre_launch_lead_days": out.required_pre_launch_lead_days,
            "proposed_timeline_days": startup.launch_deadline_days,
            "dependencies": [
                f"Requires stable UI/product freeze {out.required_pre_launch_lead_days} days before Day {startup.launch_deadline_days} (by Day {max(30, startup.launch_deadline_days - out.required_pre_launch_lead_days)}).",
                f"Requests {format_currency(out.estimated_marketing_budget, startup.currency)} marketing budget (or pivot to {format_currency(startup.budget * 0.19, startup.currency)} organic plan).",
            ],
            "risks": out.marketing_risks,
            "assumptions": out.assumptions,
            "proposed_tasks": out.proposed_tasks,
        }


class CEOAgent(BaseAgent):
    role_slug = "ceo"
    display_name = "CEO / Chief Strategy Officer"
    department = "Executive Strategy & Alignment"
    is_mvp_core = False
    prompt_version = "v1.0"
    allowed_tools = ["budget_calculator", "timeline_estimator", "knowledge_retrieval"]
    retrieval_scopes = ["general", "role", "startup"]
    responsibilities = [
        "Long-term company vision & competitive moat",
        "Cross-departmental tradeoff arbitration",
        "Investor readiness & milestone governance",
    ]
    output_schema = ExtendedRoleAgentOutput

    def get_system_prompt(self, startup: Startup) -> str:
        return f"You are the Strategic CEO Advisor for {startup.name}, focusing on strategic alignment, moat, and milestone governance."

    def build_structured_output(
        self,
        startup: Startup,
        subtask_prompt: str,
        citations: List[SourceCitation],
        memories_context: List[Dict[str, Any]],
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        today = date.today()
        return (
            {
                "agent_role": "ceo",
                "executive_summary": f"Strategic alignment for {startup.name} requires synchronizing engineering scope, capital preservation, and early design-partner validation within {startup.launch_deadline_days} days.",
                "strategic_verdict": "proceed_with_disciplined_mvp_focus",
                "key_recommendations": [
                    "Focus 100% of execution on proving repeatable activation with the first 25 design partners.",
                    "Preserve at least 10% capital reserve and avoid premature paid acquisition before product-market fit signals.",
                ],
                "action_plan": [
                    {"phase": "Days 1–30", "focus": "Problem-solution validation & core architecture"},
                    {"phase": "Days 31–68", "focus": "Closed beta delivery & design partner iteration"},
                    {"phase": f"Days 69–{startup.launch_deadline_days}", "focus": "Public launch & revenue conversion"},
                ],
                "estimated_budget_impact": round(startup.budget * 0.90, 2),
                "estimated_timeline_days": startup.launch_deadline_days,
                "risks": ["Splitting focus across too many customer segments prior to launch."],
                "assumptions": ["Founder maintains weekly executive review cadence."],
                "proposed_tasks": [
                    {
                        "title": "Establish Weekly North-Star Metric & Milestone Review",
                        "description": "Track design partner activation and burn against the 90-day plan.",
                        "owner_role": "ceo",
                        "due_date": (today + timedelta(days=14)).isoformat(),
                        "estimated_days": 3,
                        "priority": "medium",
                    }
                ],
                "citations": [c.model_dump() for c in citations],
            },
            [],
        )

    def normalize_output(self, validated_output: BaseModel, startup: Startup) -> Dict[str, Any]:
        out: ExtendedRoleAgentOutput = validated_output  # type: ignore
        return {
            "agent_role": "ceo",
            "verdict": out.strategic_verdict,
            "summary": out.executive_summary,
            "proposed_cost": out.estimated_budget_impact,
            "proposed_timeline_days": out.estimated_timeline_days,
            "dependencies": [],
            "risks": out.risks,
            "assumptions": out.assumptions,
            "proposed_tasks": out.proposed_tasks,
        }


class SalesAgent(BaseAgent):
    role_slug = "sales"
    display_name = "VP of Sales & Partnerships"
    department = "Sales & Revenue Pipeline"
    is_mvp_core = False
    prompt_version = "v1.0"
    allowed_tools = ["knowledge_retrieval"]
    retrieval_scopes = ["general", "role", "startup"]
    responsibilities = [
        "Outbound & founder-led sales playbook",
        "Design partner qualification & pilot conversion",
        "Objection handling & pricing negotiation",
    ]
    output_schema = ExtendedRoleAgentOutput

    def get_system_prompt(self, startup: Startup) -> str:
        return f"You are the VP of Sales for {startup.name}, responsible for founder-led sales and design partner conversion."

    def build_structured_output(
        self,
        startup: Startup,
        subtask_prompt: str,
        citations: List[SourceCitation],
        memories_context: List[Dict[str, Any]],
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        today = date.today()
        return (
            {
                "agent_role": "sales",
                "executive_summary": f"Implement a high-touch founder-led sales pipeline targeting 50 qualified prospects in {startup.target_market} to close 15 paying pilot customers by Day {startup.launch_deadline_days}.",
                "strategic_verdict": "founder_led_outbound_ready",
                "key_recommendations": [
                    "Run 20 discovery calls before Day 30 to lock pilot pricing.",
                    "Offer a 60-day paid design-partner charter with direct roadmap input.",
                ],
                "action_plan": [
                    {"step": "Prospect List Building", "target": "100 decision-makers"},
                    {"step": "Discovery & Demo Calls", "target": "30 qualified conversations"},
                    {"step": "Paid Pilot Conversion", "target": "15 charter customers"},
                ],
                "estimated_budget_impact": round(startup.budget * 0.05, 2),
                "estimated_timeline_days": 45,
                "risks": ["Long B2B procurement cycles if targeting enterprise instead of SMBs."],
                "assumptions": ["CRM and outbound sequence managed directly by the founder."],
                "proposed_tasks": [
                    {
                        "title": "Build 100-Account Prospect Pipeline & Outbound Script",
                        "description": "Identify ideal early-adopter accounts and begin discovery outreach.",
                        "owner_role": "sales",
                        "due_date": (today + timedelta(days=21)).isoformat(),
                        "estimated_days": 6,
                        "priority": "medium",
                    }
                ],
                "citations": [c.model_dump() for c in citations],
            },
            [],
        )

    def normalize_output(self, validated_output: BaseModel, startup: Startup) -> Dict[str, Any]:
        out: ExtendedRoleAgentOutput = validated_output  # type: ignore
        return {
            "agent_role": "sales",
            "verdict": out.strategic_verdict,
            "summary": out.executive_summary,
            "proposed_cost": out.estimated_budget_impact,
            "proposed_timeline_days": out.estimated_timeline_days,
            "dependencies": [],
            "risks": out.risks,
            "assumptions": out.assumptions,
            "proposed_tasks": out.proposed_tasks,
        }


class HRAgent(BaseAgent):
    role_slug = "hr"
    display_name = "VP of People & Talent"
    department = "Hiring, Capacity & Culture"
    is_mvp_core = False
    prompt_version = "v1.0"
    allowed_tools = ["budget_calculator", "knowledge_retrieval"]
    retrieval_scopes = ["general", "role", "startup"]
    responsibilities = [
        "Team capacity & workload sustainability",
        "Contractor vs. full-time hiring tradeoffs",
        "Skill gap analysis & onboarding checklists",
    ]
    output_schema = ExtendedRoleAgentOutput

    def get_system_prompt(self, startup: Startup) -> str:
        return f"You are the VP of Talent/HR for {startup.name}, assessing team capacity ({startup.team_size} members) and skill gaps."

    def build_structured_output(
        self,
        startup: Startup,
        subtask_prompt: str,
        citations: List[SourceCitation],
        memories_context: List[Dict[str, Any]],
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        today = date.today()
        return (
            {
                "agent_role": "hr",
                "executive_summary": f"With {startup.team_size} developer(s) and a budget of {format_currency(startup.budget, startup.currency)}, full-time hiring before MVP launch will dangerously compress runway. Use scoped part-time QA/design contractors only if approved by the founder.",
                "strategic_verdict": "freeze_full_time_hiring_pre_launch",
                "key_recommendations": [
                    "Protect the existing 2-developer team from context-switching and burnout via strict sprint boundaries.",
                    "Defer full-time hires until post-launch MRR milestones are met.",
                ],
                "action_plan": [
                    {"step": "Workload Audit", "target": "Cap weekly sprint commitments at 40 productive hours"},
                    {"step": "On-Demand QA Support", "target": "Optional 2-week fractional QA sprint before launch"},
                ],
                "estimated_budget_impact": round(startup.budget * 0.04, 2),
                "estimated_timeline_days": 30,
                "risks": ["Developer burnout if unconstrained scope is forced into 90 days."],
                "assumptions": ["No full-time headcount additions before MVP launch."],
                "proposed_tasks": [
                    {
                        "title": "Define Sprint Capacity Guardrails & Engineering Oncall Rotation",
                        "description": "Ensure sustainable delivery pace for the 2-developer core team.",
                        "owner_role": "hr",
                        "due_date": (today + timedelta(days=12)).isoformat(),
                        "estimated_days": 3,
                        "priority": "low",
                    }
                ],
                "citations": [c.model_dump() for c in citations],
            },
            [],
        )

    def normalize_output(self, validated_output: BaseModel, startup: Startup) -> Dict[str, Any]:
        out: ExtendedRoleAgentOutput = validated_output  # type: ignore
        return {
            "agent_role": "hr",
            "verdict": out.strategic_verdict,
            "summary": out.executive_summary,
            "proposed_cost": out.estimated_budget_impact,
            "proposed_timeline_days": out.estimated_timeline_days,
            "dependencies": [],
            "risks": out.risks,
            "assumptions": out.assumptions,
            "proposed_tasks": out.proposed_tasks,
        }


AGENT_REGISTRY: Dict[str, BaseAgent] = {
    "cto": CTOAgent(),
    "cfo": CFOAgent(),
    "pm": ProductManagerAgent(),
    "cmo": CMOAgent(),
    "ceo": CEOAgent(),
    "sales": SalesAgent(),
    "hr": HRAgent(),
}


def ensure_startup_agent_configs(db, startup: Startup) -> List[AgentConfig]:
    """Seed default AgentConfig rows for a startup if they do not exist yet."""
    existing = db.query(AgentConfig).filter(AgentConfig.startup_id == startup.id).all()
    existing_map = {cfg.role_slug: cfg for cfg in existing}
    created_or_existing: List[AgentConfig] = []

    for slug, agent in AGENT_REGISTRY.items():
        if slug in existing_map:
            created_or_existing.append(existing_map[slug])
            continue
        cfg = AgentConfig(
            organization_id=startup.organization_id,
            startup_id=startup.id,
            role_slug=slug,
            display_name=agent.display_name,
            department=agent.department,
            is_mvp_core=agent.is_mvp_core,
            is_enabled=True,
            system_prompt=agent.get_system_prompt(startup),
            prompt_version=agent.prompt_version,
            model_provider="auto",
            model_name="auto",
            temperature=agent.default_temperature,
            allowed_tools=agent.allowed_tools,
            retrieval_scopes=agent.retrieval_scopes,
            responsibilities=agent.responsibilities,
        )
        db.add(cfg)
        created_or_existing.append(cfg)
    db.flush()
    return created_or_existing
