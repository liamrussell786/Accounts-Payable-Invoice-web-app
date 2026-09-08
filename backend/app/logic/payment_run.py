"""Payment run eligibility.

Source of truth: Payment Run Builder's supplier-summary and detail-table
criteria (SUMIFS/COUNTIFS conditions):
    Decision Status = "Approved" AND Due Date <= TODAY() + cutoff_days

The web app additionally requires the full approval tier, including separate
owner sign-off where applicable. Currency totals are grouped in the API.
"""

from datetime import date, timedelta

from app.logic.decisions import DecisionRecord
from app.models.decision import DecisionType


def is_payable(
    current_decision: DecisionRecord | None,
    due_date: date,
    today: date,
    cutoff_days: int,
    *,
    approval_complete: bool,
) -> bool:
    if (
        not approval_complete
        or current_decision is None
        or current_decision.decision != DecisionType.APPROVED
    ):
        return False
    return due_date <= today + timedelta(days=cutoff_days)
