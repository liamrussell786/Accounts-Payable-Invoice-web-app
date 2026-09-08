"""Computes a full Triage Output-equivalent result for one invoice, on
demand, from live data. Nothing here is stored — this whole module exists
so the app never needs a second physical copy of every invoice row the
way the workbook did (Triage Output had to materialise as real cells
because Excel formulas need somewhere to live; a service function doesn't).
"""

from dataclasses import dataclass
from datetime import date

from sqlalchemy.orm import Session

from app.logic.decisions import DecisionRecord, approval_progress, get_current_decision
from app.logic.decisions import days_pending as _days_pending
from app.logic.decisions import is_stale
from app.logic.duplicates import InvoiceSignature, is_duplicate
from app.logic.flags import (
    check_currency, is_incomplete_po, is_missing_po, is_missing_receipt, is_overdue,
)
from app.logic.matching import MatchResult, match_price, match_qty
from app.logic.status import TriageFlags, TriageStatus, classify_status
from app.logic.tiers import ApprovalTierRule, get_approval_tier
from app.models import ApprovalTier, Decision, Invoice
from app.models.decision import DecisionType
from app.services.config_service import AppConfig, get_app_config
from app.services.routing import get_business_owner


@dataclass(frozen=True)
class TriageResult:
    invoice_id: int
    price_match: MatchResult
    qty_match: MatchResult
    is_duplicate: bool
    is_missing_po: bool
    is_incomplete_po: bool
    is_missing_receipt: bool
    currency_match: MatchResult
    is_overdue: bool
    reviewers_required: int
    owner_signoff_required: bool
    reviewers_approved: int
    owner_approved: bool
    approval_complete: bool
    current_decision: DecisionRecord | None
    is_stale: bool
    days_pending: int | None
    status: TriageStatus


def _load_other_invoice_signatures(db: Session, exclude_invoice_id: int) -> list[InvoiceSignature]:
    rows = db.query(Invoice).filter(Invoice.id != exclude_invoice_id).all()
    return [
        InvoiceSignature(
            invoice_no=r.invoice_no,
            supplier_id=r.supplier_id,
            amount=r.amount,
            invoice_date=r.invoice_date,
        )
        for r in rows
    ]


def _load_decisions(db: Session, invoice_id: int) -> list[DecisionRecord]:
    rows = db.query(Decision).filter(Decision.invoice_id == invoice_id).all()
    return [
        DecisionRecord(
            decision=r.decision, decided_at=r.decided_at,
            id=r.id, reviewer_id=r.reviewer_id, created_at=r.created_at,
        )
        for r in rows
    ]


def _load_tiers(db: Session) -> list[ApprovalTierRule]:
    rows = db.query(ApprovalTier).order_by(ApprovalTier.min_value).all()
    return [
        ApprovalTierRule(
            min_value=r.min_value,
            max_value=r.max_value,
            reviewers_required=r.reviewers_required,
            owner_signoff_required=r.owner_signoff_required,
        )
        for r in rows
    ]


def compute_triage(
    invoice: Invoice, db: Session, today: date | None = None, config: AppConfig | None = None
) -> TriageResult:
    today = today or date.today()
    config = config or get_app_config(db)

    price_match = match_price(
        invoice.po_number, invoice.amount, invoice.po_amount, config.price_tolerance_pct
    )
    qty_match = match_qty(
        invoice.po_number, invoice.qty_ordered, invoice.qty_received, config.qty_tolerance_pct
    )

    candidate_signature = InvoiceSignature(
        invoice_no=invoice.invoice_no,
        supplier_id=invoice.supplier_id,
        amount=invoice.amount,
        invoice_date=invoice.invoice_date,
    )
    duplicate = is_duplicate(
        candidate_signature, _load_other_invoice_signatures(db, invoice.id)
    )

    missing_po = is_missing_po(invoice.po_number)
    incomplete_po = is_incomplete_po(
        invoice.po_number, invoice.po_amount, invoice.qty_ordered, invoice.qty_received
    )
    missing_receipt = is_missing_receipt(
        invoice.po_number, invoice.qty_ordered, invoice.qty_received
    )
    currency_match = check_currency(invoice.currency_code, config.home_currency)
    overdue = is_overdue(invoice.due_date, today)

    tier = get_approval_tier(invoice.amount, _load_tiers(db))

    decisions = _load_decisions(db, invoice.id)
    owner = get_business_owner(db, invoice.department_id)
    approval = approval_progress(
        decisions, tier.reviewers_required, tier.owner_signoff_required,
        owner.id if owner else None,
    )
    current_decision = get_current_decision(decisions)
    # A partial approval is still Pending everywhere, including the worklist.
    if (
        current_decision
        and current_decision.decision == DecisionType.APPROVED
        and not approval.complete
    ):
        current_decision = None
    stale = is_stale(current_decision, invoice.invoice_date, today, config.staleness_days)
    pending_days = None if current_decision else _days_pending(invoice.invoice_date, today)

    status = classify_status(
        TriageFlags(
            is_duplicate=duplicate,
            is_missing_po=missing_po,
            is_incomplete_po=incomplete_po,
            currency_match=currency_match,
            price_match=price_match,
            qty_match=qty_match,
        )
    )

    return TriageResult(
        invoice_id=invoice.id,
        price_match=price_match,
        qty_match=qty_match,
        is_duplicate=duplicate,
        is_missing_po=missing_po,
        is_incomplete_po=incomplete_po,
        is_missing_receipt=missing_receipt,
        currency_match=currency_match,
        is_overdue=overdue,
        reviewers_required=tier.reviewers_required,
        owner_signoff_required=tier.owner_signoff_required,
        reviewers_approved=approval.reviewers_approved,
        owner_approved=approval.owner_approved,
        approval_complete=approval.complete,
        current_decision=current_decision,
        is_stale=stale,
        days_pending=pending_days,
        status=status,
    )
