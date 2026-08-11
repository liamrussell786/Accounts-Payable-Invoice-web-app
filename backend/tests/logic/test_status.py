from app.logic.matching import MatchResult
from app.logic.status import TriageFlags, TriageStatus, classify_status

MATCH = MatchResult.MATCH
MISMATCH = MatchResult.MISMATCH


def clean_flags(**overrides) -> TriageFlags:
    defaults = dict(
        is_duplicate=False,
        is_missing_po=False,
        currency_match=MATCH,
        price_match=MATCH,
        qty_match=MATCH,
    )
    defaults.update(overrides)
    return TriageFlags(**defaults)


def test_all_clear_is_ready_for_review():
    assert classify_status(clean_flags()) == TriageStatus.READY_FOR_REVIEW


def test_duplicate_alone():
    assert classify_status(clean_flags(is_duplicate=True)) == TriageStatus.HOLD_DUPLICATE


def test_missing_po_alone():
    assert classify_status(clean_flags(is_missing_po=True)) == TriageStatus.ESCALATE_NO_PO


def test_currency_mismatch_alone():
    assert (
        classify_status(clean_flags(currency_match=MISMATCH))
        == TriageStatus.ESCALATE_CURRENCY_MISMATCH
    )


def test_price_mismatch_alone():
    assert (
        classify_status(clean_flags(price_match=MISMATCH)) == TriageStatus.QUERY_PRICE_MISMATCH
    )


def test_qty_mismatch_alone():
    assert classify_status(clean_flags(qty_match=MISMATCH)) == TriageStatus.QUERY_QTY_MISMATCH


# --- priority order: every pair, the higher-priority one must win ---


def test_duplicate_outranks_missing_po():
    flags = clean_flags(is_duplicate=True, is_missing_po=True)
    assert classify_status(flags) == TriageStatus.HOLD_DUPLICATE


def test_duplicate_outranks_everything_at_once():
    flags = clean_flags(
        is_duplicate=True,
        is_missing_po=True,
        currency_match=MISMATCH,
        price_match=MISMATCH,
        qty_match=MISMATCH,
    )
    assert classify_status(flags) == TriageStatus.HOLD_DUPLICATE


def test_missing_po_outranks_currency_mismatch():
    flags = clean_flags(is_missing_po=True, currency_match=MISMATCH)
    assert classify_status(flags) == TriageStatus.ESCALATE_NO_PO


def test_missing_po_outranks_price_and_qty_mismatch():
    flags = clean_flags(is_missing_po=True, price_match=MISMATCH, qty_match=MISMATCH)
    assert classify_status(flags) == TriageStatus.ESCALATE_NO_PO


def test_currency_mismatch_outranks_price_mismatch():
    flags = clean_flags(currency_match=MISMATCH, price_match=MISMATCH)
    assert classify_status(flags) == TriageStatus.ESCALATE_CURRENCY_MISMATCH


def test_currency_mismatch_outranks_qty_mismatch():
    flags = clean_flags(currency_match=MISMATCH, qty_match=MISMATCH)
    assert classify_status(flags) == TriageStatus.ESCALATE_CURRENCY_MISMATCH


def test_price_mismatch_outranks_qty_mismatch():
    flags = clean_flags(price_match=MISMATCH, qty_match=MISMATCH)
    assert classify_status(flags) == TriageStatus.QUERY_PRICE_MISMATCH
