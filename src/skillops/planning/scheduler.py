from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from skillops.core.exceptions import ValidationError
from skillops.core.utils import week_start


class Scheduler:
    """
    Purpose: Allocate ordered module hours continuously across working weeks respecting weekly capacity and blackout weeks.
    Inputs: None (stateless scheduling engine).
    Outputs: Scheduler producing start/end dates and summary metrics.
    """

    def schedule(
        self,
        modules: list[dict[str, Any]],
        start_date: date,
        weekly_hours: float,
        blackout_weeks: set[date] | None = None,
        capacity_overrides: dict[date, float] | None = None,
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """
        Purpose: Map prerequisite-ordered modules onto calendar weeks given weekly study capacity and optional overrides.
        Inputs: modules (list[dict]), start_date (date), weekly_hours (float > 0), blackout_weeks, capacity_overrides.
        Outputs: tuple[list[dict], dict] containing per-module date assignments and overall schedule summary.
        """
        if weekly_hours <= 0:
            raise ValidationError("weekly_hours must be positive")
        blackout_weeks = set(blackout_weeks or set())
        capacity_overrides = dict(capacity_overrides or {})
        current_week = week_start(start_date)
        used_in_week = 0.0
        results: list[dict[str, Any]] = []
        last_end: date | None = None
        total_hours = 0.0

        for module in modules:
            duration = float(module.get("duration_hours", 0) or 0)
            remaining = float(module.get("remaining_hours", duration) or 0)
            if remaining <= 0:
                continue
            total_hours += remaining
            module_start: date | None = None
            guard = 0
            while remaining > 1e-9:
                guard += 1
                if guard > 10000:
                    raise RuntimeError("Scheduler did not converge")
                capacity = capacity_overrides.get(current_week, weekly_hours)
                if current_week in blackout_weeks:
                    capacity = 0.0
                if capacity <= 0 or used_in_week >= capacity - 1e-9:
                    current_week = current_week + timedelta(days=7)
                    used_in_week = 0.0
                    continue
                available = capacity - used_in_week
                take = min(remaining, available)
                if module_start is None:
                    module_start = max(current_week, start_date)
                used_in_week += take
                remaining -= take
                if remaining <= 1e-9:
                    module_end = max(current_week + timedelta(days=4), module_start)
                    last_end = module_end
                    results.append(
                        {
                            "module_id": module["module_id"],
                            "planned_start": module_start.isoformat(),
                            "planned_end": module_end.isoformat(),
                            "planned_hours": duration,
                            "remaining_hours": float(module.get("remaining_hours", duration) or 0),
                            "scheduled_hours": float(module.get("remaining_hours", duration) or 0),
                        }
                    )
        weeks_used = 0
        if last_end:
            weeks_used = ((last_end - start_date).days // 7) + 1
        return results, {
            "start_date": start_date.isoformat(),
            "end_date": last_end.isoformat() if last_end else None,
            "weeks_used": weeks_used,
            "total_hours": round(total_hours, 2),
            "weekly_hours": weekly_hours,
        }

    def normalize(
        self, schedule: list[dict[str, Any]], start_date: date, weekly_hours: float
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """
        Purpose: Remove visual date overlaps between consecutive modules on weekdays while preserving planned end dates.
        Inputs: schedule (list[dict]), start_date (date), weekly_hours (float).
        Outputs: tuple[list[dict], dict] normalized schedule rows and updated summary metrics.
        """
        previous_end: date | None = None
        for row in schedule:
            row_start = date.fromisoformat(row["planned_start"])
            row_end = date.fromisoformat(row["planned_end"])
            if previous_end and row_start <= previous_end:
                row_start = previous_end + timedelta(days=1)
            if row_start.weekday() >= 5:
                row_start = row_start + timedelta(days=7 - row_start.weekday())
            if row_end < row_start:
                row_end = row_start
            row["planned_start"] = row_start.isoformat()
            row["planned_end"] = row_end.isoformat()
            previous_end = row_end
        last_end = date.fromisoformat(schedule[-1]["planned_end"]) if schedule else None
        weeks_used = ((last_end - start_date).days // 7) + 1 if last_end else 0
        return schedule, {
            "start_date": start_date.isoformat(),
            "end_date": last_end.isoformat() if last_end else None,
            "weeks_used": weeks_used,
            "total_hours": round(sum(float(row["scheduled_hours"]) for row in schedule), 2),
            "weekly_hours": weekly_hours,
        }
