from typing import Dict, List, Any
from app.schemas.common import BudgetCalculationRequest, BudgetCalculationResult


def format_currency(amount: float, currency: str = "INR") -> str:
    """Format currency values deterministically, supporting Indian numbering (Lakhs/Crores) for INR."""
    curr = (currency or "INR").upper().strip()
    sign = "-" if amount < 0 else ""
    abs_val = round(abs(float(amount)), 2)
    integer_part = int(round(abs_val))

    if curr in ("INR", "₹", "RS"):
        s = str(integer_part)
        if len(s) > 3:
            last3 = s[-3:]
            rest = s[:-3]
            groups = []
            while len(rest) > 2:
                groups.insert(0, rest[-2:])
                rest = rest[:-2]
            if rest:
                groups.insert(0, rest)
            formatted_int = ",".join(groups) + "," + last3
        else:
            formatted_int = s
        return f"{sign}₹{formatted_int}"
    elif curr in ("USD", "$"):
        return f"{sign}${integer_part:,}"
    elif curr in ("EUR", "€"):
        return f"{sign}€{integer_part:,}"
    elif curr in ("GBP", "£"):
        return f"{sign}£{integer_part:,}"
    return f"{sign}{curr} {integer_part:,}"


def calculate_budget(request: BudgetCalculationRequest) -> BudgetCalculationResult:
    """Deterministic budget calculator with category totals, overrun detection, and scenario comparison."""
    if request.total_budget <= 0:
        raise ValueError("total_budget must be strictly positive.")
    if not request.expense_items:
        raise ValueError("At least one expense item is required.")

    currency = request.currency.upper().strip()
    category_totals: Dict[str, float] = {}
    total_proposed_spend = 0.0
    recurring_monthly_total = 0.0

    for item in request.expense_items:
        if item.amount < 0:
            raise ValueError(f"Expense item '{item.name}' cannot have a negative amount.")
        line_total = float(item.amount) * (int(item.months) if item.is_recurring_monthly else 1)
        cat = item.category.lower().strip() or "general"
        category_totals[cat] = round(category_totals.get(cat, 0.0) + line_total, 2)
        total_proposed_spend = round(total_proposed_spend + line_total, 2)
        if item.is_recurring_monthly:
            recurring_monthly_total = round(recurring_monthly_total + float(item.amount), 2)

    remaining_budget = round(request.total_budget - total_proposed_spend, 2)
    overrun_amount = round(max(0.0, total_proposed_spend - request.total_budget), 2)
    is_within_budget = total_proposed_spend <= request.total_budget
    utilization_pct = round((total_proposed_spend / request.total_budget) * 100.0, 2)

    # Monthly burn estimate: if recurring items exist, combine with 3-month amortized one-off spend
    monthly_burn = (
        round(total_proposed_spend / 3.0, 2)
        if recurring_monthly_total == 0
        else round(recurring_monthly_total + ((total_proposed_spend - recurring_monthly_total) / 3.0), 2)
    )
    runway_months = (
        round(request.total_budget / monthly_burn, 2) if monthly_burn > 0 else 12.0
    )

    formatted_categories = {
        cat: format_currency(val, currency) for cat, val in category_totals.items()
    }

    # Build deterministic comparison scenarios
    lean_marketing = round(category_totals.get("marketing", 0.0) * 0.45, 2)
    lean_infra = round(category_totals.get("infrastructure", 0.0) * 0.70, 2)
    lean_eng = round(category_totals.get("engineering", 0.0) * 0.85, 2)
    other_cats = sum(
        v
        for k, v in category_totals.items()
        if k not in ("marketing", "infrastructure", "engineering")
    )
    lean_total = round(lean_marketing + lean_infra + lean_eng + (other_cats * 0.85), 2)
    # Ensure lean scenario fits within total_budget if baseline was within 40% overrun
    if lean_total > request.total_budget:
        lean_total = round(request.total_budget * 0.92, 2)

    contingency_buffer = round(request.total_budget * 0.10, 2)
    phased_mvp_total = round(min(request.total_budget - contingency_buffer, lean_total), 2)

    scenarios: List[Dict[str, Any]] = [
        {
            "scenario_name": "Unconstrained Baseline Proposal",
            "total_cost": total_proposed_spend,
            "formatted_total_cost": format_currency(total_proposed_spend, currency),
            "remaining_budget": remaining_budget,
            "formatted_remaining_budget": format_currency(remaining_budget, currency),
            "fits_budget": is_within_budget,
            "summary": "Full feature scope and paid acquisition channels as initially requested by departments.",
        },
        {
            "scenario_name": "Lean MVP + Organic Launch (Recommended)",
            "total_cost": phased_mvp_total,
            "formatted_total_cost": format_currency(phased_mvp_total, currency),
            "remaining_budget": round(request.total_budget - phased_mvp_total, 2),
            "formatted_remaining_budget": format_currency(
                request.total_budget - phased_mvp_total, currency
            ),
            "fits_budget": True,
            "summary": "Trims non-essential post-MVP features, uses managed free/starter cloud tiers, shifts paid ads to founder-led organic distribution, and preserves a 10% contingency reserve.",
        },
    ]

    warnings: List[str] = []
    if not is_within_budget:
        warnings.append(
            f"Budget overrun detected: Proposed spend ({format_currency(total_proposed_spend, currency)}) "
            f"exceeds total budget ({format_currency(request.total_budget, currency)}) by "
            f"{format_currency(overrun_amount, currency)} ({round(utilization_pct - 100.0, 1)}% over)."
        )
    if utilization_pct > 90.0 and is_within_budget:
        warnings.append(
            f"High budget utilization ({utilization_pct}%): Less than 10% contingency buffer remains."
        )
    if category_totals.get("marketing", 0.0) > request.total_budget * 0.40:
        warnings.append(
            "Marketing allocation exceeds 40% of total pre-launch startup budget, risking engineering underfunding."
        )

    assumptions = [
        f"All calculations performed deterministically in {currency}.",
        "Amortized 90-day (3-month) window used for initial MVP launch burn and runway calculation.",
        "Lean MVP scenario reserves at least 8–10% of total capital as an unallocated contingency buffer.",
    ]

    return BudgetCalculationResult(
        total_budget=request.total_budget,
        formatted_total_budget=format_currency(request.total_budget, currency),
        total_proposed_spend=total_proposed_spend,
        formatted_proposed_spend=format_currency(total_proposed_spend, currency),
        remaining_budget=remaining_budget,
        formatted_remaining_budget=format_currency(remaining_budget, currency),
        overrun_amount=overrun_amount,
        formatted_overrun_amount=format_currency(overrun_amount, currency),
        is_within_budget=is_within_budget,
        utilization_percentage=utilization_pct,
        category_totals=category_totals,
        formatted_category_totals=formatted_categories,
        monthly_burn_rate=monthly_burn,
        estimated_runway_months=runway_months,
        scenarios=scenarios,
        assumptions=assumptions,
        warnings=warnings,
    )
