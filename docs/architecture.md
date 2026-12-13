# FoundStack — System Architecture

## 1. High-Level Architecture Diagram

```mermaid
flowchart TD
    Founder["Founder Browser (Next.js 14 + TypeScript + Tailwind)"]
    API["FastAPI Backend Gateway (Auth, Rate Limit, Request ID, Tenant Guard)"]
    Orch["Central Orchestrator Service"]
    RAG["Scoped RAG Pipeline (Untrusted Evidence Sanitizer + Vector Search)"]
    Tools["Deterministic Tools (Budget Calculator & Timeline Estimator)"]
    Agents["AI Executive Team (CTO, CFO, Product Manager, CMO + CEO, Sales, HR)"]
    Conflict["Explainable Conflict Detection Service"]
    Meeting["Bounded Executive Meeting Engine (Max 3 Rounds, No Forced Consensus)"]
    Gate["Server-Side Decision Approval Gate (Idempotent)"]
    DB[("PostgreSQL + pgvector / Local SQLite Source of Truth")]

    Founder <-->|REST + SSE| API
    API --> Orch
    Orch --> RAG
    Orch --> Agents
    Agents --> Tools
    Agents --> RAG
    Agents --> Conflict
    Conflict -->|Conflicts Detected| Meeting
    Meeting --> Gate
    Gate -->|Approved Only| DB
    Orch --> DB
```

## 2. Core Architectural Principles
1. **Explicit Workflow State Machine:** Every founder request transitions through explicit states (`executing_agents` → `detecting_conflicts` → `in_executive_meeting` → `awaiting_founder_approval` → `completed`).
2. **Deterministic Math over LLM Guessing:** Financial totals, category percentages, runway months, and critical-path calendar durations are computed by `budget_calculator.py` and `timeline_estimator.py`.
3. **Strict Multi-Tenant Isolation:** Every database table carries `organization_id` and `startup_id` foreign keys enforced by `get_authorized_startup` and PostgreSQL Row-Level Security (RLS) policies.
4. **Server-Side Approval Gate:** Execution tasks (`tasks`) and authoritative decision memory (`memories` with `memory_type='approved_decision'`) can only be created when a founder calls `POST /decisions/{id}/approve`.
