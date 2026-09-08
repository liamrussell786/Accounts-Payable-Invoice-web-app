from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.logic.queries import days_open, is_sla_breached
from app.logic.status import TriageStatus
from app.models import Department, Invoice, Reviewer, Supplier
from app.models.decision import Decision
from app.models.query import Query
from app.schemas import (
    DecisionCreate,
    DecisionOut,
    InvoiceCreate,
    InvoiceDetailOut,
    InvoiceOut,
    QueryOut,
    TriageResultOut,
)
from app.services.config_service import get_app_config
from app.services.routing import get_business_owner
from app.services.triage import compute_triage

router = APIRouter(prefix="/invoices", tags=["invoices"])


def _get_or_create_supplier(db: Session, name: str) -> Supplier:
    normalized = name.strip()
    existing = (
        db.query(Supplier).filter(Supplier.name.ilike(normalized)).one_or_none()
    )
    if existing:
        return existing
    supplier = Supplier(name=normalized)
    db.add(supplier)
    db.flush()
    return supplier


def _to_invoice_out(invoice: Invoice, db: Session, today: date, config) -> InvoiceOut:
    result = compute_triage(invoice, db, today=today, config=config)
    current_status = (
        result.current_decision.decision.value if result.current_decision else "Pending"
    )
    owner = get_business_owner(db, invoice.department_id)
    return InvoiceOut(
        id=invoice.id,
        invoice_no=invoice.invoice_no,
        supplier_id=invoice.supplier_id,
        supplier_name=invoice.supplier.name,
        invoice_date=invoice.invoice_date,
        due_date=invoice.due_date,
        amount=invoice.amount,
        currency_code=invoice.currency_code,
        po_number=invoice.po_number,
        po_amount=invoice.po_amount,
        qty_ordered=invoice.qty_ordered,
        qty_received=invoice.qty_received,
        department_id=invoice.department_id,
        department_name=invoice.department.name,
        payment_terms_id=invoice.payment_terms_id,
        business_owner_name=owner.name if owner else None,
        business_owner_email=owner.email if owner else None,
        triage=TriageResultOut(
            price_match=result.price_match,
            qty_match=result.qty_match,
            is_duplicate=result.is_duplicate,
            is_missing_po=result.is_missing_po,
            is_incomplete_po=result.is_incomplete_po,
            is_missing_receipt=result.is_missing_receipt,
            currency_match=result.currency_match,
            is_overdue=result.is_overdue,
            reviewers_required=result.reviewers_required,
            owner_signoff_required=result.owner_signoff_required,
            reviewers_approved=result.reviewers_approved,
            owner_approved=result.owner_approved,
            approval_complete=result.approval_complete,
            current_decision_status=current_status,
            is_stale=result.is_stale,
            days_pending=result.days_pending,
            status=result.status,
        ),
    )


@router.post("", response_model=InvoiceOut, status_code=201)
def create_invoice(payload: InvoiceCreate, db: Session = Depends(get_db)):
    if not db.get(Department, payload.department_id):
        raise HTTPException(status_code=422, detail="Unknown department_id")

    supplier = _get_or_create_supplier(db, payload.supplier_name)

    invoice = Invoice(
        invoice_no=payload.invoice_no,
        supplier_id=supplier.id,
        invoice_date=payload.invoice_date,
        due_date=payload.due_date,
        amount=payload.amount,
        currency_code=payload.currency_code,
        po_number=payload.po_number,
        po_amount=payload.po_amount,
        qty_ordered=payload.qty_ordered,
        qty_received=payload.qty_received,
        department_id=payload.department_id,
        payment_terms_id=payload.payment_terms_id,
    )
    db.add(invoice)
    db.commit()
    db.refresh(invoice)

    config = get_app_config(db)
    return _to_invoice_out(invoice, db, today=date.today(), config=config)


@router.get("", response_model=list[InvoiceOut])
def list_invoices(status: TriageStatus | None = None, db: Session = Depends(get_db)):
    today = date.today()
    config = get_app_config(db)
    invoices = db.query(Invoice).order_by(Invoice.due_date).all()
    results = [_to_invoice_out(inv, db, today=today, config=config) for inv in invoices]
    if status is not None:
        results = [r for r in results if r.triage.status == status]
    return results


@router.get("/{invoice_id}", response_model=InvoiceDetailOut)
def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
    invoice = db.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")

    today = date.today()
    config = get_app_config(db)
    base = _to_invoice_out(invoice, db, today=today, config=config)

    decisions = (
        db.query(Decision)
        .filter(Decision.invoice_id == invoice_id)
        .order_by(Decision.decided_at.desc(), Decision.created_at.desc(), Decision.id.desc())
        .all()
    )
    decision_rows = [
        DecisionOut(
            id=d.id,
            reviewer_id=d.reviewer_id,
            reviewer_name=d.reviewer.name,
            decision=d.decision,
            decided_at=d.decided_at,
            comments=d.comments,
            created_at=d.created_at,
        )
        for d in decisions
    ]

    queries = (
        db.query(Query)
        .filter(Query.invoice_id == invoice_id)
        .order_by(Query.date_raised.desc())
        .all()
    )
    query_rows = [
        QueryOut(
            id=q.id,
            invoice_id=q.invoice_id,
            invoice_no=invoice.invoice_no,
            supplier_name=invoice.supplier.name,
            query_type=q.query_type,
            raised_by_id=q.raised_by_id,
            raised_by_name=q.raised_by.name,
            date_raised=q.date_raised,
            resolution=q.resolution,
            date_resolved=q.date_resolved,
            status=q.status,
            days_open=days_open(q.date_raised, q.date_resolved, today),
            is_sla_breached=is_sla_breached(q.status, q.date_raised, today, config.staleness_days),
        )
        for q in queries
    ]

    return InvoiceDetailOut(**base.model_dump(), decisions=decision_rows, queries=query_rows)


@router.post("/{invoice_id}/decisions", response_model=DecisionOut, status_code=201)
def record_decision(invoice_id: int, payload: DecisionCreate, db: Session = Depends(get_db)):
    invoice = db.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")

    if db.get(Reviewer, payload.reviewer_id) is None:
        raise HTTPException(status_code=422, detail="Unknown reviewer_id")
    if payload.decided_at and payload.decided_at > date.today():
        raise HTTPException(status_code=422, detail="Decision date cannot be in the future")

    decision = Decision(
        invoice_id=invoice_id,
        reviewer_id=payload.reviewer_id,
        decision=payload.decision,
        decided_at=payload.decided_at or date.today(),
        comments=payload.comments,
    )
    db.add(decision)
    db.commit()
    db.refresh(decision)

    return DecisionOut(
        id=decision.id,
        reviewer_id=decision.reviewer_id,
        reviewer_name=decision.reviewer.name,
        decision=decision.decision,
        decided_at=decision.decided_at,
        comments=decision.comments,
        created_at=decision.created_at,
    )
