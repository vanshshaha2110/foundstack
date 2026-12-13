import math
from datetime import date, datetime, timedelta
from typing import Dict, List, Any, Set
from app.schemas.common import TimelineEstimateRequest, TimelineEstimateResult, TimelineTaskInput


def _validate_dependencies_and_detect_cycles(tasks: List[TimelineTaskInput]) -> None:
    task_map = {t.id: t for t in tasks}
    if len(task_map) != len(tasks):
        raise ValueError("Duplicate task IDs detected in timeline input.")

    for t in tasks:
        for dep in t.dependencies:
            if dep not in task_map:
                raise ValueError(f"Task '{t.id}' references unknown dependency '{dep}'.")
            if dep == t.id:
                raise ValueError(f"Task '{t.id}' cannot depend on itself.")

    visited: Set[str] = set()
    visiting: Set[str] = set()

    def dfs(node_id: str) -> None:
        visiting.add(node_id)
        for dep_id in task_map[node_id].dependencies:
            if dep_id in visiting:
                raise ValueError(f"Circular dependency detected involving task '{node_id}' and '{dep_id}'.")
            if dep_id not in visited:
                dfs(dep_id)
        visiting.remove(node_id)
        visited.add(node_id)

    for t in tasks:
        if t.id not in visited:
            dfs(t.id)


def estimate_timeline(request: TimelineEstimateRequest) -> TimelineEstimateResult:
    """Deterministic timeline estimator accounting for team size, focus factor, dependencies, and calendar conversion."""
    if request.deadline_days <= 0:
        raise ValueError("deadline_days must be greater than 0.")
    if request.team_size <= 0:
        raise ValueError("team_size must be at least 1.")
    if not request.tasks:
        raise ValueError("At least one task is required for timeline estimation.")

    _validate_dependencies_and_detect_cycles(request.tasks)

    start_dt = (
        datetime.fromisoformat(request.start_date_iso).date()
        if request.start_date_iso
        else date.today()
    )

    total_person_days = round(sum(t.estimated_person_days for t in request.tasks), 2)
    mvp_critical_person_days = round(
        sum(t.estimated_person_days for t in request.tasks if t.is_mvp_critical), 2
    )

    # Effective daily team throughput in person-days per calendar day:
    # Account for productive_days_per_week / 7 and focus_factor, plus Brooks's Law coordination overhead
    coordination_efficiency = 1.0 if request.team_size == 1 else max(0.72, 1.0 - (0.04 * (request.team_size - 1)))
    calendar_ratio = request.productive_days_per_week / 7.0
    effective_daily_capacity = round(
        request.team_size * request.focus_factor * coordination_efficiency * calendar_ratio,
        3,
    )

    single_dev_daily_capacity = max(0.25, request.focus_factor * calendar_ratio)

    def _task_cal_days(t_obj: TimelineTaskInput) -> float:
        denom = effective_daily_capacity if t_obj.can_parallelize else single_dev_daily_capacity
        return t_obj.estimated_person_days / max(0.2, denom)

    # Critical path minimum duration (longest chain of sequential dependencies in calendar days)
    task_map = {t.id: t for t in request.tasks}
    earliest_finish_cal_days: Dict[str, float] = {}

    def get_chain_cal_days(tid: str) -> float:
        if tid in earliest_finish_cal_days:
            return earliest_finish_cal_days[tid]
        t_obj = task_map[tid]
        dep_max = max((get_chain_cal_days(d) for d in t_obj.dependencies), default=0.0)
        val = dep_max + _task_cal_days(t_obj)
        earliest_finish_cal_days[tid] = val
        return val

    for t in request.tasks:
        get_chain_cal_days(t.id)

    critical_path_calendar_days = math.ceil(max(earliest_finish_cal_days.values(), default=0.0))

    capacity_calendar_days_untrimmed = math.ceil(total_person_days / max(0.2, effective_daily_capacity))
    estimated_calendar_days_untrimmed = max(
        critical_path_calendar_days, capacity_calendar_days_untrimmed
    )

    capacity_calendar_days_trimmed = math.ceil(
        mvp_critical_person_days / max(0.2, effective_daily_capacity)
    )
    # Trimmed critical path only across mvp_critical tasks
    trimmed_finish: Dict[str, float] = {}

    def get_trimmed_chain(tid: str) -> float:
        if tid in trimmed_finish:
            return trimmed_finish[tid]
        t_obj = task_map[tid]
        own_days = _task_cal_days(t_obj) if t_obj.is_mvp_critical else 0.0
        dep_max = max((get_trimmed_chain(d) for d in t_obj.dependencies), default=0.0)
        trimmed_finish[tid] = dep_max + own_days
        return trimmed_finish[tid]

    for t in request.tasks:
        get_trimmed_chain(t.id)

    trimmed_cp_calendar = math.ceil(max(trimmed_finish.values(), default=0.0))
    estimated_calendar_days_mvp_trimmed = max(trimmed_cp_calendar, capacity_calendar_days_trimmed)

    is_feasible = estimated_calendar_days_untrimmed <= request.deadline_days
    is_trimmed_feasible = estimated_calendar_days_mvp_trimmed <= request.deadline_days
    overrun_days = max(0, estimated_calendar_days_untrimmed - request.deadline_days)
    slack_days = max(0, request.deadline_days - estimated_calendar_days_mvp_trimmed)

    end_untrimmed = start_dt + timedelta(days=estimated_calendar_days_untrimmed)
    end_trimmed = start_dt + timedelta(days=estimated_calendar_days_mvp_trimmed)
    target_deadline_dt = start_dt + timedelta(days=request.deadline_days)

    milestones: List[Dict[str, Any]] = []
    running_offset = 0
    for t in request.tasks:
        dur_cal = max(
            1,
            math.ceil(t.estimated_person_days / max(0.25, effective_daily_capacity)),
        )
        m_start = start_dt + timedelta(days=running_offset)
        m_end = m_start + timedelta(days=dur_cal)
        running_offset += dur_cal
        milestones.append(
            {
                "task_id": t.id,
                "title": t.title,
                "owner_role": t.owner_role,
                "estimated_person_days": t.estimated_person_days,
                "estimated_calendar_days": dur_cal,
                "is_mvp_critical": t.is_mvp_critical,
                "dependencies": t.dependencies,
                "proposed_start_date": m_start.isoformat(),
                "proposed_end_date": m_end.isoformat(),
            }
        )

    schedule_conflicts: List[str] = []
    if not is_feasible:
        schedule_conflicts.append(
            f"Unconstrained scope requires {estimated_calendar_days_untrimmed} calendar days "
            f"({total_person_days} developer-days across {request.team_size} developers), "
            f"exceeding the {request.deadline_days}-day launch deadline by {overrun_days} days."
        )
    if not is_feasible and is_trimmed_feasible:
        schedule_conflicts.append(
            f"Deferring non-critical post-MVP tasks reduces schedule from {estimated_calendar_days_untrimmed} days "
            f"to {estimated_calendar_days_mvp_trimmed} calendar days, fitting within the {request.deadline_days}-day deadline "
            f"with {slack_days} days of QA/launch buffer."
        )
    elif not is_trimmed_feasible:
        schedule_conflicts.append(
            f"Even with only MVP-critical tasks ({estimated_calendar_days_mvp_trimmed} days), "
            f"the schedule exceeds {request.deadline_days} days. Increase developer capacity or further reduce scope."
        )

    assumptions = [
        f"Team size: {request.team_size} developer(s) working {request.productive_days_per_week} days/week at {int(request.focus_factor * 100)}% focus factor.",
        f"Effective team delivery velocity: {effective_daily_capacity} person-days per calendar day (incorporating coordination overhead).",
        "Estimated durations are engineering planning projections and not guaranteed delivery dates.",
    ]

    return TimelineEstimateResult(
        deadline_days=request.deadline_days,
        team_size=request.team_size,
        total_person_days=total_person_days,
        effective_daily_team_capacity=effective_daily_capacity,
        estimated_calendar_days_untrimmed=estimated_calendar_days_untrimmed,
        estimated_calendar_days_mvp_trimmed=estimated_calendar_days_mvp_trimmed,
        is_feasible_within_deadline=is_feasible,
        is_mvp_trimmed_feasible=is_trimmed_feasible,
        schedule_overrun_days=overrun_days,
        slack_days=slack_days,
        proposed_start_date=start_dt.isoformat(),
        proposed_end_date_untrimmed=end_untrimmed.isoformat(),
        proposed_end_date_trimmed=end_trimmed.isoformat(),
        target_deadline_date=target_deadline_dt.isoformat(),
        milestones=milestones,
        schedule_conflicts=schedule_conflicts,
        assumptions=assumptions,
    )
