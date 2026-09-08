"""Aggregate reporting — the direct successor to the Dashboard sheet.
Every number here is computed on read from live data, the same as the
workbook's SUMIFS/COUNTIFS/SUMPRODUCT formulas were computed live from the
Triage Output range. No true PivotTable existed in the workbook either
(confirmed in the spreadsheet audit); this is the same flat-aggregation
approach, just running as Python instead of formulas.
"""

from collections import Counter
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.logic.decisions import days_to_decision
from app.logic.matching import MatchResult
from app.models import Decision, Invoice
from app.schemas import DashboardOut, ExceptionBreakdownOut, PendingByOwnerOut
from app.services.config_service import get_app_config
from app.services.routing import get_business_owner
from app.services.triage import compute_triage

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard", response_model=DashboardOut)
def get_dashboard(db: Session = Depends(get_db)):
    today = date.today()
    config = get_app_config(db)
    invoices = db.query(Invoice).all()
    total = len(invoices)

    exception_flagged = 0
    overdue_count = 0
    overdue_amount = 0
    pending_count = 0
    breakdown = Counter()
    pending_owner_counts: Counter = Counter()

    owner_cache: dict[int, str] = {}

    for invoice in invoices:
        result = compute_triage(invoice, db, today=today, config=config)

        has_exception = (
            result.price_match == MatchResult.MISMATCH
            or result.qty_match == MatchResult.MISMATCH
            or result.is_duplicate
            or result.is_missing_po
            or result.is_incomplete_po
            or result.currency_match == MatchResult.MISMATCH
        )
        if has_exception:
            exception_flagged += 1

        if result.price_match == MatchResult.MISMATCH:
            breakdown["price_mismatch"] += 1
        if result.qty_match == MatchResult.MISMATCH:
            breakdown["qty_mismatch"] += 1
        if result.is_duplicate:
            breakdown["duplicate"] += 1
        if result.is_missing_po:
            breakdown["missing_po"] += 1
        if result.is_incomplete_po:
            breakdown["incomplete_po"] += 1
        if result.is_missing_receipt:
            breakdown["missing_receipt"] += 1
        if result.currency_match == MatchResult.MISMATCH:
            breakdown["currency_mismatch"] += 1

        if result.is_overdue:
            overdue_count += 1
            overdue_amount += invoice.amount

        if result.current_decision is None:
            pending_count += 1
            if invoice.department_id not in owner_cache:
                owner = get_business_owner(db, invoice.department_id)
                owner_cache[invoice.department_id] = owner.name if owner else "Unassigned"
            pending_owner_counts[owner_cache[invoice.department_id]] += 1

    decisions = db.query(Decision).join(Invoice, Decision.invoice_id == Invoice.id).all()
    if decisions:
        avg_days = sum(
            days_to_decision(d.invoice.invoice_date, d.decided_at) for d in decisions
        ) / len(decisions)
    else:
        avg_days = None

    return DashboardOut(
        total_invoices=total,
        exception_rate=(exception_flagged / total) if total else 0.0,
        overdue_count=overdue_count,
        total_overdue_amount=overdue_amount,
        avg_days_to_decision=avg_days,
        invoices_pending_decision=pending_count,
        exception_breakdown=ExceptionBreakdownOut(
            price_mismatch=breakdown["price_mismatch"],
            qty_mismatch=breakdown["qty_mismatch"],
            duplicate=breakdown["duplicate"],
            missing_po=breakdown["missing_po"],
            incomplete_po=breakdown["incomplete_po"],
            missing_receipt=breakdown["missing_receipt"],
            currency_mismatch=breakdown["currency_mismatch"],
        ),
        pending_by_owner=[
            PendingByOwnerOut(owner_name=name, pending_count=count)
            for name, count in sorted(pending_owner_counts.items())
        ],
    )
