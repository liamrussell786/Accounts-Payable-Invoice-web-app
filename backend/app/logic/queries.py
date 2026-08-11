"""Supplier Query Log ageing.

Source of truth: Supplier Query Log column J (Days Open) and its
conditional formatting rule (status Open AND days open > 5 -> red flag).
    =IF(Status="Open", TODAY()-DateRaised, DateResolved-DateRaised)

The "5 days" threshold was hardcoded independently here AND in Approval
Routing in the workbook — both now read the single Config.staleness_days
value instead (see app/logic/decisions.py's is_stale, which uses the same
config key for the equivalent decision-pending threshold).
"""

from datetime import date

from app.models.query import QueryStatus


def days_open(date_raised: date, date_resolved: date | None, today: date) -> int:
    end = date_resolved if date_resolved is not None else today
    return (end - date_raised).days


def is_sla_breached(status: QueryStatus, date_raised: date, today: date, staleness_days: int) -> bool:
    if status != QueryStatus.OPEN:
        return False
    return days_open(date_raised, None, today) > staleness_days
