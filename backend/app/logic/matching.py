"""Price and quantity matching against a PO line.

Source of truth: Triage Output columns I (Price Match) and J (Qty Match).
    =IF(PO="","N/A",IF(ABS(InvAmt-POAmt)<=(POAmt*Tolerance),"MATCH","MISMATCH"))
    =IF(PO="","N/A",IF(ABS(QtyOrd-QtyRecv)<=(QtyOrd*Tolerance),"MATCH","MISMATCH"))

Both gate on PO Number being present — not on PO Amount/Qty Ordered being
present — exactly as the workbook does, so a data-entry gap in one field
can't accidentally produce a false MATCH.

Tolerance is expressed as a fraction (0.0 = 0%, 0.02 = 2%), matching the
workbook's Rules!B5/B6 convention and the Config table's price_tolerance_pct
/ qty_tolerance_pct values.
"""

from decimal import Decimal
from enum import Enum


class MatchResult(str, Enum):
    MATCH = "MATCH"
    MISMATCH = "MISMATCH"
    NOT_APPLICABLE = "N/A"


def match_price(
    po_number: str | None,
    invoice_amount: Decimal,
    po_amount: Decimal | None,
    tolerance_pct: Decimal,
) -> MatchResult:
    """No PO on file -> N/A. Otherwise the invoice amount must fall within
    tolerance of the PO amount."""
    if not po_number or po_amount is None:
        return MatchResult.NOT_APPLICABLE
    variance_allowed = po_amount * tolerance_pct
    if abs(invoice_amount - po_amount) <= variance_allowed:
        return MatchResult.MATCH
    return MatchResult.MISMATCH


def match_qty(
    po_number: str | None,
    qty_ordered: int | None,
    qty_received: int | None,
    tolerance_pct: Decimal,
) -> MatchResult:
    """No PO on file -> N/A. Otherwise the received quantity must fall
    within tolerance of the ordered quantity."""
    if not po_number or qty_ordered is None:
        return MatchResult.NOT_APPLICABLE
    qty_received = qty_received or 0
    variance_allowed = Decimal(qty_ordered) * tolerance_pct
    if abs(Decimal(qty_ordered) - Decimal(qty_received)) <= variance_allowed:
        return MatchResult.MATCH
    return MatchResult.MISMATCH
