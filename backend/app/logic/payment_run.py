"""Payment run eligibility.

Source of truth: Payment Run Builder's supplier-summary and detail-table
criteria (SUMIFS/COUNTIFS conditions):
    Decision Status = "Approved" AND Due Date <= TODAY() + cutoff_days

Note this is genuinely the only gate the workbook applies — no currency
grouping, no value-tier check, nothing else. Documented in the spreadsheet
audit as a deliberate v1 simplification; carried forward unchanged here.
"""

from datetime import date, timedelta

from app.logic.decisions import DecisionRecord
from app.models.decision import DecisionType


def is_payable(
    current_decision: DecisionRecord | None,
    due_date: date,
    today: date,
    cutoff_days: int,
) -> bool:
    if current_decision is None or current_decision.decision != DecisionType.APPROVED:
        return False
    return due_date <= today + timedelta(days=cutoff_days)
