from datetime import date
from decimal import Decimal

from app.logic.duplicates import InvoiceSignature, is_duplicate

CANDIDATE = InvoiceSignature(
    invoice_no="INV-2001",
    supplier_id=1,
    amount=Decimal("500.00"),
    invoice_date=date(2026, 7, 1),
)


def test_no_duplicate_when_no_others():
    assert is_duplicate(CANDIDATE, []) is False


def test_no_duplicate_when_others_are_unrelated():
    others = [
        InvoiceSignature("INV-2002", 1, Decimal("100.00"), date(2026, 7, 2)),
        InvoiceSignature("INV-2003", 2, Decimal("500.00"), date(2026, 7, 1)),
    ]
    assert is_duplicate(CANDIDATE, others) is False


def test_duplicate_by_exact_invoice_number():
    others = [InvoiceSignature("INV-2001", 99, Decimal("1.00"), date(2020, 1, 1))]
    assert is_duplicate(CANDIDATE, others) is True


def test_duplicate_by_supplier_amount_and_date_even_with_different_invoice_number():
    others = [InvoiceSignature("INV-9999", 1, Decimal("500.00"), date(2026, 7, 1))]
    assert is_duplicate(CANDIDATE, others) is True


def test_not_duplicate_when_supplier_matches_but_amount_differs():
    others = [InvoiceSignature("INV-9999", 1, Decimal("500.01"), date(2026, 7, 1))]
    assert is_duplicate(CANDIDATE, others) is False


def test_not_duplicate_when_supplier_matches_but_date_differs():
    others = [InvoiceSignature("INV-9999", 1, Decimal("500.00"), date(2026, 7, 2))]
    assert is_duplicate(CANDIDATE, others) is False


def test_not_duplicate_when_amount_and_date_match_but_different_supplier():
    others = [InvoiceSignature("INV-9999", 2, Decimal("500.00"), date(2026, 7, 1))]
    assert is_duplicate(CANDIDATE, others) is False
