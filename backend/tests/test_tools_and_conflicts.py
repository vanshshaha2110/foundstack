import pytest
from app.schemas.common import (
    BudgetCalculationRequest,
    BudgetExpenseItem,
    TimelineEstimateRequest,
    TimelineTaskInput,
)
from app.tools.budget_calculator import calculate_budget, format_currency
from app.tools.timeline_estimator import estimate_timeline


def test_deterministic_budget_calculator():
    assert format_currency(500000, "INR") == "₹5,00,000"
    assert format_currency(15000, "USD") == "$15,000"

    req = BudgetCalculationRequest(
        total_budget=500000,
        currency="INR",
        expense_items=[
            BudgetExpenseItem(name="Engineering", category="engineering", amount=225000),
            BudgetExpenseItem(
                name="Cloud Infra",
                category="infrastructure",
                amount=20000,
                is_recurring_monthly=True,
                months=3,
            ),
            BudgetExpenseItem(name="Paid Ads Campaign", category="marketing", amount=210000),
            BudgetExpenseItem(name="Legal & Ops", category="legal_ops", amount=75000),
        ],
    )
    res = calculate_budget(req)
    assert res.total_budget == 500000
    assert res.total_proposed_spend == 570000
    assert res.overrun_amount == 70000
    assert res.remaining_budget == -70000
    assert res.is_within_budget is False
    assert res.category_totals["infrastructure"] == 60000
    assert len(res.scenarios) == 2
    assert res.scenarios[1]["fits_budget"] is True
    assert len(res.warnings) >= 1


def test_deterministic_timeline_estimator_and_cycle_detection():
    req = TimelineEstimateRequest(
        deadline_days=90,
        team_size=2,
        productive_days_per_week=5,
        focus_factor=0.80,
        tasks=[
            TimelineTaskInput(
                id="t1",
                title="Core Foundation",
                owner_role="cto",
                estimated_person_days=20.0,
                dependencies=[],
                is_mvp_critical=True,
            ),
            TimelineTaskInput(
                id="t2",
                title="Primary MVP Workflow",
                owner_role="cto",
                estimated_person_days=45.0,
                dependencies=["t1"],
                is_mvp_critical=True,
            ),
            TimelineTaskInput(
                id="t3",
                title="Post-MVP Native Mobile App",
                owner_role="cto",
                estimated_person_days=48.0,
                dependencies=["t2"],
                is_mvp_critical=False,
            ),
        ],
    )
    res = estimate_timeline(req)
    assert res.total_person_days == 113.0
    assert res.estimated_calendar_days_untrimmed > 90
    assert res.is_feasible_within_deadline is False
    assert res.estimated_calendar_days_mvp_trimmed <= 90
    assert res.is_mvp_trimmed_feasible is True
    assert len(res.schedule_conflicts) >= 1

    # Circular dependency check must raise ValueError
    with pytest.raises(ValueError, match="Circular dependency"):
        estimate_timeline(
            TimelineEstimateRequest(
                deadline_days=90,
                team_size=2,
                tasks=[
                    TimelineTaskInput(
                        id="a",
                        title="Task A",
                        estimated_person_days=10.0,
                        dependencies=["b"],
                    ),
                    TimelineTaskInput(
                        id="b",
                        title="Task B",
                        estimated_person_days=10.0,
                        dependencies=["a"],
                    ),
                ],
            )
        )
