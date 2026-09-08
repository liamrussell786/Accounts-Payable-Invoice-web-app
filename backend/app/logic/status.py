"""The single most important piece of business logic in the whole system:
collapsing every exception check into one prioritised task for a human.

Source of truth: Triage Output column S (Status), a 6-way nested IFS.
Priority order (first match wins) is a deliberate business rule, not an
implementation detail — duplicates and missing documentation outrank value
disputes, which outrank routine review:

    1. Duplicate Check = DUPLICATE      -> Hold — Duplicate Suspected
    2. Missing PO                       -> Escalate — No PO
       Incomplete PO fields             -> Escalate — Incomplete PO Data
    3. Currency Check = MISMATCH        -> Escalate — Currency Mismatch
    4. Price Match = MISMATCH           -> Query — Price Mismatch
    5. Qty Match = MISMATCH             -> Query — Qty Mismatch
    6. (none of the above)              -> Ready for Review

This function never returns anything resembling "Approved" — that word may
only ever come from a row in the decisions table, typed by a named human.
Preserving that boundary is the whole point of the workbook's design, and
of this port.
"""

from dataclasses import dataclass
from enum import Enum

from app.logic.matching import MatchResult


class TriageStatus(str, Enum):
    HOLD_DUPLICATE = "Hold — Duplicate Suspected"
    ESCALATE_NO_PO = "Escalate — No PO"
    ESCALATE_INCOMPLETE_PO = "Escalate — Incomplete PO Data"
    ESCALATE_CURRENCY_MISMATCH = "Escalate — Currency Mismatch"
    QUERY_PRICE_MISMATCH = "Query — Price Mismatch"
    QUERY_QTY_MISMATCH = "Query — Qty Mismatch"
    READY_FOR_REVIEW = "Ready for Review"


@dataclass(frozen=True)
class TriageFlags:
    is_duplicate: bool
    is_missing_po: bool
    currency_match: MatchResult
    price_match: MatchResult
    qty_match: MatchResult
    is_incomplete_po: bool = False


def classify_status(flags: TriageFlags) -> TriageStatus:
    if flags.is_duplicate:
        return TriageStatus.HOLD_DUPLICATE
    if flags.is_missing_po:
        return TriageStatus.ESCALATE_NO_PO
    if flags.is_incomplete_po:
        return TriageStatus.ESCALATE_INCOMPLETE_PO
    if flags.currency_match is MatchResult.MISMATCH:
        return TriageStatus.ESCALATE_CURRENCY_MISMATCH
    if flags.price_match is MatchResult.MISMATCH:
        return TriageStatus.QUERY_PRICE_MISMATCH
    if flags.qty_match is MatchResult.MISMATCH:
        return TriageStatus.QUERY_QTY_MISMATCH
    return TriageStatus.READY_FOR_REVIEW
