# FoundStack — REST API Reference

All protected endpoints require `Authorization: Bearer <access_token>` and enforce organization/startup tenant isolation. Every response includes an `X-Request-ID` trace header.

## Authentication
- `POST /auth/register` — Register a new founder account and organization.
- `POST /auth/login` — Authenticate with email and password; returns signed JWT token.
- `GET /auth/me` — Retrieve authenticated founder profile.
- `POST /auth/logout` — Record session logout in audit trail.

## Startups & Onboarding
- `POST /startups` — Create a startup profile, provision default AI agent configs, and seed startup memories.
- `GET /startups` — List startups belonging to the founder's organization.
- `GET /startups/{id}` — Retrieve startup details (enforces cross-tenant check).
- `PATCH /startups/{id}` — Update startup constraints and automatically supersede outdated startup facts.
- `GET /startups/{id}/dashboard` — Retrieve aggregated founder dashboard metrics.
- `GET /startups/{id}/proactive-alerts` — Evaluate proactive risk conditions and return justified executive alerts.
- `POST /startups/{id}/proactive-check` — Execute proactive risk check and persist audit trail entries.
- `GET /startups/{id}/agents` — List AI executive agents and recent runs for the startup.
- `PATCH /startups/{id}/agents/{role_slug}` — Update agent prompt, temperature, tools, or scopes.

## Founder Requests, Orchestrator & Agent Runs
- `POST /startups/{id}/requests` — Submit a founder request to the Central Orchestrator.
- `GET /startups/{id}/requests` — List persisted founder requests.
- `GET /startups/{id}/conflicts` — List detected cross-departmental conflict records.
- `GET /agent-runs/{id}` — Retrieve a specific persisted agent run and its structured output.
- `POST /agent-runs/{id}/cancel` — Cancel an agent run.

## Knowledge Base & RAG
- `POST /knowledge/documents` — Upload and index a document (`multipart/form-data` with `startup_id`, `knowledge_scope`, `allowed_roles`, `file`).
- `GET /knowledge/documents` — List indexed documents for the startup.
- `GET /knowledge/documents/{id}` — Inspect document metadata and extracted chunks.
- `POST /knowledge/documents/{id}/reprocess` — Re-chunk and re-embed an existing document.
- `DELETE /knowledge/documents/{id}` — Delete a document and its chunks.
- `POST /knowledge/retrieve-test` — Test role-scoped vector retrieval and inspect citations.

## Executive Meetings
- `GET /meetings` — List executive meetings for a startup.
- `POST /meetings` — Convene a manual executive meeting with bounded rounds.
- `GET /meetings/{id}` — Retrieve full meeting details, participants, positions, consensus, dissent, and events.
- `GET /meetings/{id}/events` — Retrieve chronological meeting events.
- `GET /meetings/{id}/stream` — Server-Sent Events (SSE) stream of persisted meeting events.
- `POST /meetings/{id}/cancel` — Cancel a meeting.

## Decision Center & Approval Gates
- `GET /decisions` — List decisions for a startup.
- `GET /decisions/{id}` — Retrieve decision record, options, objections, and resulting tasks.
- `POST /decisions/{id}/approve` — Approve a decision (supports `Idempotency-Key` header), create persisted tasks, and record authoritative decision memory.
- `POST /decisions/{id}/reject` — Reject a decision with a mandatory reason.
- `POST /decisions/{id}/request-revision` — Request revisions on a decision.
- `POST /decisions/{id}/revise-and-rerun` — Record founder revision feedback and re-run the executive meeting workflow.

## Tasks & Execution
- `GET /tasks` — List persisted execution tasks with filtering (`status_filter`, `priority`, `owner_role`, `search`, `sort_by`).
- `POST /tasks` — Create a task (enforces server-side rule that originating decision must be `approved`).
- `GET /tasks/{id}` — Retrieve task details.
- `PATCH /tasks/{id}` — Update task status, due date, priority, or completion notes.

## Organizational Memory, Audit, Tools & Evaluation
- `GET /memory` — List startup memories (`startup_fact`, `approved_decision`, `meeting_outcome`, `founder_preference`).
- `POST /memory` — Add or supersede a startup fact or founder preference.
- `GET /audit` — Retrieve auditable system timeline.
- `POST /tools/budget` — Execute the deterministic Budget Calculator.
- `POST /tools/timeline` — Execute the deterministic Timeline Estimator.
- `GET /evaluation/runs` — List comparative benchmark evaluation runs.
- `POST /evaluation/run` — Execute the 60-scenario 3-configuration research benchmark.
- `GET /system/config` & `POST /system/config` — Inspect or update AI provider and meeting safeguard settings.
- `POST /demo/seed-aditya` — Idempotently seed or load the Aditya demo startup.
