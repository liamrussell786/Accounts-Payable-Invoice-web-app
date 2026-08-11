from datetime import date

from app.logic.queries import days_open, is_sla_breached
from app.models.query import QueryStatus

RAISED = date(2026, 7, 1)


def test_days_open_while_still_open_counts_to_today():
    assert days_open(RAISED, None, today=date(2026, 7, 8)) == 7


def test_days_open_once_resolved_counts_to_resolution_not_today():
    assert days_open(RAISED, date(2026, 7, 5), today=date(2026, 8, 1)) == 4


def test_not_sla_breached_when_closed_no_matter_how_old():
    assert (
        is_sla_breached(QueryStatus.CLOSED, RAISED, today=date(2026, 9, 1), staleness_days=5)
        is False
    )


def test_not_sla_breached_when_open_within_threshold():
    assert (
        is_sla_breached(QueryStatus.OPEN, RAISED, today=date(2026, 7, 5), staleness_days=5)
        is False
    )  # 4 days open


def test_sla_boundary_at_exactly_threshold_is_not_breached():
    assert (
        is_sla_breached(QueryStatus.OPEN, RAISED, today=date(2026, 7, 6), staleness_days=5)
        is False
    )  # exactly 5 days open


def test_sla_breached_when_open_beyond_threshold():
    assert (
        is_sla_breached(QueryStatus.OPEN, RAISED, today=date(2026, 7, 7), staleness_days=5)
        is True
    )  # 6 days open
