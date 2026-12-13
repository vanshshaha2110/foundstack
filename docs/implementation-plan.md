# FoundStack — Phased Implementation Plan

## Overview
This document defines the 10-phase engineering roadmap for **FoundStack**, including dependencies, deliverables, and strict acceptance criteria for each phase.

---

## Phase 1 — Foundation
- **Scope:**
  - Repository inspection and directory structure (`backend/`, `frontend/`, `docs/`).
  - Backend FastAPI configuration, environment variable management, security utilities (password hashing, JWT tokens, request IDs, rate limiting).
  - Database layer with SQLAlchemy 2.0 models covering all 16 core entities + conflict records, Alembic migration configuration, and dual PostgreSQL (`pgvector` + RLS) / local SQLite compatibility.
  - Authentication endpoints (`POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `POST /auth/logout`).
  - Startup & Organization CRUD (`POST /startups`, `GET /startups`, `GET /startups/{id}`, `PATCH /startups/{id}`) with strict tenant isolation.
- **Dependencies:** None.
- **Acceptance Criteria:**
  - Database migrations create all tables cleanly.
  - Users can register, log in, create a startup, and fetch startup details.
  - Cross-tenant requests are blocked with HTTP 403/404.

## Phase 2 — BaseAgent, Provider Abstraction & CTO Agent
- **Scope:**
  - `LLMProvider` abstraction supporting OpenAI, Google Gemini, Anthropic, and the transparent **Deterministic Analytical Engine** fallback when external API keys are unconfigured.
  - `BaseAgent` abstract interface with configurable role, system prompt, prompt version, Pydantic output validation, allowed tools, timeout/retry policies, and retrieval scopes.
  - `CTOAgent` implementation producing validated architecture recommendations, technical roadmaps, security/feasibility risk assessments, and implementation plans.
  - Persistence of `agent_runs` and `audit_logs`.
- **Dependencies:** Phase 1.
- **Acceptance Criteria:**
  - CTO Agent executes against startup context, validates output against Pydantic schema, and persists an `AgentRun` record with trace ID, latency, model/prompt metadata, and status.

## Phase 3 — Knowledge Retrieval (RAG Pipeline)
- **Scope:**
  - Document upload (`POST /knowledge/documents`), validation (file type & size limits), text extraction (`.txt`, `.md`, `.csv`, `.json`, `.pdf`).
  - Deterministic text chunking with overlap and chunk metadata (page/section, character offsets).
  - Embedding generation (external embedding provider or deterministic high-dimensional semantic hashing/TF-IDF vectorization fallback).
  - Vector storage and filtered similarity search enforcing startup ownership, role scope (`general`, `role`, `startup`), and document status (`indexed`).
  - Prompt-injection sanitization treating retrieved chunks strictly as untrusted evidence.
- **Dependencies:** Phase 1, Phase 2.
- **Acceptance Criteria:**
  - Uploaded documents are chunked, embedded, and retrievable with accurate source citations.
  - Queries never leak chunks across tenants or unauthorized scopes.

## Phase 4 — Deterministic Tools (Budget Calculator & Timeline Estimator)
- **Scope:**
  - **Budget Calculator:** Computes total budget, proposed expense items, category breakdowns, remaining budget, budget overruns, burn/runway estimates, scenario comparisons, and currency formatting (`INR`/`₹`, `USD`/`$`, `EUR`/`€`).
  - **Timeline Estimator:** Computes critical path and total duration from tasks/milestones, effort in developer-days, dependencies, available developer capacity, proposed start/end dates, deadline feasibility, and schedule conflict explanations.
- **Dependencies:** Phase 1.
- **Acceptance Criteria:**
  - Deterministic unit and integration tests verify exact arithmetic, overrun detection, dependency validation, and invalid input handling.

## Phase 5 — Additional MVP & Extended Agents
- **Scope:**
  - **CFO Agent:** Uses `BudgetCalculator` for deterministic cost breakdowns, runway estimates, pricing scenarios, and budget allocation.
  - **Product Manager Agent:** Defines customer problems, MVP feature prioritization, scope reductions, user stories, and product milestones.
  - **CMO Agent:** Defines positioning, customer acquisition channels, launch plan, messaging, and growth experiments.
  - **Extended Agents (CEO / Strategy, Sales, HR / Talent):** Role-specific schemas and prompts for post-MVP extensibility.
- **Dependencies:** Phase 2, Phase 3, Phase 4.
- **Acceptance Criteria:**
  - Each agent has a distinct prompt, tool allowlist, and output schema, producing role-specific structured recommendations.

## Phase 6 — Central Orchestrator & Conflict Detection
- **Scope:**
  - Intent and complexity classifier: routes simple single-domain questions to a single relevant agent, and complex cross-functional requests (e.g., "Can we launch the MVP in 90 days?") to CTO, CFO, Product, and CMO.
  - Parallel/bounded execution of selected agents, normalization of outputs, and execution trace logging.
  - **Conflict Detection Service:** Deterministic + semantic rule checks detecting budget overruns (`proposed_cost >startup.budget`), timeline overruns (`estimated_days > launch_deadline_days`), scope vs. developer capacity mismatches, and marketing pre-launch dependency conflicts.
- **Dependencies:** Phase 4, Phase 5.
- **Acceptance Criteria:**
  - Simple requests invoke only 1 agent.
  - Cross-functional requests invoke relevant agents, normalize outputs, and persist structured conflict records with severity, evidence, and proposed resolution.

## Phase 7 — Executive Meeting Engine
- **Scope:**
  - Trigger evaluation (material conflict, cross-functional dependency, high-impact decision, or explicit founder request).
  - Participant selection and agenda generation.
  - Multi-round bounded discussion workflow:
    - Round 1: Initial structured positions with evidence and tool outputs.
    - Round 2: Cross-functional objections and counterarguments addressing detected conflicts.
    - Round 3: Bounded revisions (e.g., PM trimming non-essential MVP features, CTO phasing architecture, CFO reallocating contingency, CMO shifting paid spend to organic launch).
    - Synthesis: Consensus points, unresolved dissent, final recommendation, and automatic creation of an `awaiting_approval` Decision record.
- **Dependencies:** Phase 6.
- **Acceptance Criteria:**
  - Meetings enforce participant and round limits, persist every `MeetingEvent` chronologically, never force fake consensus, and link to a persistent Decision.

## Phase 8 — Decision Center, Approval Gates, Tasks & Organizational Memory
- **Scope:**
  - Decision management (`GET /decisions`, `GET /decisions/{id}`, `POST /decisions/{id}/approve`, `POST /decisions/{id}/reject`, `POST /decisions/{id}/request-revision`).
  - Server-side idempotency enforcement on approval so retried requests never duplicate tasks.
  - Automatic conversion of approved decision action items into persisted `Task` records.
  - Full Task CRUD (`GET /tasks`, `POST /tasks`, `PATCH /tasks/{id}`) with filtering, sorting, search, and overdue detection.
  - Organizational Memory service storing approved decisions, startup facts, founder preferences, and meeting outcomes with supersession tracking.
- **Dependencies:** Phase 7.
- **Acceptance Criteria:**
  - Unapproved decisions cannot generate decision tasks.
  - Approving a decision idempotently creates tasks and records an authoritative `approved_decision` memory and audit log entry.

## Phase 9 — Full Founder UI Experience (Next.js 14+ App)
- **Scope:**
  - All 14 screens built with a cohesive dark navy/charcoal (`#0B0F19`, `#111827`) and indigo/violet (`#6366F1`, `#8B5CF6`) design system:
    1. Landing Page
    2. Login & Registration
    3. Startup Onboarding Wizard
    4. Founder Dashboard
    5. AI Executive Team
    6. Workspace & Request Interface (plus interactive Budget & Timeline calculators)
    7. Live Executive Meeting Room
    8. Decision Center
    9. Knowledge Base & RAG Inspector
    10. Organizational Memory Explorer
    11. Tasks & Execution Board
    12. Audit Logs & Activity History
    13. Evaluation & Benchmark Dashboard
    14. Settings, Profile & Startup Configuration
- **Dependencies:** Phases 1–8.
- **Acceptance Criteria:**
  - Every UI screen connects to real FastAPI endpoints, handles loading/empty/error states gracefully, and persists changes across browser refreshes.

## Phase 10 — Evaluation Framework, Demo Seed, Testing & Documentation
- **Scope:**
  - 60-scenario startup benchmark dataset comparing Config A (Single General-Purpose LLM), Config B (Independent Specialized Agents without Meeting), and Config C (FoundStack Full Orchestration + Executive Meeting).
  - Reproducible Aditya Demo seed and automated end-to-end verification test (`Can we launch the MVP in 90 days?` with ₹5,00,000 budget, 90-day deadline, 2 developers).
  - Comprehensive Pytest suite covering all 21 required test areas.
  - Complete documentation suite (`README.md` + 9 `docs/*.md` files + `.env.example` + `docker-compose.yml`).
- **Dependencies:** Phases 1–9.
- **Acceptance Criteria:**
  - All backend and end-to-end workflow tests pass.
  - All documentation files are complete and accurate.
