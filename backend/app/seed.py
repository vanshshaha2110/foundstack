from datetime import date, timedelta
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.core.security import hash_password, create_access_token
from app.models.entities import (
    Organization,
    User,
    Startup,
    StartupMember,
    Document,
)
from app.agents.executive_agents import ensure_startup_agent_configs
from app.services.memory_service import seed_startup_profile_memories
from app.services.rag_service import ingest_document
from app.services.orchestrator import execute_founder_request
from app.services.evaluation_service import execute_evaluation_benchmark
from app.services.audit_service import record_audit_event

ADITYA_EMAIL = "aditya@foundstack.demo"
ADITYA_PASSWORD = "AdityaFounder!2026"
ADITYA_STARTUP_NAME = "KisanFlow Ledger (Demo Startup — Aditya)"


def seed_aditya_demo(
    db: Session,
    run_initial_workflow: bool = True,
    run_benchmark: bool = True,
    reset: bool = False,
) -> Dict[str, Any]:
    """
    Reproducible demonstration seed for sample founder Aditya (Section 21):
    - Budget: ₹5,00,000 (INR)
    - Launch deadline: 90 days
    - Team capacity: 2 developers
    - Explicitly labeled as demo data (`is_demo=True`).
    - Never overwrites non-demo production data.
    """
    user = db.query(User).filter(User.email == ADITYA_EMAIL).first()
    if not user:
        org = Organization(
            name="Aditya's Venture Studio (Demo)",
            slug="aditya-venture-studio-demo",
            plan_tier="founder_pro",
        )
        db.add(org)
        db.flush()

        user = User(
            organization_id=org.id,
            email=ADITYA_EMAIL,
            full_name="Aditya Sharma",
            password_hash=hash_password(ADITYA_PASSWORD),
            role="founder",
            is_active=True,
        )
        db.add(user)
        db.flush()
    else:
        org = db.query(Organization).filter(Organization.id == user.organization_id).first()

    startup = (
        db.query(Startup)
        .filter(
            Startup.organization_id == user.organization_id,
            Startup.is_demo.is_(True),
        )
        .first()
    )

    if reset and startup:
        from app.models.entities import ConflictRecord, FounderRequest, AuditLog

        db.query(ConflictRecord).filter(ConflictRecord.startup_id == startup.id).delete()
        db.query(FounderRequest).filter(FounderRequest.startup_id == startup.id).delete()
        db.query(AuditLog).filter(AuditLog.startup_id == startup.id).delete()
        db.delete(startup)
        db.commit()
        startup = None

    if not startup:
        startup = Startup(
            organization_id=user.organization_id,
            created_by_user_id=user.id,
            name=ADITYA_STARTUP_NAME,
            tagline="Automated GST Invoicing, Agri-Merchant Credit Ledger & WhatsApp Reconciliation",
            problem_statement=(
                "Small Indian B2B merchants and regional agri-traders lose 8–12 hours/week reconciling "
                "manual WhatsApp orders, GST e-invoices, and overdue receivables across fragmented spreadsheets."
            ),
            business_idea=(
                "A lightweight multi-tenant SaaS platform that converts merchant order messages into GST-compliant "
                "invoices, tracks credit limits, automates UPI payment reminders, and provides real-time cashflow visibility."
            ),
            target_users="Small & mid-sized Indian B2B wholesalers, distributors, and D2C suppliers (5–50 employees)",
            target_market="India B2B FinTech & SMB SaaS",
            current_stage="mvp_build",
            budget=500000.0,
            remaining_budget=500000.0,
            currency="INR",
            launch_deadline_days=90,
            launch_deadline_date=(date.today() + timedelta(days=90)).isoformat(),
            team_size=2,
            available_skills=[
                "Full-Stack TypeScript / Next.js",
                "Python / FastAPI / PostgreSQL",
                "Payment Gateway & GST API Integration",
            ],
            business_goals=[
                "Launch production-ready MVP within 90 days without exceeding ₹5,00,000 total capital",
                "Onboard 25 closed-beta design partner merchants by Day 68",
                "Convert 15 paying merchants to the ₹2,499/month Starter plan within 30 days of launch",
            ],
            mvp_scope=[
                "Multi-tenant merchant onboarding, RBAC & GSTIN verification",
                "Automated GST invoice ledger & UPI payment reconciliation workflow",
                "Merchant cashflow dashboard & overdue reminder automation",
                "Advanced multi-warehouse ERP sync & custom BI report builder (P2 candidate)",
                "Native iOS/Android offline mobile app & enterprise SAML SSO (P2 candidate)",
            ],
            constraints_and_risks=[
                "Strict capital ceiling of ₹5,00,000 INR with no pre-launch institutional funding",
                "Fixed 90-day launch window before peak festival procurement season",
                "Engineering capacity strictly bounded to 2 full-stack developers",
                "Marketing requires a stable staging UI freeze 21 days before launch for demo assets",
            ],
            is_demo=True,
        )
        db.add(startup)
        db.flush()

        db.add(
            StartupMember(
                organization_id=user.organization_id,
                startup_id=startup.id,
                user_id=user.id,
                member_role="owner",
            )
        )
        db.flush()

        ensure_startup_agent_configs(db, startup)
        seed_startup_profile_memories(db, startup, user_id=user.id)

        # Seed realistic startup & role documents into the Knowledge Base
        doc1_content = (
            "KisanFlow Ledger — Technical & Security Architecture Specification (Demo Evidence)\n\n"
            "1. Engineering Capacity & Velocity:\n"
            "The core engineering team consists of 2 full-stack developers (Aditya + 1 founding engineer). "
            "At 5 productive days/week and 80% sprint focus factor, effective team delivery velocity is ~1.10 person-days per calendar day. "
            "Building the entire 5-module wishlist (including Multi-Warehouse ERP Sync and Native iOS/Android Apps) requires 114 person-days "
            "(~115 calendar days), which breaches the 90-day deadline by 25 days.\n\n"
            "2. P0 Core MVP Path:\n"
            "Scoping strictly to the 3 P0 modules (Merchant Onboarding/Auth, GST Invoice & UPI Ledger, Cashflow Dashboard) requires 80 person-days "
            "(~78 calendar days), allowing a Day-65 staging UI freeze and 12 days of QA buffer before Day 90."
        ).encode("utf-8")

        doc2_content = (
            "KisanFlow Ledger — Financial & Go-To-Market Charter (Demo Evidence)\n\n"
            "1. Capital Constraints:\n"
            "Total available capital is ₹5,00,000 INR. Unconstrained departmental asks total ₹5,70,000 "
            "(₹2,85,000 Engineering & Cloud + ₹2,10,000 Paid Marketing Campaign + ₹75,000 Legal/Ops), creating a ₹70,000 budget deficit.\n\n"
            "2. Recommended Capital Guardrails:\n"
            "CFO policy requires reserving at least 10% (₹50,000 INR) as an unallocated contingency buffer, capping pre-launch marketing "
            "at ₹95,000 INR via founder-led LinkedIn/WhatsApp community distribution, and allocating ₹2,80,000 INR to Engineering + Cloud Infrastructure."
        ).encode("utf-8")

        ingest_document(
            db=db,
            organization_id=user.organization_id,
            startup_id=startup.id,
            user_id=user.id,
            filename="aditya_technical_capacity_spec.md",
            content_type="text/markdown",
            raw_bytes=doc1_content,
            knowledge_scope="startup",
            allowed_roles=["cto", "pm", "cfo", "cmo"],
        )
        ingest_document(
            db=db,
            organization_id=user.organization_id,
            startup_id=startup.id,
            user_id=user.id,
            filename="aditya_financial_gtm_charter.md",
            content_type="text/markdown",
            raw_bytes=doc2_content,
            knowledge_scope="general",
            allowed_roles=[],
        )

        record_audit_event(
            db=db,
            organization_id=user.organization_id,
            startup_id=startup.id,
            user_id=user.id,
            event_type="demo.aditya.seeded",
            entity_type="startup",
            entity_id=startup.id,
            actor_type="system",
            summary="Seeded Aditya demonstration startup (Budget ₹5,00,000, Deadline 90 days, Team 2 developers) and 2 knowledge documents.",
        )
        db.commit()

    workflow_result: Optional[Dict[str, Any]] = None
    if run_initial_workflow:
        from app.models.entities import FounderRequest

        existing_req = (
            db.query(FounderRequest)
            .filter(FounderRequest.startup_id == startup.id)
            .order_by(FounderRequest.created_at.desc())
            .first()
        )
        if not existing_req:
            workflow_result = execute_founder_request(
                db=db,
                startup=startup,
                prompt="Can we launch the MVP in 90 days?",
                user_id=user.id,
                force_meeting=True,
            )
        else:
            workflow_result = {
                "request_id": existing_req.id,
                "prompt": existing_req.prompt,
                "meeting_id": existing_req.meeting_id,
                "decision_id": existing_req.decision_id,
                "workflow_state": existing_req.workflow_state,
            }

    if run_benchmark:
        from app.models.entities import EvaluationRun

        existing_eval = (
            db.query(EvaluationRun)
            .filter(EvaluationRun.organization_id == user.organization_id)
            .first()
        )
        if not existing_eval:
            execute_evaluation_benchmark(
                db=db,
                organization_id=user.organization_id,
                startup_id=startup.id,
                user_id=user.id,
                scenario_limit=60,
            )

    token = create_access_token(
        subject=user.id,
        organization_id=user.organization_id,
        email=user.email,
    )

    return {
        "demo_user": {
            "id": user.id,
            "email": user.email,
            "password": ADITYA_PASSWORD,
            "full_name": user.full_name,
            "organization_id": user.organization_id,
            "organization_name": org.name if org else "Aditya's Venture Studio (Demo)",
        },
        "access_token": token,
        "startup_id": startup.id,
        "startup_name": startup.name,
        "workflow": workflow_result,
    }
