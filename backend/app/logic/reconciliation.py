"""Supplier statement vs ledger reconciliation.

Source of truth: Creditor Reconciliation columns E-K.
    E  Found in Ledger?   = IFERROR(MATCH(StmtInvNo, LedgerInvoiceNos, 0)>0, "No") else "No"
    I  Timing Difference  = IF(NotFound, "N/A", IF(StmtDate<>LedgerDate, "Y", "N"))
    J  Balance Mismatch   = IF(NotFound, "N/A", IF(ABS(StmtAmt-LedgerAmt)>0.01, "Y", "N"))

Matching is keyed purely on invoice number, same gap the spreadsheet audit
flagged (no fuzzy/alternate-reference matching) — noted there as a good
candidate for the "AI-assisted" feature set later, not fixed here.
"""

from datetime import date
from decimal import Decimal

BALANCE_MISMATCH_THRESHOLD = Decimal("0.01")


def found_in_ledger(statement_invoice_no: str, ledger_invoice_numbers: list[str]) -> bool:
    return statement_invoice_no in ledger_invoice_numbers


def timing_difference(statement_date: date, ledger_date: date) -> bool:
    """Only meaningful when found_in_ledger() is True — call sites should
    gate on that first, exactly as the workbook's IF(NotFound,"N/A",...) does."""
    return statement_date != ledger_date


def balance_mismatch(
    statement_amount: Decimal,
    ledger_amount: Decimal,
    threshold: Decimal = BALANCE_MISMATCH_THRESHOLD,
) -> bool:
    """Only meaningful when found_in_ledger() is True."""
    return abs(statement_amount - ledger_amount) > threshold
