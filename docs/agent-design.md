# FoundStack — AI Executive Agent & Deterministic Tool Design

## 1. BaseAgent Interface (`backend/app/agents/base.py`)
Every AI executive inherits from `BaseAgent` and defines:
- `role_slug`, `display_name`, `department`, `is_mvp_core`
- `prompt_version` & `get_system_prompt(startup)`
- `allowed_tools` & `retrieval_scopes`
- `output_schema` (a strict Pydantic v2 `BaseModel`)
- `build_structured_output(...)` & `normalize_output(...)`

## 2. Core MVP Agents
1. **CTO (`cto`) — `CTOAgentOutput`**:
   - Evaluates technical architecture, stack selection, security risks, and engineering effort using `estimate_timeline`.
2. **CFO (`cfo`) — `CFOAgentOutput`**:
   - Evaluates startup budget, departmental cost breakdowns, burn rate, runway, and 10% contingency using `calculate_budget`.
3. **Product Manager (`pm`) — `ProductManagerAgentOutput`**:
   - Validates customer problem, defines P0 Must-Have MVP features vs. Deferred P2 Post-MVP features, and writes user stories with acceptance criteria.
4. **CMO (`cmo`) — `CMOAgentOutput`**:
   - Defines positioning, messaging pillars, acquisition channels, pre-launch product freeze lead time, and growth experiments.

## 3. Extended Post-MVP Agents
- **CEO / Strategy (`ceo`)**, **Sales (`sales`)**, and **HR / Talent (`hr`)** provide strategic milestone alignment, founder-led outbound sales playbooks, and sprint workload guardrails.
