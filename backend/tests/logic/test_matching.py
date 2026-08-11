from decimal import Decimal

from app.logic.matching import MatchResult, match_price, match_qty

ZERO_TOLERANCE = Decimal("0")


def test_price_match_no_po_is_not_applicable():
    assert match_price(None, Decimal("100"), None, ZERO_TOLERANCE) == MatchResult.NOT_APPLICABLE
    assert match_price("", Decimal("100"), None, ZERO_TOLERANCE) == MatchResult.NOT_APPLICABLE


def test_price_match_exact_match_at_zero_tolerance():
    assert (
        match_price("PO-1", Decimal("100.00"), Decimal("100.00"), ZERO_TOLERANCE)
        == MatchResult.MATCH
    )


def test_price_mismatch_at_zero_tolerance_even_by_one_penny():
    assert (
        match_price("PO-1", Decimal("100.01"), Decimal("100.00"), ZERO_TOLERANCE)
        == MatchResult.MISMATCH
    )


def test_price_match_within_configured_tolerance():
    tolerance = Decimal("0.02")  # 2%
    # PO amount 100, invoice 101.50 -> 1.5% variance, within 2% tolerance
    assert (
        match_price("PO-1", Decimal("101.50"), Decimal("100.00"), tolerance) == MatchResult.MATCH
    )


def test_price_mismatch_outside_configured_tolerance():
    tolerance = Decimal("0.02")
    assert (
        match_price("PO-1", Decimal("103.00"), Decimal("100.00"), tolerance)
        == MatchResult.MISMATCH
    )


def test_price_match_variance_direction_does_not_matter():
    # invoice UNDER the PO amount should mismatch just as readily as over
    assert (
        match_price("PO-1", Decimal("90.00"), Decimal("100.00"), ZERO_TOLERANCE)
        == MatchResult.MISMATCH
    )


def test_qty_match_no_po_is_not_applicable():
    assert match_qty(None, 10, 10, ZERO_TOLERANCE) == MatchResult.NOT_APPLICABLE


def test_qty_match_exact_at_zero_tolerance():
    assert match_qty("PO-1", 50, 50, ZERO_TOLERANCE) == MatchResult.MATCH


def test_qty_mismatch_any_shortfall_at_zero_tolerance():
    assert match_qty("PO-1", 50, 49, ZERO_TOLERANCE) == MatchResult.MISMATCH


def test_qty_mismatch_nothing_received_yet():
    assert match_qty("PO-1", 50, 0, ZERO_TOLERANCE) == MatchResult.MISMATCH


def test_qty_match_none_received_treated_as_zero():
    assert match_qty("PO-1", 50, None, ZERO_TOLERANCE) == MatchResult.MISMATCH


def test_qty_match_within_configured_tolerance():
    tolerance = Decimal("0.10")  # 10%
    assert match_qty("PO-1", 100, 92, tolerance) == MatchResult.MATCH  # 8% short, within 10%


def test_qty_mismatch_outside_configured_tolerance():
    tolerance = Decimal("0.10")
    assert match_qty("PO-1", 100, 85, tolerance) == MatchResult.MISMATCH  # 15% short
