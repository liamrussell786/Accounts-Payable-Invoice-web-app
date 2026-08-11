"""Integration coverage for compute_triage(): the pure logic functions are
already exhaustively tested in tests/logic/ — this file exists to prove the
service layer wires them to real DB rows correctly, using the workbook's
own scenario types as the test cases (clean invoice, duplicate, missing PO,
currency mismatch, price mismatch, high-value tier, decision recorded)."""

from datetime import date, timedelta
from decimal import Decimal

from app.logic.matching import MatchResult
from app.logic.status import TriageStatus
from app.models import Department, Invoice, PaymentTerm, Reviewer, Supplier
from app.models.decision import Decision, DecisionType
from app.services.triage import compute_triage

TODAY = date(2026, 8, 10)


def _make_supplier(db, name="Acme Test Supplier") -> Supplier:
    supplier = Supplier(name=name)
    db.add(supplier)
    db.flush()
    return supplier


def _department_id(db) -> int:
    return db.query(Department).filter_by(name="Operations").one().id


def _payment_term_id(db) -> int:
    return db.query(PaymentTerm).filter_by(name="Net 30").one().id


def _make_invoice(db, supplier, **overrides) -> Invoice:
    defaults = dict(
        invoice_no="INV-TEST-0001",
        supplier_id=supplier.id,
        invoice_date=date(2026, 7, 15),
        due_date=date(2026, 8, 14),
        amount=Decimal("500.00"),
        currency_code="GBP",
        po_number="PO-TEST-0001",
        po_amount=Decimal("500.00"),
        qty_ordered=10,
        qty_received=10,
        department_id=_department_id(db),
        payment_terms_id=_payment_term_id(db),
    )
    defaults.update(overrides)
    invoice = Invoice(**defaults)
    db.add(invoice)
    db.flush()
    return invoice


def test_clean_invoice_is_ready_for_review(db_session):
    supplier = _make_supplier(db_session)
    invoice = _make_invoice(db_session, supplier)

    result = compute_triage(invoice, db_session, today=TODAY)

    assert result.status == TriageStatus.READY_FOR_REVIEW
    assert result.price_match == MatchResult.MATCH
    assert result.qty_match == MatchResult.MATCH
    assert result.is_duplicate is False
    assert result.is_missing_po is False
    assert result.currency_match == MatchResult.MATCH
    assert result.reviewers_required == 1
    assert result.owner_signoff_required is False
    assert result.current_decision is None


def test_duplicate_invoice_number_holds(db_session):
    supplier = _make_supplier(db_session)
    _make_invoice(db_session, supplier, invoice_no="INV-DUP", amount=Decimal("111.00"))
    second = _make_invoice(
        db_session,
        supplier,
        invoice_no="INV-DUP",
        amount=Decimal("222.00"),
        po_number="PO-TEST-0002",
        po_amount=Decimal("222.00"),
    )

    result = compute_triage(second, db_session, today=TODAY)

    assert result.status == TriageStatus.HOLD_DUPLICATE
    assert result.is_duplicate is True


def test_missing_po_escalates(db_session):
    supplier = _make_supplier(db_session)
    invoice = _make_invoice(
        db_session, supplier, po_number=None, po_amount=None, qty_ordered=None, qty_received=None
    )

    result = compute_triage(invoice, db_session, today=TODAY)

    assert result.status == TriageStatus.ESCALATE_NO_PO
    assert result.is_missing_po is True
    assert result.price_match == MatchResult.NOT_APPLICABLE
    assert result.qty_match == MatchResult.NOT_APPLICABLE


def test_currency_mismatch_escalates(db_session):
    supplier = _make_supplier(db_session)
    invoice = _make_invoice(db_session, supplier, currency_code="USD")

    result = compute_triage(invoice, db_session, today=TODAY)

    assert result.status == TriageStatus.ESCALATE_CURRENCY_MISMATCH
    assert result.currency_match == MatchResult.MISMATCH


def test_price_mismatch_queries(db_session):
    supplier = _make_supplier(db_session)
    invoice = _make_invoice(db_session, supplier, amount=Decimal("600.00"))  # po_amount is 500

    result = compute_triage(invoice, db_session, today=TODAY)

    assert result.status == TriageStatus.QUERY_PRICE_MISMATCH
    assert result.price_match == MatchResult.MISMATCH


def test_high_value_invoice_requires_owner_signoff(db_session):
    supplier = _make_supplier(db_session)
    invoice = _make_invoice(
        db_session, supplier, amount=Decimal("15000.00"), po_amount=Decimal("15000.00")
    )

    result = compute_triage(invoice, db_session, today=TODAY)

    assert result.reviewers_required == 2
    assert result.owner_signoff_required is True


def test_recorded_decision_is_reflected_and_not_stale(db_session):
    supplier = _make_supplier(db_session)
    invoice = _make_invoice(db_session, supplier, invoice_date=date(2026, 6, 1))
    reviewer = Reviewer(name="Test Reviewer", email="test.reviewer@example.com")
    db_session.add(reviewer)
    db_session.flush()
    db_session.add(
        Decision(
            invoice_id=invoice.id,
            reviewer_id=reviewer.id,
            decision=DecisionType.APPROVED,
            decided_at=date(2026, 6, 3),
        )
    )
    db_session.flush()

    result = compute_triage(invoice, db_session, today=TODAY)

    assert result.current_decision is not None
    assert result.current_decision.decision == DecisionType.APPROVED
    assert result.is_stale is False  # a decision exists, so it can't be "pending too long"


def test_pending_invoice_past_staleness_threshold_is_stale(db_session):
    supplier = _make_supplier(db_session)
    old_date = TODAY - timedelta(days=10)
    invoice = _make_invoice(db_session, supplier, invoice_date=old_date)

    result = compute_triage(invoice, db_session, today=TODAY)

    assert result.current_decision is None
    assert result.is_stale is True
