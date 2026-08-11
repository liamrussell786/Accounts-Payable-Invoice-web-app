"""Duplicate invoice detection — two independent signatures, either one
fires the flag. This is the one control implemented with real rigour in the
workbook, so it gets the same rigour here.

Source of truth: Triage Output column K (Duplicate Check).
    =IF(OR(
        COUNTIF(all_invoice_numbers, this_invoice_no) > 1,
        COUNTIFS(all_supplier, this_supplier, all_amount, this_amount, all_date, this_date) > 1
    ), "DUPLICATE", "OK")

Deliberately NOT a uniqueness constraint at the database level (see
invoices.invoice_no, which is indexed but not unique) — a duplicate is a
detection event for a human to resolve (Hold status), not a write that
should be rejected outright. Invoice number collisions are real-world
events (a supplier resubmitting, a genuine fraud attempt) that the app
needs to see, not silently prevent.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class InvoiceSignature:
    invoice_no: str
    supplier_id: int
    amount: Decimal
    invoice_date: date


def is_duplicate(candidate: InvoiceSignature, others: list[InvoiceSignature]) -> bool:
    """`others` must be every other invoice in the system EXCLUDING the
    candidate itself (by primary key, not by value — two invoices can be
    identical in every field and still be different rows)."""
    if any(o.invoice_no == candidate.invoice_no for o in others):
        return True
    return any(
        o.supplier_id == candidate.supplier_id
        and o.amount == candidate.amount
        and o.invoice_date == candidate.invoice_date
        for o in others
    )
