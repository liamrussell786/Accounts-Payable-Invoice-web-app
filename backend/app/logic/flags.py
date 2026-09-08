"""Simple boolean/flag checks. Each one mirrors a single Triage Output column.

Source of truth:
    L (Missing PO)      = IF(PO="","MISSING","OK")
    M (Missing Receipt) = IF(AND(PO<>"", QtyReceived=0, QtyOrdered>0),"MISSING RECEIPT","OK")
    N (Currency Check)  = IF(Currency=HomeCurrency,"MATCH","MISMATCH")
    P (Overdue Flag)    = IF(DueDate<TODAY(),"OVERDUE","OK")   -- independent of decision status
"""

from datetime import date
from decimal import Decimal

from app.logic.matching import MatchResult


def is_missing_po(po_number: str | None) -> bool:
    return not po_number or not po_number.strip()


def is_incomplete_po(
    po_number: str | None, po_amount: Decimal | None,
    qty_ordered: int | None, qty_received: int | None,
) -> bool:
    """A supplied PO needs amount and both quantities; zero is valid data."""
    return not is_missing_po(po_number) and any(
        value is None for value in (po_amount, qty_ordered, qty_received)
    )


def is_missing_receipt(
    po_number: str | None, qty_ordered: int | None, qty_received: int | None
) -> bool:
    """Goods were never receipted against a valid PO. Distinct from a
    quantity MISMATCH: this fires specifically when nothing at all has
    been received yet (qty_received == 0) while something was ordered."""
    if not po_number or not qty_ordered:
        return False
    return (qty_received or 0) == 0


def check_currency(currency_code: str, home_currency: str) -> MatchResult:
    return MatchResult.MATCH if currency_code == home_currency else MatchResult.MISMATCH


def is_overdue(due_date: date, today: date) -> bool:
    """Purely a date comparison, independent of decision status — an
    invoice can be simultaneously Approved and Overdue."""
    return due_date < today
