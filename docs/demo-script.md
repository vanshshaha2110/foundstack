# FoundStack — Reproducible 15-Step Aditya Demonstration Script

## Demo Persona & Constraints
- **Founder:** Aditya Sharma (`aditya@foundstack.demo` / `AdityaFounder!2026`)
- **Startup:** KisanFlow Ledger (Demo Startup — Aditya)
- **Available Budget:** `₹5,00,000` (`INR`)
- **Launch Deadline:** `90 days`
- **Team Capacity:** `2 developers`

---

## Step-by-Step Walkthrough

1. **Create / Load Aditya's Startup Profile:**
   - Click **"Launch Aditya Demo"** on the Landing Page (`/`) or Sign In page (`/login`).
   - Verify on `/dashboard` that Budget is `₹5,00,000`, Launch Horizon is `90 Days`, and Team Capacity is `2 Developer(s)`.
2. **Submit Founder Request:**
   - Open **Workspace & Requests** (`/workspace`) and submit: `"Can we launch the MVP in 90 days?"`
3. **Orchestrator Routing:**
   - Verify that the Orchestrator classifies the request as `cross_functional` and routes it to **CTO, CFO, Product Manager (PM), and CMO**.
4. **Inspect Individual Structured Recommendations:**
   - Review the 4 agent cards showing CTO's `conditional_on_scope_reduction` verdict, CFO's `over_budget_requires_reallocation` verdict, PM's `over_scoped_needs_trimming` verdict, and CMO's `requires_product_freeze_lead_time` verdict.
5. **Compare Budget, Timeline, Scope, and Marketing Dependencies:**
   - CTO calculates 115 days untrimmed vs. 78 days P0-trimmed.
   - CFO calculates ₹5,70,000 combined departmental spend vs. ₹5,00,000 budget (`+₹70,000` overrun).
6. **Verify Genuine Conflict Detection:**
   - Inspect the 3 detected conflicts: `budget_violation` (critical), `timeline_conflict` (high), and `dependency_conflict` (medium).
7. **Open Executive Meeting Room (`/meetings`):**
   - Inspect the convened meeting with CTO, CFO, PM, and CMO.
8. **Review Generated Agenda:**
   - Verify the 4-item structured agenda.
9. **Inspect Positions, Evidence, Objections, and Revisions:**
   - Review Round 1 (`initial_position`), Round 2 (`objection_raised`), and Round 3 (`proposal_revision`) events.
10. **Inspect Final Recommendation & Unresolved Dissent:**
    - Review the consensus points, CMO/CTO recorded dissent, and Option B recommendation (`₹4,50,000` spend + `₹50,000` contingency reserve, Day-65 UI freeze, Day-78 production release).
11. **Founder Approval Gate (`/decisions`):**
    - Open **Decision Center** and click **"Approve & Generate Execution Tasks"**.
12. **Verify Real Database Task Creation:**
    - Confirm that 6 persisted execution tasks are created across PM, CFO, CTO, and CMO.
13. **Refresh the Application (`/tasks`):**
    - Refresh the browser on `/tasks` and confirm all 6 tasks remain persisted in the database.
14. **Inspect Organizational Memory (`/memory`):**
    - Filter by `Approved Decisions` and verify the authoritative `approved_decision` memory record linked to the decision ID.
15. **Inspect Audit Trail (`/audit`):**
    - Confirm chronological audit events from `orchestrator.request.received` through `decision.approved` and `memory.decision_recorded`.
