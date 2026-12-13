import json
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Type, Tuple
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.entities import Startup, AgentRun, AgentConfig, MemoryRecord
from app.schemas.common import SourceCitation
from app.services.rag_service import retrieve_relevant_chunks, format_untrusted_rag_context
from app.services.llm_provider import llm_provider
from app.services.audit_service import record_audit_event


def load_shared_startup_memories(
    db: Session, startup: Startup, limit: int = 15
) -> List[Dict[str, Any]]:
    """Load approved startup-scoped organizational memories for the shared startup brain."""
    memories = (
        db.query(MemoryRecord)
        .filter(
            MemoryRecord.organization_id == startup.organization_id,
            MemoryRecord.startup_id == startup.id,
            MemoryRecord.approval_status == "approved",
        )
        .order_by(MemoryRecord.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "type": m.memory_type,
            "title": m.title,
            "content": m.content,
            "verification_status": m.verification_status,
        }
        for m in memories
    ]


def format_memories_context(memories_context: List[Dict[str, Any]]) -> str:
    """Format approved organizational memories cleanly for agent grounding."""
    if not memories_context:
        return "No additional organizational memories recorded yet."
    lines = []
    for m in memories_context[:10]:
        lines.append(
            f"- [{m.get('type', 'fact').upper()} | {m.get('verification_status', 'approved')}] "
            f"{m.get('title', 'Memory')}: {m.get('content', '')}"
        )
    return "\n".join(lines)


class BaseAgent(ABC):
    """Reusable base interface for all FoundStack AI Executive Agents."""

    role_slug: str = "base"
    display_name: str = "Base Executive Agent"
    department: str = "Executive"
    is_mvp_core: bool = True
    prompt_version: str = "v1.0"
    default_temperature: float = 0.2
    allowed_tools: List[str] = []
    retrieval_scopes: List[str] = ["general", "role", "startup"]
    responsibilities: List[str] = []
    output_schema: Type[BaseModel] = BaseModel

    @abstractmethod
    def get_system_prompt(self, startup: Startup) -> str:
        """Return the role-specific system prompt grounded in startup context."""
        raise NotImplementedError

    @abstractmethod
    def build_structured_output(
        self,
        startup: Startup,
        subtask_prompt: str,
        citations: List[SourceCitation],
        memories_context: List[Dict[str, Any]],
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        """
        Execute deterministic tools and generate the structured role output dictionary
        plus a list of tool execution records.
        """
        raise NotImplementedError

    @abstractmethod
    def normalize_output(self, validated_output: BaseModel, startup: Startup) -> Dict[str, Any]:
        """Normalize the agent's role-specific output into a common schema for conflict detection."""
        raise NotImplementedError

    def prepare_execution_inputs(
        self,
        db: Session,
        startup: Startup,
        subtask_prompt: str,
        memories_context: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Perform DB reads (AgentConfig, shared memories, scoped RAG retrieval) and deterministic
        tool calculations on the caller thread before any parallel LLM invocation.
        """
        agent_cfg = (
            db.query(AgentConfig)
            .filter(
                AgentConfig.startup_id == startup.id,
                AgentConfig.role_slug == self.role_slug,
            )
            .first()
        )
        scopes = (
            agent_cfg.retrieval_scopes
            if agent_cfg and agent_cfg.retrieval_scopes
            else self.retrieval_scopes
        )
        prompt_ver = (
            agent_cfg.prompt_version if agent_cfg and agent_cfg.prompt_version else self.prompt_version
        )
        temperature = (
            agent_cfg.temperature
            if agent_cfg and agent_cfg.temperature is not None
            else self.default_temperature
        )

        citations = retrieve_relevant_chunks(
            db=db,
            organization_id=startup.organization_id,
            startup_id=startup.id,
            query=subtask_prompt,
            agent_role=self.role_slug,
            allowed_scopes=scopes,
            top_k=4,
        )
        active_memories = (
            memories_context
            if memories_context is not None
            else load_shared_startup_memories(db, startup)
        )
        sys_prompt = (
            agent_cfg.system_prompt
            if agent_cfg and agent_cfg.system_prompt
            else self.get_system_prompt(startup)
        )

        # Pre-compute deterministic tool baseline so live LLMs ground numbers in exact calculations
        baseline_dict, tool_records = self.build_structured_output(
            startup=startup,
            subtask_prompt=subtask_prompt,
            citations=citations,
            memories_context=active_memories,
        )

        rag_context_str = format_untrusted_rag_context(citations)
        mem_context_str = format_memories_context(active_memories)
        tool_summary_str = (
            json.dumps(tool_records, default=str)[:2400]
            if tool_records
            else "No deterministic calculator tools invoked for this role."
        )

        user_full_prompt = (
            f"Founder Request / Subtask: {subtask_prompt}\n\n"
            f"Startup Context: {startup.name} | Budget: {startup.currency} {startup.budget} "
            f"(Remaining: {startup.currency} {startup.remaining_budget}) | "
            f"Deadline: {startup.launch_deadline_days} days | Team Size: {startup.team_size} developer(s)\n"
            f"Target Users: {startup.target_users} | Stage: {startup.current_stage}\n"
            f"MVP Scope: {startup.mvp_scope}\n"
            f"Constraints & Risks: {startup.constraints_and_risks}\n\n"
            f"Shared Startup Brain (Approved Organizational Memory):\n{mem_context_str}\n\n"
            f"Deterministic Tool Outputs (Authoritative Arithmetic — Do NOT contradict these calculations):\n{tool_summary_str}\n\n"
            f"Retrieved Knowledge Context:\n{rag_context_str}\n\n"
            f"Return JSON matching schema: {self.output_schema.model_json_schema()}"
        )

        return {
            "subtask_prompt": subtask_prompt,
            "prompt_ver": prompt_ver,
            "temperature": temperature,
            "sys_prompt": sys_prompt,
            "user_full_prompt": user_full_prompt,
            "citations": citations,
            "baseline_dict": baseline_dict,
            "tool_records": tool_records,
        }

    def run_inference_stateless(
        self, startup: Startup, prepared: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Thread-safe stateless execution: calls LLM provider (or deterministic baseline),
        validates against Pydantic schema with bounded retries, and returns result metadata.
        """
        max_attempts = max(1, settings.agent_max_retries + 1)
        last_error: Optional[str] = None
        retry_count = 0
        baseline_dict = prepared["baseline_dict"]
        citations: List[SourceCitation] = prepared["citations"]
        tool_records: List[Dict[str, Any]] = prepared["tool_records"]

        for _attempt in range(max_attempts):
            try:
                raw_output, meta = llm_provider.invoke_structured_json(
                    system_prompt=prepared["sys_prompt"],
                    user_prompt=prepared["user_full_prompt"],
                    fallback_generator_fn=lambda: baseline_dict,
                    temperature=prepared["temperature"],
                )

                # Ground deterministic numeric metrics from baseline tool calculations when available
                if meta.get("is_external_llm"):
                    for numeric_key in (
                        "estimated_engineering_days",
                        "required_developers",
                        "estimated_infra_and_dev_cost",
                        "total_estimated_spend",
                        "remaining_budget",
                        "budget_overrun",
                        "monthly_burn_estimate",
                        "runway_months_estimate",
                        "estimated_marketing_budget",
                        "required_pre_launch_lead_days",
                    ):
                        if numeric_key in baseline_dict:
                            raw_output[numeric_key] = baseline_dict[numeric_key]
                    if "cost_scenarios" in baseline_dict and not raw_output.get("cost_scenarios"):
                        raw_output["cost_scenarios"] = baseline_dict["cost_scenarios"]

                raw_output["agent_role"] = self.role_slug
                if "citations" not in raw_output or not raw_output["citations"]:
                    raw_output["citations"] = [c.model_dump() for c in citations]

                validated = self.output_schema.model_validate(raw_output)
                normalized = self.normalize_output(validated, startup)
                if "trimmed_timeline_days" in baseline_dict or tool_records:
                    for t in tool_records:
                        if t.get("tool_name") == "timeline_estimator":
                            normalized["trimmed_timeline_days"] = t["outputs"][
                                "estimated_calendar_days_mvp_trimmed"
                            ]
                            normalized["total_person_days"] = t["outputs"]["total_person_days"]

                return {
                    "status": "completed",
                    "validated": validated,
                    "normalized": normalized,
                    "meta": meta,
                    "retry_count": retry_count,
                    "error_message": None,
                }
            except Exception as exc:
                last_error = str(exc)
                retry_count += 1

        return {
            "status": "failed",
            "validated": None,
            "normalized": {},
            "meta": {
                "provider": "error",
                "model_version": "none",
                "token_usage": {},
                "latency_ms": 0.0,
            },
            "retry_count": retry_count,
            "error_message": last_error,
        }

    def persist_execution_result(
        self,
        db: Session,
        startup: Startup,
        prepared: Dict[str, Any],
        result: Dict[str, Any],
        trace_id: str,
        request_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> AgentRun:
        """Persist the AgentRun and AuditLog entries on the main DB session."""
        citations: List[SourceCitation] = prepared["citations"]
        tool_records: List[Dict[str, Any]] = prepared["tool_records"]
        prompt_ver = prepared["prompt_ver"]
        subtask_prompt = prepared["subtask_prompt"]
        meta = result["meta"]

        if result["status"] == "completed" and result["validated"] is not None:
            validated = result["validated"]
            normalized = result["normalized"]
            run_record = AgentRun(
                organization_id=startup.organization_id,
                startup_id=startup.id,
                request_id=request_id,
                trace_id=trace_id,
                agent_role=self.role_slug,
                subtask_prompt=subtask_prompt,
                status="completed",
                structured_output=validated.model_dump(),
                normalized_output=normalized,
                citations=[c.model_dump() for c in citations],
                tool_Executions=tool_records,
                assumptions=getattr(
                    validated,
                    "assumptions",
                    getattr(validated, "financial_assumptions", []),
                ),
                risks=getattr(
                    validated,
                    "security_and_technical_risks",
                    getattr(
                        validated,
                        "financial_risks",
                        getattr(
                            validated,
                            "product_risks",
                            getattr(validated, "marketing_risks", getattr(validated, "risks", [])),
                        ),
                    ),
                ),
                model_provider=meta["provider"],
                model_version=meta["model_version"],
                prompt_version=prompt_ver,
                token_usage=meta["token_usage"],
                latency_ms=meta["latency_ms"],
                retry_count=result["retry_count"],
                error_message=None,
            )
            db.add(run_record)
            db.flush()

            record_audit_event(
                db=db,
                organization_id=startup.organization_id,
                startup_id=startup.id,
                user_id=user_id,
                trace_id=trace_id,
                event_type="agent.run.completed",
                entity_type="agent_run",
                entity_id=run_record.id,
                actor_type="agent",
                actor_role=self.role_slug,
                summary=f"{self.display_name} completed analysis in {meta['latency_ms']}ms.",
                details={
                    "request_id": request_id,
                    "citations_count": len(citations),
                    "tools_executed": [t.get("tool_name") for t in tool_records],
                    "verdict": normalized.get("verdict"),
                },
                model_version=meta["model_version"],
                prompt_version=prompt_ver,
                duration_ms=meta["latency_ms"],
                token_usage=meta["token_usage"],
            )
            return run_record

        failed_run = AgentRun(
            organization_id=startup.organization_id,
            startup_id=startup.id,
            request_id=request_id,
            trace_id=trace_id,
            agent_role=self.role_slug,
            subtask_prompt=subtask_prompt,
            status="failed",
            structured_output={},
            normalized_output={},
            citations=[c.model_dump() for c in citations],
            tool_Executions=[],
            assumptions=[],
            risks=[],
            model_provider="error",
            model_version="none",
            prompt_version=prompt_ver,
            token_usage={},
            latency_ms=0.0,
            retry_count=result["retry_count"],
            error_message=result["error_message"],
        )
        db.add(failed_run)
        db.flush()
        record_audit_event(
            db=db,
            organization_id=startup.organization_id,
            startup_id=startup.id,
            user_id=user_id,
            trace_id=trace_id,
            event_type="agent.run.failed",
            entity_type="agent_run",
            entity_id=failed_run.id,
            actor_type="agent",
            actor_role=self.role_slug,
            summary=f"{self.display_name} failed after {result['retry_count']} attempt(s): {result['error_message']}",
            details={"error": result["error_message"]},
        )
        return failed_run

    def execute(
        self,
        db: Session,
        startup: Startup,
        subtask_prompt: str,
        trace_id: str,
        request_id: Optional[str] = None,
        user_id: Optional[str] = None,
        memories_context: Optional[List[Dict[str, Any]]] = None,
    ) -> AgentRun:
        """
        Run the agent with bounded retries, RAG retrieval, shared memory grounding,
        tool execution, Pydantic validation, output normalization, and DB persistence.
        """
        prepared = self.prepare_execution_inputs(
            db=db,
            startup=startup,
            subtask_prompt=subtask_prompt,
            memories_context=memories_context,
        )
        result = self.run_inference_stateless(startup=startup, prepared=prepared)
        return self.persist_execution_result(
            db=db,
            startup=startup,
            prepared=prepared,
            result=result,
            trace_id=trace_id,
            request_id=request_id,
            user_id=user_id,
        )
