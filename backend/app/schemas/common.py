from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


# ============================================================================
# AUTHENTICATION SCHEMAS
# ============================================================================
class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=255)
    organization_name: Optional[str] = Field(default=None, max_length=255)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
    organization_name: str


# ============================================================================
# STARTUP & ONBOARDING SCHEMAS
# ============================================================================
class StartupCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    tagline: Optional[str] = Field(default=None, max_length=500)
    problem_statement: str = Field(..., min_length=10)
    business_idea: str = Field(..., min_length=10)
    target_users: str = Field(..., min_length=3)
    target_market: str = Field(default="India / Global B2B SaaS", min_length=2)
    current_stage: str = Field(default="idea")
    budget: float = Field(..., gt=0)
    currency: str = Field(default="INR", min_length=2, max_length=16)
    launch_deadline_days: int = Field(..., gt=0, le=1825)
    launch_deadline_date: Optional[str] = None
    team_size: int = Field(..., ge=1, le=500)
    available_skills: List[str] = Field(default_factory=list)
    business_goals: List[str] = Field(default_factory=list)
    mvp_scope: List[str] = Field(default_factory=list)
    constraints_and_risks: List[str] = Field(default_factory=list)
    is_demo: bool = False


class StartupUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    tagline: Optional[str] = None
    problem_statement: Optional[str] = None
    business_idea: Optional[str] = None
    target_users: Optional[str] = None
    target_market: Optional[str] = None
    current_stage: Optional[str] = None
    budget: Optional[float] = Field(default=None, gt=0)
    remaining_budget: Optional[float] = Field(default=None, ge=0)
    currency: Optional[str] = None
    launch_deadline_days: Optional[int] = Field(default=None, gt=0, le=1825)
    launch_deadline_date: Optional[str] = None
    team_size: Optional[int] = Field(default=None, ge=1, le=500)
    available_skills: Optional[List[str]] = None
    business_goals: Optional[List[str]] = None
    mvp_scope: Optional[List[str]] = None
    constraints_and_risks: Optional[List[str]] = None


class StartupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    name: str
    tagline: Optional[str]
    problem_statement: str
    business_idea: str
    target_users: str
    target_market: str
    current_stage: str
    budget: float
    remaining_budget: float
    currency: str
    launch_deadline_days: int
    launch_deadline_date: Optional[str]
    team_size: int
    available_skills: List[str]
    business_goals: List[str]
    mvp_scope: List[str]
    constraints_and_risks: List[str]
    is_demo: bool
    created_at: datetime
    updated_at: datetime


# ============================================================================
# DETERMINISTIC TOOLS SCHEMAS (BUDGET & TIMELINE)
# ============================================================================
class BudgetExpenseItem(BaseModel):
    name: str = Field(..., min_length=1)
    category: str = Field(
        ...,
        description="engineering | infrastructure | marketing | legal_ops | contingency | design",
    )
    amount: float = Field(..., ge=0)
    is_recurring_monthly: bool = False
    months: int = Field(default=1, ge=1, le=60)
    notes: Optional[str] = None


class BudgetCalculationRequest(BaseModel):
    total_budget: float = Field(..., gt=0)
    currency: str = Field(default="INR")
    expense_items: List[BudgetExpenseItem] = Field(..., min_length=1)
    compare_lean_scenario: bool = True


class BudgetCalculationResult(BaseModel):
    total_budget: float
    formatted_total_budget: str
    total_proposed_spend: float
    formatted_proposed_spend: str
    remaining_budget: float
    formatted_remaining_budget: str
    overrun_amount: float
    formatted_overrun_amount: str
    is_within_budget: bool
    utilization_percentage: float
    category_totals: Dict[str, float]
    formatted_category_totals: Dict[str, str]
    monthly_burn_rate: float
    estimated_runway_months: float
    scenarios: List[Dict[str, Any]]
    assumptions: List[str]
    warnings: List[str]


class TimelineTaskInput(BaseModel):
    id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    owner_role: str = Field(default="cto")
    estimated_person_days: float = Field(..., gt=0)
    dependencies: List[str] = Field(default_factory=list)
    can_parallelize: bool = True
    is_mvp_critical: bool = True


class TimelineEstimateRequest(BaseModel):
    deadline_days: int = Field(..., gt=0)
    team_size: int = Field(..., ge=1)
    productive_days_per_week: int = Field(default=5, ge=1, le=7)
    focus_factor: float = Field(default=0.8, gt=0.1, le=1.0)
    start_date_iso: Optional[str] = None
    tasks: List[TimelineTaskInput] = Field(..., min_length=1)


class TimelineEstimateResult(BaseModel):
    deadline_days: int
    team_size: int
    total_person_days: float
    effective_daily_team_capacity: float
    estimated_calendar_days_untrimmed: int
    estimated_calendar_days_mvp_trimmed: int
    is_feasible_within_deadline: bool
    is_mvp_trimmed_feasible: bool
    schedule_overrun_days: int
    slack_days: int
    proposed_start_date: str
    proposed_end_date_untrimmed: str
    proposed_end_date_trimmed: str
    target_deadline_date: str
    milestones: List[Dict[str, Any]]
    schedule_conflicts: List[str]
    assumptions: List[str]


# ============================================================================
# ROLE-SPECIFIC AGENT STRUCTURED OUTPUT SCHEMAS
# ============================================================================
class SourceCitation(BaseModel):
    document_id: Optional[str] = None
    filename: str
    chunk_index: int = 0
    page_number: int = 1
    excerpt: str
    relevance_score: float = 0.0
    scope: str = "startup"


class CTOAgentOutput(BaseModel):
    agent_role: str = "cto"
    executive_summary: str
    feasibility_verdict: str  # feasible, conditional_on_scope_reduction, infeasible
    recommended_stack: Dict[str, str]
    architecture_recommendations: List[str]
    technical_roadmap_phases: List[Dict[str, Any]]
    estimated_engineering_days: int
    required_developers: int
    estimated_infra_and_dev_cost: float
    security_and_technical_risks: List[str]
    engineering_dependencies: List[str]
    proposed_tasks: List[Dict[str, Any]]
    assumptions: List[str]
    citations: List[SourceCitation] = Field(default_factory=list)


class CFOAgentOutput(BaseModel):
    agent_role: str = "cfo"
    executive_summary: str
    financial_verdict: str  # within_budget, over_budget_requires_reallocation, critical_deficit
    budget_table: List[Dict[str, Any]]
    total_estimated_spend: float
    remaining_budget: float
    budget_overrun: float
    monthly_burn_estimate: float
    runway_months_estimate: float
    cost_scenarios: List[Dict[str, Any]]
    pricing_recommendations: List[Dict[str, Any]]
    spending_guardrails: List[str]
    financial_assumptions: List[str]
    financial_risks: List[str]
    proposed_tasks: List[Dict[str, Any]]
    citations: List[SourceCitation] = Field(default_factory=list)


class ProductManagerAgentOutput(BaseModel):
    agent_role: str = "pm"
    executive_summary: str
    scope_verdict: str  # balanced, over_scoped_needs_trimming, under_scoped
    customer_problem_validation: str
    mvp_must_have_features: List[Dict[str, Any]]
    deferred_post_mvp_features: List[Dict[str, Any]]
    user_stories_with_acceptance: List[Dict[str, Any]]
    product_milestones: List[Dict[str, Any]]
    estimated_mvp_build_days: int
    product_risks: List[str]
    assumptions: List[str]
    proposed_tasks: List[Dict[str, Any]]
    citations: List[SourceCitation] = Field(default_factory=list)


class CMOAgentOutput(BaseModel):
    agent_role: str = "cmo"
    executive_summary: str
    gtm_verdict: str  # ready_for_launch, requires_product_freeze_lead_time, budget_constrained
    positioning_statement: str
    messaging_pillars: List[str]
    acquisition_channels: List[Dict[str, Any]]
    campaign_plan: List[Dict[str, Any]]
    growth_experiments: List[Dict[str, Any]]
    launch_checklist: List[str]
    estimated_marketing_budget: float
    required_pre_launch_lead_days: int
    marketing_risks: List[str]
    assumptions: List[str]
    proposed_tasks: List[Dict[str, Any]]
    citations: List[SourceCitation] = Field(default_factory=list)


class ExtendedRoleAgentOutput(BaseModel):
    agent_role: str  # ceo, sales, hr
    executive_summary: str
    strategic_verdict: str
    key_recommendations: List[str]
    action_plan: List[Dict[str, Any]]
    estimated_budget_impact: float
    estimated_timeline_days: int
    risks: List[str]
    assumptions: List[str]
    proposed_tasks: List[Dict[str, Any]]
    citations: List[SourceCitation] = Field(default_factory=list)


# ============================================================================
# FOUNDER REQUEST, ORCHESTRATOR, MEETING, DECISION, TASK SCHEMAS
# ============================================================================
class FounderRequestCreate(BaseModel):
    prompt: str = Field(..., min_length=3, max_length=5000)
    force_meeting: bool = False
    requested_agents: Optional[List[str]] = None


class ManualMeetingCreate(BaseModel):
    startup_id: str
    title: str = Field(..., min_length=3, max_length=255)
    objective: str = Field(..., min_length=5)
    decision_to_make: str = Field(..., min_length=5)
    participant_roles: List[str] = Field(default_factory=lambda: ["cto", "cfo", "pm", "cmo"])
    max_rounds: int = Field(default=3, ge=1, le=5)


class DecisionActionRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=2000)
    idempotency_key: Optional[str] = None


class TaskCreateRequest(BaseModel):
    startup_id: str
    decision_id: str
    title: str = Field(..., min_length=2, max_length=255)
    description: str = Field(..., min_length=3)
    owner_role: str = Field(default="cto")
    due_date: str
    estimated_days: int = Field(default=5, ge=1)
    priority: str = Field(default="high")
    dependencies: List[str] = Field(default_factory=list)


class TaskUpdateRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    owner_role: Optional[str] = None
    due_date: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    completion_notes: Optional[str] = None


class MemoryCreateOrUpdateRequest(BaseModel):
    startup_id: str
    memory_type: str = Field(default="startup_fact")
    title: str = Field(..., min_length=2, max_length=255)
    content: str = Field(..., min_length=3)
    verification_status: str = Field(default="founder_provided")
    supersedes_id: Optional[str] = None


class AgentConfigUpdateRequest(BaseModel):
    is_enabled: Optional[bool] = None
    system_prompt: Optional[str] = None
    temperature: Optional[float] = Field(default=None, ge=0.0, le=1.5)
    model_provider: Optional[str] = None
    model_name: Optional[str] = None
    allowed_tools: Optional[List[str]] = None
    retrieval_scopes: Optional[List[str]] = None
