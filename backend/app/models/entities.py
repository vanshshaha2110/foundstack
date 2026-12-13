import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    Text,
    DateTime,
    ForeignKey,
    JSON,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import relationship
from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(String(36), primary_key=True, default=new_uuid)
    name = Column(String(255), nullable=False)
    slug = Column(String(255), nullable=False, unique=True, index=True)
    plan_tier = Column(String(64), nullable=False, default="founder_pro")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    users = relationship("User", back_populates="organization", cascade="all, delete-orphan")
    startups = relationship("Startup", back_populates="organization", cascade="all, delete-orphan")


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    email = Column(String(255), nullable=False, unique=True, index=True)
    full_name = Column(String(255), nullable=False)
    password_hash = Column(String(512), nullable=False)
    role = Column(String(64), nullable=False, default="founder")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    organization = relationship("Organization", back_populates="users")
    memberships = relationship("StartupMember", back_populates="user", cascade="all, delete-orphan")


class Startup(Base):
    __tablename__ = "startups"

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by_user_id = Column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    name = Column(String(255), nullable=False, index=True)
    tagline = Column(String(500), nullable=True)
    problem_statement = Column(Text, nullable=False)
    business_idea = Column(Text, nullable=False)
    target_users = Column(Text, nullable=False)
    target_market = Column(String(255), nullable=False, default="India / Global B2B SaaS")
    current_stage = Column(String(64), nullable=False, default="idea")
    budget = Column(Float, nullable=False, default=500000.0)
    remaining_budget = Column(Float, nullable=False, default=500000.0)
    currency = Column(String(16), nullable=False, default="INR")
    launch_deadline_days = Column(Integer, nullable=False, default=90)
    launch_deadline_date = Column(String(64), nullable=True)
    team_size = Column(Integer, nullable=False, default=2)
    available_skills = Column(JSON, nullable=False, default=list)
    business_goals = Column(JSON, nullable=False, default=list)
    mvp_scope = Column(JSON, nullable=False, default=list)
    constraints_and_risks = Column(JSON, nullable=False, default=list)
    is_demo = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    organization = relationship("Organization", back_populates="startups")
    members = relationship("StartupMember", back_populates="startup", cascade="all, delete-orphan")
    agent_configs = relationship("AgentConfig", back_populates="startup", cascade="all, delete-orphan")
    agent_runs = relationship("AgentRun", back_populates="startup", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="startup", cascade="all, delete-orphan")
    memories = relationship("MemoryRecord", back_populates="startup", cascade="all, delete-orphan")
    meetings = relationship("Meeting", back_populates="startup", cascade="all, delete-orphan")
    decisions = relationship("Decision", back_populates="startup", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="startup", cascade="all, delete-orphan")


class StartupMember(Base):
    __tablename__ = "startup_members"
    __table_args__ = (
        UniqueConstraint("startup_id", "user_id", name="uq_startup_member_user"),
        Index("ix_startup_members_startup_user", "startup_id", "user_id"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = Column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    member_role = Column(String(64), nullable=False, default="owner")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    startup = relationship("Startup", back_populates="members")
    user = relationship("User", back_populates="memberships")


class AgentConfig(Base):
    __tablename__ = "agent_configs"
    __table_args__ = (
        UniqueConstraint("startup_id", "role_slug", name="uq_startup_agent_role"),
        Index("ix_agent_configs_startup_role", "startup_id", "role_slug"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role_slug = Column(String(64), nullable=False)  # cto, cfo, pm, cmo, ceo, sales, hr
    display_name = Column(String(128), nullable=False)
    department = Column(String(128), nullable=False)
    is_mvp_core = Column(Boolean, nullable=False, default=True)
    is_enabled = Column(Boolean, nullable=False, default=True)
    system_prompt = Column(Text, nullable=False)
    prompt_version = Column(String(32), nullable=False, default="v1.0")
    model_provider = Column(String(64), nullable=False, default="auto")
    model_name = Column(String(128), nullable=False, default="auto")
    temperature = Column(Float, nullable=False, default=0.2)
    allowed_tools = Column(JSON, nullable=False, default=list)
    retrieval_scopes = Column(JSON, nullable=False, default=list)
    responsibilities = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    startup = relationship("Startup", back_populates="agent_configs")


class FounderRequest(Base):
    __tablename__ = "founder_requests"
    __table_args__ = (Index("ix_founder_requests_startup_created", "startup_id", "created_at"),)

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = Column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    trace_id = Column(String(64), nullable=False, index=True)
    prompt = Column(Text, nullable=False)
    intent_category = Column(String(64), nullable=False, default="general")
    complexity = Column(String(32), nullable=False, default="single_agent")
    selected_agents = Column(JSON, nullable=False, default=list)
    subtasks = Column(JSON, nullable=False, default=list)
    workflow_state = Column(String(64), nullable=False, default="completed")
    meeting_required = Column(Boolean, nullable=False, default=False)
    meeting_id = Column(String(36), nullable=True)
    decision_id = Column(String(36), nullable=True)
    synthesized_summary = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class AgentRun(Base):
    __tablename__ = "agent_runs"
    __table_args__ = (
        Index("ix_agent_runs_startup_role_created", "startup_id", "agent_role", "created_at"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    request_id = Column(
        String(36), ForeignKey("founder_requests.id", ondelete="SET NULL"), nullable=True, index=True
    )
    trace_id = Column(String(64), nullable=False, index=True)
    agent_role = Column(String(64), nullable=False, index=True)
    subtask_prompt = Column(Text, nullable=False)
    status = Column(String(32), nullable=False, default="completed")  # running, completed, failed, cancelled
    structured_output = Column(JSON, nullable=False, default=dict)
    normalized_output = Column(JSON, nullable=False, default=dict)
    citations = Column(JSON, nullable=False, default=list)
    tool_Executions = Column("tool_executions", JSON, nullable=False, default=list)
    assumptions = Column(JSON, nullable=False, default=list)
    risks = Column(JSON, nullable=False, default=list)
    model_provider = Column(String(64), nullable=False, default="deterministic-analytical-engine")
    model_version = Column(String(128), nullable=False, default="foundstack-analytical-v1")
    prompt_version = Column(String(32), nullable=False, default="v1.0")
    token_usage = Column(JSON, nullable=False, default=dict)
    latency_ms = Column(Float, nullable=False, default=0.0)
    retry_count = Column(Integer, nullable=False, default=0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    startup = relationship("Startup", back_populates="agent_runs")


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (
        Index("ix_documents_startup_scope_status", "startup_id", "knowledge_scope", "status"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    uploaded_by_user_id = Column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    filename = Column(String(255), nullable=False)
    content_type = Column(String(128), nullable=False, default="text/plain")
    file_size_bytes = Column(Integer, nullable=False, default=0)
    knowledge_scope = Column(
        String(64), nullable=False, default="startup"
    )  # general, role, startup
    allowed_roles = Column(JSON, nullable=False, default=list)  # empty means all startup roles
    status = Column(
        String(32), nullable=False, default="indexed"
    )  # uploading, processing, indexed, failed
    raw_text = Column(Text, nullable=False, default="")
    chunk_count = Column(Integer, nullable=False, default=0)
    error_message = Column(Text, nullable=True)
    metadata_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    startup = relationship("Startup", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    __table_args__ = (
        Index("ix_document_chunks_startup_doc", "startup_id", "document_id"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    document_id = Column(
        String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    page_number = Column(Integer, nullable=False, default=1)
    knowledge_scope = Column(String(64), nullable=False, default="startup")
    allowed_roles = Column(JSON, nullable=False, default=list)
    embedding_vector = Column(JSON, nullable=False, default=list)
    chunk_metadata = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    document = relationship("Document", back_populates="chunks")


class MemoryRecord(Base):
    __tablename__ = "memories"
    __table_args__ = (
        Index("ix_memories_startup_type_status", "startup_id", "memory_type", "approval_status"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    memory_type = Column(
        String(64), nullable=False
    )  # startup_fact, approved_decision, agent_summary, founder_preference, meeting_outcome
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    source_type = Column(
        String(64), nullable=False, default="founder_input"
    )  # onboarding, decision, meeting, document, founder_input
    source_id = Column(String(36), nullable=True, index=True)
    verification_status = Column(
        String(64), nullable=False, default="founder_provided"
    )  # verified_fact, founder_provided, approved_authority
    confidence = Column(Float, nullable=False, default=1.0)
    approval_status = Column(
        String(32), nullable=False, default="approved"
    )  # draft, approved, superseded, rejected
    superseded_by_id = Column(String(36), nullable=True)
    supersedes_id = Column(String(36), nullable=True)
    metadata_json = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    startup = relationship("Startup", back_populates="memories")


class ConflictRecord(Base):
    __tablename__ = "conflicts"
    __table_args__ = (
        Index("ix_conflicts_startup_request", "startup_id", "request_id"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    request_id = Column(
        String(36), ForeignKey("founder_requests.id", ondelete="SET NULL"), nullable=True, index=True
    )
    meeting_id = Column(String(36), nullable=True, index=True)
    conflict_type = Column(
        String(64), nullable=False
    )  # budget_violation, timeline_conflict, scope_capacity_conflict, dependency_conflict, assumption_contradiction
    related_agents = Column(JSON, nullable=False, default=list)
    conflicting_claims = Column(JSON, nullable=False, default=list)
    relevant_constraints = Column(JSON, nullable=False, default=dict)
    severity = Column(String(32), nullable=False, default="high")  # low, medium, high, critical
    verification_category = Column(
        String(64), nullable=False, default="verified_contradiction"
    )  # verified_contradiction, possible_tension, missing_information
    supporting_evidence = Column(JSON, nullable=False, default=list)
    explanation = Column(Text, nullable=False)
    proposed_resolution = Column(Text, nullable=False)
    resolution_status = Column(
        String(32), nullable=False, default="open"
    )  # open, resolved_in_meeting, accepted_risk
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class Meeting(Base):
    __tablename__ = "meetings"
    __table_args__ = (
        Index("ix_meetings_startup_status_created", "startup_id", "status", "created_at"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    request_id = Column(
        String(36), ForeignKey("founder_requests.id", ondelete="SET NULL"), nullable=True, index=True
    )
    trace_id = Column(String(64), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    objective = Column(Text, nullable=False)
    trigger_type = Column(
        String(64), nullable=False
    )  # material_disagreement, cross_functional_dependency, high_impact_decision, founder_requested
    trigger_explanation = Column(Text, nullable=False)
    decision_to_make = Column(Text, nullable=False)
    agenda = Column(JSON, nullable=False, default=list)
    status = Column(
        String(32), nullable=False, default="completed"
    )  # scheduled, in_progress, awaiting_approval, completed, cancelled, failed
    max_rounds = Column(Integer, nullable=False, default=3)
    rounds_completed = Column(Integer, nullable=False, default=0)
    consensus_summary = Column(JSON, nullable=False, default=list)
    unresolved_dissent = Column(JSON, nullable=False, default=list)
    final_recommendation = Column(Text, nullable=True)
    options_considered = Column(JSON, nullable=False, default=list)
    risks = Column(JSON, nullable=False, default=list)
    assumptions = Column(JSON, nullable=False, default=list)
    confidence_score = Column(Float, nullable=False, default=0.85)
    decision_id = Column(String(36), nullable=True, index=True)
    model_version = Column(String(128), nullable=False, default="foundstack-analytical-v1")
    prompt_version = Column(String(32), nullable=False, default="v1.0")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    startup = relationship("Startup", back_populates="meetings")
    participants = relationship(
        "MeetingParticipant", back_populates="meeting", cascade="all, delete-orphan"
    )
    events = relationship("MeetingEvent", back_populates="meeting", cascade="all, delete-orphan")


class MeetingParticipant(Base):
    __tablename__ = "meeting_participants"
    __table_args__ = (
        UniqueConstraint("meeting_id", "agent_role", name="uq_meeting_participant_role"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    meeting_id = Column(
        String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    agent_role = Column(String(64), nullable=False)
    display_name = Column(String(128), nullable=False)
    selection_reason = Column(Text, nullable=False)
    status = Column(String(32), nullable=False, default="completed")
    initial_position = Column(JSON, nullable=False, default=dict)
    revised_position = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    meeting = relationship("Meeting", back_populates="participants")


class MeetingEvent(Base):
    __tablename__ = "meeting_events"
    __table_args__ = (
        Index("ix_meeting_events_meeting_seq", "meeting_id", "sequence_number"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    meeting_id = Column(
        String(36), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sequence_number = Column(Integer, nullable=False)
    round_number = Column(Integer, nullable=False, default=1)
    event_type = Column(
        String(64), nullable=False
    )  # agenda_created, initial_position, objection_raised, proposal_revision, synthesis_recommendation, founder_decision
    speaker_role = Column(String(64), nullable=False)
    target_role = Column(String(64), nullable=True)
    summary = Column(Text, nullable=False)
    structured_payload = Column(JSON, nullable=False, default=dict)
    citations = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    meeting = relationship("Meeting", back_populates="events")


class Decision(Base):
    __tablename__ = "decisions"
    __table_args__ = (
        Index("ix_decisions_startup_status_created", "startup_id", "status", "created_at"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    request_id = Column(
        String(36), ForeignKey("founder_requests.id", ondelete="SET NULL"), nullable=True, index=True
    )
    meeting_id = Column(
        String(36), ForeignKey("meetings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title = Column(String(255), nullable=False)
    problem_statement = Column(Text, nullable=False)
    options_considered = Column(JSON, nullable=False, default=list)
    recommended_option = Column(Text, nullable=False)
    evidence_and_sources = Column(JSON, nullable=False, default=list)
    assumptions = Column(JSON, nullable=False, default=list)
    risks = Column(JSON, nullable=False, default=list)
    unresolved_objections = Column(JSON, nullable=False, default=list)
    relevant_agent_run_ids = Column(JSON, nullable=False, default=list)
    proposed_tasks_blueprint = Column(JSON, nullable=False, default=list)
    estimated_budget_impact = Column(Float, nullable=False, default=0.0)
    estimated_timeline_days = Column(Integer, nullable=False, default=0)
    status = Column(
        String(32), nullable=False, default="awaiting_approval"
    )  # draft, awaiting_approval, approved, rejected, revision_requested, executed
    approval_or_rejection_reason = Column(Text, nullable=True)
    decided_by_user_id = Column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    decided_at = Column(DateTime(timezone=True), nullable=True)
    idempotency_key = Column(String(128), nullable=True, index=True)
    resulting_task_ids = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    startup = relationship("Startup", back_populates="decisions")
    tasks = relationship("Task", back_populates="decision")


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        Index("ix_tasks_startup_status_priority", "startup_id", "status", "priority"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="CASCADE"), nullable=False, index=True
    )
    decision_id = Column(
        String(36), ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    owner_role = Column(String(64), nullable=False, default="cto")
    due_date = Column(String(64), nullable=False)
    estimated_days = Column(Integer, nullable=False, default=5)
    priority = Column(String(32), nullable=False, default="high")  # low, medium, high, critical
    status = Column(
        String(32), nullable=False, default="todo"
    )  # todo, in_progress, blocked, completed
    dependencies = Column(JSON, nullable=False, default=list)
    completion_notes = Column(Text, nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    startup = relationship("Startup", back_populates="tasks")
    decision = relationship("Decision", back_populates="tasks")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_startup_created", "startup_id", "created_at"),
        Index("ix_audit_logs_org_event", "organization_id", "event_type"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="CASCADE"), nullable=True, index=True
    )
    user_id = Column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    trace_id = Column(String(64), nullable=False, index=True)
    event_type = Column(String(128), nullable=False, index=True)
    entity_type = Column(String(64), nullable=False)
    entity_id = Column(String(64), nullable=True)
    actor_type = Column(String(64), nullable=False, default="user")  # user, orchestrator, agent, system
    actor_role = Column(String(64), nullable=True)
    summary = Column(Text, nullable=False)
    details = Column(JSON, nullable=False, default=dict)
    model_version = Column(String(128), nullable=True)
    prompt_version = Column(String(32), nullable=True)
    duration_ms = Column(Float, nullable=True)
    token_usage = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"
    __table_args__ = (
        Index("ix_evaluation_runs_org_created", "organization_id", "created_at"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    organization_id = Column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    startup_id = Column(
        String(36), ForeignKey("startups.id", ondelete="SET NULL"), nullable=True, index=True
    )
    triggered_by_user_id = Column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    benchmark_name = Column(String(255), nullable=False)
    scenario_count = Column(Integer, nullable=False, default=60)
    status = Column(String(32), nullable=False, default="completed")
    config_a_metrics = Column(JSON, nullable=False, default=dict)  # Single General-Purpose LLM
    config_b_metrics = Column(JSON, nullable=False, default=dict)  # Independent Agents without Meeting
    config_c_metrics = Column(JSON, nullable=False, default=dict)  # FoundStack Orchestration + Meetings
    comparative_summary = Column(JSON, nullable=False, default=dict)
    scenario_outcomes = Column(JSON, nullable=False, default=list)
    methodology_notes = Column(Text, nullable=False)
    limitations_notes = Column(Text, nullable=False)
    execution_duration_ms = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
