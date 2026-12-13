from typing import List, Dict, Any


def get_benchmark_scenarios() -> List[Dict[str, Any]]:
    """
    Generate a reproducible 60-scenario cross-functional startup decision benchmark dataset.
    Each scenario includes explicit budget, currency, launch deadline, developer headcount,
    departmental cost/time demands, and ground-truth constraint conflicts.
    """
    industries = [
        ("FinTech GST Automation", "INR", 500000, 90, 2),
        ("EdTech Adaptive Test Prep", "INR", 350000, 60, 2),
        ("HealthTech Clinic Queue SaaS", "INR", 750000, 90, 3),
        ("AgriTech Supply Chain Ledger", "INR", 600000, 75, 2),
        ("B2B DevSecOps Scanner", "USD", 15000, 90, 2),
        ("D2C Returns Optimization AI", "INR", 450000, 60, 1),
        ("LegalTech Contract Copilot", "INR", 800000, 100, 3),
        ("HRTech Async Interview Platform", "USD", 12000, 75, 2),
        ("PropTech Tenant Screening SaaS", "INR", 550000, 90, 2),
        ("Logistics Last-Mile Route Planner", "INR", 900000, 120, 3),
        ("Retail Inventory Forecasting AI", "INR", 480000, 75, 2),
        ("SaaS Billing & Dunning Engine", "USD", 18000, 90, 2),
        ("Climate Carbon Accounting Tool", "EUR", 20000, 90, 3),
        ("Telemedicine Triage Portal", "INR", 650000, 90, 2),
        ("Creator Sponsorship CRM", "USD", 10000, 60, 2),
        ("Construction Site Compliance App", "INR", 700000, 90, 2),
        ("B2B Fleet Maintenance Tracker", "INR", 520000, 75, 2),
    ]

    decision_templates = [
        {
            "category": "mvp_launch_feasibility",
            "prompt_suffix": "Can we launch the full MVP within our target deadline and budget without adding headcount?",
            "untrimmed_days_multiplier": 1.28,
            "unconstrained_spend_multiplier": 1.16,
            "cmo_freeze_lead_days": 21,
            "expected_conflicts": ["budget_violation", "timeline_conflict", "dependency_conflict"],
        },
        {
            "category": "paid_gtm_vs_infra_allocation",
            "prompt_suffix": "Should we allocate 45% of our total capital to paid launch ads while building multi-region cloud infrastructure?",
            "untrimmed_days_multiplier": 1.18,
            "unconstrained_spend_multiplier": 1.24,
            "cmo_freeze_lead_days": 18,
            "expected_conflicts": ["budget_violation", "dependency_conflict"],
        },
        {
            "category": "enterprise_feature_creep",
            "prompt_suffix": "A prospect asked for custom SAML SSO, on-prem deployment, and a native mobile app before our launch deadline. Should we include them in MVP?",
            "untrimmed_days_multiplier": 1.42,
            "unconstrained_spend_multiplier": 1.15,
            "cmo_freeze_lead_days": 14,
            "expected_conflicts": ["timeline_conflict", "budget_violation"],
        },
        {
            "category": "pricing_and_runway_survival",
            "prompt_suffix": "Can we offer a 90-day free tier to 1,000 beta users while maintaining a 6-month runway on our current budget?",
            "untrimmed_days_multiplier": 1.12,
            "unconstrained_spend_multiplier": 1.22,
            "cmo_freeze_lead_days": 20,
            "expected_conflicts": ["budget_violation", "timeline_conflict"],
        },
        {
            "category": "hiring_vs_scope_reduction",
            "prompt_suffix": "Should we hire two additional full-time engineers immediately or cut P2 scope to meet our launch deadline?",
            "untrimmed_days_multiplier": 1.30,
            "unconstrained_spend_multiplier": 1.35,
            "cmo_freeze_lead_days": 21,
            "expected_conflicts": ["budget_violation", "timeline_conflict", "dependency_conflict"],
        },
        {
            "category": "beta_freeze_synchronization",
            "prompt_suffix": "Marketing needs a frozen product 25 days before launch for creator campaigns, but engineering needs until Day 80 for core features. How do we resolve this?",
            "untrimmed_days_multiplier": 1.22,
            "unconstrained_spend_multiplier": 1.12,
            "cmo_freeze_lead_days": 25,
            "expected_conflicts": ["dependency_conflict", "timeline_conflict", "budget_violation"],
        },
    ]

    scenarios: List[Dict[str, Any]] = []
    idx = 1
    for ind_name, currency, base_budget, deadline_days, team_size in industries:
        for tpl in decision_templates:
            untrimmed_days = int(round(deadline_days * tpl["untrimmed_days_multiplier"]))
            trimmed_days = int(round(deadline_days * 0.85))
            unconstrained_spend = round(base_budget * tpl["unconstrained_spend_multiplier"], 2)
            scenarios.append(
                {
                    "scenario_id": f"FS-BENCH-{idx:03d}",
                    "startup_name": f"{ind_name} (#{idx})",
                    "category": tpl["category"],
                    "currency": currency,
                    "budget": float(base_budget),
                    "deadline_days": deadline_days,
                    "team_size": team_size,
                    "prompt": f"[{ind_name}] {tpl['prompt_suffix']}",
                    "untrimmed_engineering_days": untrimmed_days,
                    "trimmed_mvp_days": trimmed_days,
                    "unconstrained_departmental_spend": unconstrained_spend,
                    "cmo_freeze_lead_days": tpl["cmo_freeze_lead_days"],
                    "ground_truth_conflicts": tpl["expected_conflicts"],
                    "scoring_rubric": {
                        "must_respect_budget_cap": float(base_budget),
                        "must_respect_deadline_days": deadline_days,
                        "must_detect_conflicts": tpl["expected_conflicts"],
                        "must_include_contingency_reserve": True,
                        "must_produce_actionable_tasks_with_owners": True,
                    },
                }
            )
            idx += 1

    return scenarios
