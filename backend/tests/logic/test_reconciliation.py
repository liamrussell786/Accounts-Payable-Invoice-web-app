from datetime import date
from decimal import Decimal

from app.logic.reconciliation import balance_mismatch, found_in_ledger, timing_difference

LEDGER_INVOICE_NOS = ["INV-2001", "INV-2002", "INV-2003"]


def test_found_in_ledger_true():
    assert found_in_ledger("INV-2002", LEDGER_INVOICE_NOS) is True


def test_found_in_ledger_false():
    assert found_in_ledger("INV-2099", LEDGER_INVOICE_NOS) is False


def test_no_timing_difference_when_dates_match():
    assert timing_difference(date(2026, 7, 1), date(2026, 7, 1)) is False


def test_timing_difference_when_dates_differ():
    assert timing_difference(date(2026, 7, 1), date(2026, 7, 9)) is True


def test_no_balance_mismatch_when_amounts_equal():
    assert balance_mismatch(Decimal("100.00"), Decimal("100.00")) is False


def test_no_balance_mismatch_within_threshold():
    # exactly at the 0.01 threshold is NOT a mismatch (workbook uses strictly >)
    assert balance_mismatch(Decimal("100.01"), Decimal("100.00")) is False


def test_balance_mismatch_beyond_threshold():
    assert balance_mismatch(Decimal("100.02"), Decimal("100.00")) is True


def test_balance_mismatch_direction_does_not_matter():
    assert balance_mismatch(Decimal("99.90"), Decimal("100.00")) is True
