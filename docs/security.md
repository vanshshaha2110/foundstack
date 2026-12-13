# FoundStack — Security, Tenant Isolation & Reliability

## 1. Authentication & Authorization
- **Password Hashing:** PBKDF2-HMAC-SHA256 (`120,000` iterations + 16-byte cryptographic salt) in `backend/app/core/security.py`.
- **Session Tokens:** Signed HS256 JWT tokens carrying `sub` (`user_id`), `org_id` (`organization_id`), `iat`, `exp`, and `jti`.
- **Strict Tenant Isolation:** Every protected route validates ownership via `get_authorized_startup` (`startup.organization_id == current_user.organization_id`). Cross-tenant access attempts return HTTP `403 Forbidden`.
- **PostgreSQL Row-Level Security (RLS):** Migration `0001_initial_foundstack_schema.py` enables RLS on all tenant tables and enforces `organization_id = current_setting('app.current_org_id', true)`.

## 2. AI & RAG Safety Guardrails
- **Untrusted Document Evidence:** Uploaded documents are scanned by `sanitize_untrusted_text` to redact prompt-injection directives (`ignore previous instructions`, `override system policy`) and wrapped in `<untrusted_document_evidence_notice>` tags.
- **Tool Allowlists:** Agents have no shell access, no arbitrary code execution, and no unrestricted external network access; they can only invoke allowlisted deterministic calculators (`budget_calculator`, `timeline_estimator`, `knowledge_retrieval`).
- **Server-Side Approval Gates & Idempotency:** Hiding a button in the UI is never treated as a security control. `POST /tasks` and `record_approved_decision_memory` verify `decision.status in ('approved', 'executed')` server-side, and `POST /decisions/{id}/approve` enforces idempotency keys to prevent duplicate task creation on network retries.
