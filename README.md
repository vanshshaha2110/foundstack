# FoundStack — Multi-Agent AI SaaS Platform for Solopreneurs

> **Tagline:** *"Build a Company Before You Build a Team."*
> **Category:** Multi-Agent AI Executive Orchestration & Decision Governance SaaS Platform

---

## 1. Product Overview

**FoundStack** provides solopreneurs and early-stage startup founders with a coordinated virtual AI executive team across **CTO (Technology)**, **CFO (Finance)**, **Product Manager (Product)**, and **CMO (Marketing)**—plus extensible **CEO (Strategy)**, **Sales**, and **HR (Talent)** advisors.

Unlike disconnected chatbot wrappers, FoundStack implements a **12-step decision governance architecture**:
1. **Startup Context Grounding:** Loads verified startup budget, currency, launch deadline, developer capacity, MVP scope, and organizational memories.
2. **Intent & Complexity Routing:** Routes simple single-domain questions to a single specialized agent and cross-functional questions to multiple executives.
3. **Bounded Agent Execution:** Executes role-specific agents with retry/timeout policies and trace IDs.
4. **Deterministic Tool Verification:** Uses exact arithmetic via the **Budget Calculator** and **Timeline Estimator** rather than trusting LLM math.
5. **Role-Scoped RAG Retrieval:** Retrieves citations from startup documents with strict tenant and role scope isolation, treating uploaded text as untrusted evidence.
6. **Output Validation & Normalization:** Validates every agent output against role-specific Pydantic v2 schemas and normalizes into a comparable cross-agent schema.
7. **Explainable Conflict Detection:** Identifies budget overruns, critical-path deadline violations, and cross-departmental freeze tensions with supporting evidence.
8. **Bounded Executive Meeting Engine:** Convening a persistent 3-round executive debate (`Initial Positions` → `Cross-Functional Objections` → `Bounded Revisions` → `Consensus & Unresolved Dissent`).
9. **Traceable Recommendation:** Synthesizes options, risks, assumptions, and confidence scores.
10. **Server-Side Founder Approval Gate:** Waits for explicit founder approval, rejection, or revision request with idempotency protection.
11. **Idempotent Task Execution:** Converts approved decisions (and *only* approved decisions) into persisted database tasks.
12. **Organizational Memory & Audit Trail:** Records approved decisions into authoritative Organizational Memory and logs every event to an immutable Audit Trail.

---

## 2. Quick Start (Local Development)

### Prerequisites
- **Python 3.11+**
- **Node.js 18+ / 20+ / 24+** and **npm**
- **PostgreSQL 16 + pgvector** (via `docker-compose up -d` or managed PostgreSQL). *Note: If PostgreSQL/Docker is not installed on the local machine, FoundStack automatically and transparently falls back to a local persistent SQLite database (`backend/foundstack.db`) with `PRAGMA foreign_keys=ON` and exact vector cosine similarity calculation.*

### Step 1 — Configure Environment
```powershell
Copy-Item .env.example .env
```

### Step 2 — Run Database Migrations & Start Backend (Port 8000)
```powershell
cd backend
pip install -r requirements.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
- **OpenAPI / Swagger UI:** `http://localhost:8000/docs`
- **Health & Provider Status Check:** `http://localhost:8000/health`

### Step 3 — Start Next.js Frontend (Port 3000)
```powershell
cd frontend
npm install
npm run dev
```
- **Application UI:** `http://localhost:3000`

### Step 4 — Run Automated Test Suite (Pytest)
```powershell
cd backend
python -m pytest -v
```

### Step 5 — Database Reset (Development Only)
To reset the local development database and re-seed Aditya's demo scenario:
```powershell
cd backend
python -m alembic downgrade base
python -m alembic upgrade head
```

---

## 3. Research Evaluation & 3-Configuration Benchmark

FoundStack investigates the final-year engineering research question:
> *"Does structured multi-agent collaboration improve cross-functional startup decision quality compared with a single general-purpose LLM?"*

Navigate to `http://localhost:3000/evaluation` or call `POST /evaluation/run` to run the **60-scenario startup benchmark** comparing:
- **Configuration A:** Single General-Purpose LLM Baseline
- **Configuration B:** Independent Specialized Agents without an Executive Meeting
- **Configuration C:** FoundStack with Orchestration, Deterministic Tools, Conflict Detection, and Bounded Executive Meetings

---

## 4. Documentation Index

- [Requirements Checklist & Tracker](docs/requirements-tracker.md)
- [Phased Implementation Plan](docs/implementation-plan.md)
- [System Architecture](docs/architecture.md)
- [Database Schema & ER Design](docs/database-schema.md)
- [REST API Reference](docs/api.md)
- [AI Agent & Tool Design](docs/agent-design.md)
- [Executive Meeting Engine Specification](docs/meeting-engine.md)
- [Security, Tenant Isolation & Guardrails](docs/security.md)
- [Evaluation Methodology & Benchmark](docs/evaluation-methodology.md)
- [Aditya 15-Step Demo Script](docs/demo-script.md)
- [Deployment Guide](docs/deployment.md)

---

## 5. Known Limitations & Future Improvements
1. **External LLM Keys vs. Deterministic Analytical Engine:** When `OPENAI_API_KEY` or `GEMINI_API_KEY` is not configured in `.env`, FoundStack honestly reports that it is using its built-in **Deterministic Analytical Engine** grounded in real startup constraints, RAG chunks, and calculator tools.
2. **PostgreSQL vs. Local SQLite Fallback:** In environments without Docker or a local PostgreSQL service, SQLite is used for zero-config execution; production deployments should use `docker-compose.yml` (`pgvector/pgvector:pg16`) or managed PostgreSQL with native HNSW vector indexes and Row-Level Security.
3. **Future Enhancements:** Live calendar sync (Google Calendar/Linear export for approved tasks) and real-time multi-founder collaborative cursors.
