from datetime import date
from decimal import Decimal

from app.logic.decisions import DecisionRecord
from app.logic.payment_run import is_payable
from app.models.decision import DecisionType

TODAY = date(2026, 8, 10)


def test_not_payable_when_no_decision():
    assert is_payable(None, due_date=date(2026, 8, 12), today=TODAY, cutoff_days=7, approval_complete=True) is False


def test_not_payable_when_rejected():
    d = DecisionRecord(DecisionType.REJECTED, date(2026, 8, 1))
    assert is_payable(d, due_date=date(2026, 8, 12), today=TODAY, cutoff_days=7, approval_complete=True) is False


def test_not_payable_when_sent_back_for_query():
    d = DecisionRecord(DecisionType.SENT_BACK_FOR_QUERY, date(2026, 8, 1))
    assert is_payable(d, due_date=date(2026, 8, 12), today=TODAY, cutoff_days=7, approval_complete=True) is False


def test_payable_when_approved_and_due_within_cutoff():
    d = DecisionRecord(DecisionType.APPROVED, date(2026, 8, 1))
    assert is_payable(d, due_date=date(2026, 8, 15), today=TODAY, cutoff_days=7, approval_complete=True) is True


def test_payable_when_approved_and_already_overdue():
    # an overdue-but-approved invoice is still payable -- arguably MORE urgent
    d = DecisionRecord(DecisionType.APPROVED, date(2026, 7, 1))
    assert is_payable(d, due_date=date(2026, 7, 20), today=TODAY, cutoff_days=7, approval_complete=True) is True


def test_not_payable_when_approved_but_due_date_beyond_cutoff():
    d = DecisionRecord(DecisionType.APPROVED, date(2026, 8, 1))
    assert is_payable(d, due_date=date(2026, 9, 1), today=TODAY, cutoff_days=7, approval_complete=True) is False


def test_payable_boundary_due_date_exactly_at_cutoff():
    d = DecisionRecord(DecisionType.APPROVED, date(2026, 8, 1))
    assert is_payable(d, due_date=date(2026, 8, 17), today=TODAY, cutoff_days=7, approval_complete=True) is True


def test_approved_decision_is_not_payable_without_complete_approvals():
    d = DecisionRecord(DecisionType.APPROVED, date(2026, 8, 1))
    assert not is_payable(d, TODAY, TODAY, 7, approval_complete=False)
