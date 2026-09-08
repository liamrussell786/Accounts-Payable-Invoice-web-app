from datetime import date, datetime

from app.logic.decisions import (
    DecisionRecord,
    days_pending,
    days_to_decision,
    get_current_decision,
    is_stale,
)
from app.models.decision import DecisionType

INVOICE_DATE = date(2026, 7, 1)


def test_current_decision_none_when_no_decisions():
    assert get_current_decision([]) is None


def test_current_decision_single():
    d = DecisionRecord(DecisionType.APPROVED, date(2026, 7, 5))
    assert get_current_decision([d]) is d


def test_current_decision_picks_latest_by_date():
    older = DecisionRecord(DecisionType.SENT_BACK_FOR_QUERY, date(2026, 7, 3))
    newer = DecisionRecord(DecisionType.APPROVED, date(2026, 7, 10))
    assert get_current_decision([older, newer]) is newer
    assert get_current_decision([newer, older]) is newer  # order-independent


def test_same_day_decisions_use_server_timestamp_before_id():
    morning = DecisionRecord(DecisionType.APPROVED, date(2026, 7, 5), id=3,
                             created_at=datetime(2026, 7, 5, 9))
    afternoon = DecisionRecord(DecisionType.REJECTED, date(2026, 7, 5), id=2,
                               created_at=datetime(2026, 7, 5, 15))
    assert get_current_decision([afternoon, morning]) is afternoon
    assert get_current_decision([morning, afternoon]) is afternoon


def test_equal_date_and_timestamp_use_id_regardless_of_input_order():
    approved = DecisionRecord(DecisionType.APPROVED, date(2026, 7, 5), id=1)
    rejected = DecisionRecord(DecisionType.REJECTED, date(2026, 7, 5), id=2)
    assert get_current_decision([rejected, approved]) is rejected
    assert get_current_decision([approved, rejected]) is rejected


def test_days_to_decision():
    assert days_to_decision(INVOICE_DATE, date(2026, 7, 4)) == 3


def test_days_pending():
    assert days_pending(INVOICE_DATE, today=date(2026, 7, 8)) == 7


def test_not_stale_when_a_decision_exists_even_if_old():
    decision = DecisionRecord(DecisionType.APPROVED, date(2026, 7, 2))
    assert (
        is_stale(decision, INVOICE_DATE, today=date(2026, 8, 1), staleness_days=5) is False
    )


def test_not_stale_when_pending_within_threshold():
    assert (
        is_stale(None, INVOICE_DATE, today=date(2026, 7, 5), staleness_days=5) is False
    )  # exactly 4 days pending


def test_stale_boundary_at_exactly_threshold_is_not_stale():
    # workbook rule is strictly ">5", so exactly 5 days pending is NOT stale
    assert (
        is_stale(None, INVOICE_DATE, today=date(2026, 7, 6), staleness_days=5) is False
    )  # exactly 5 days pending


def test_stale_when_pending_beyond_threshold():
    assert (
        is_stale(None, INVOICE_DATE, today=date(2026, 7, 7), staleness_days=5) is True
    )  # 6 days pending
