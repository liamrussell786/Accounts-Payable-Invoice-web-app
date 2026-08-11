from datetime import date

from app.logic.flags import check_currency, is_missing_po, is_missing_receipt, is_overdue
from app.logic.matching import MatchResult


def test_missing_po_when_blank():
    assert is_missing_po(None) is True
    assert is_missing_po("") is True


def test_not_missing_po_when_present():
    assert is_missing_po("PO-1001") is False


def test_missing_receipt_when_nothing_received_against_valid_po():
    assert is_missing_receipt("PO-1", qty_ordered=100, qty_received=0) is True


def test_missing_receipt_false_when_no_po():
    # can't be "missing receipt" if there was never a PO to receipt against
    assert is_missing_receipt(None, qty_ordered=100, qty_received=0) is False


def test_missing_receipt_false_when_nothing_was_ordered():
    assert is_missing_receipt("PO-1", qty_ordered=0, qty_received=0) is False
    assert is_missing_receipt("PO-1", qty_ordered=None, qty_received=0) is False


def test_missing_receipt_false_when_partially_received():
    # a partial receipt is a QUANTITY MISMATCH, not a missing receipt
    assert is_missing_receipt("PO-1", qty_ordered=100, qty_received=40) is False


def test_missing_receipt_false_when_fully_received():
    assert is_missing_receipt("PO-1", qty_ordered=100, qty_received=100) is False


def test_currency_match():
    assert check_currency("GBP", "GBP") == MatchResult.MATCH


def test_currency_mismatch():
    assert check_currency("USD", "GBP") == MatchResult.MISMATCH


def test_overdue_when_due_date_in_past():
    assert is_overdue(date(2026, 1, 1), today=date(2026, 1, 2)) is True


def test_not_overdue_when_due_date_today():
    assert is_overdue(date(2026, 1, 2), today=date(2026, 1, 2)) is False


def test_not_overdue_when_due_date_in_future():
    assert is_overdue(date(2026, 1, 3), today=date(2026, 1, 2)) is False
