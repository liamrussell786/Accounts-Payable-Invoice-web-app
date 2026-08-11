from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.logic.queries import days_open, is_sla_breached
from app.models import Invoice
from app.models.query import Query, QueryStatus
from app.schemas import QueryCreate, QueryOut, QueryResolve
from app.services.config_service import get_app_config

router = APIRouter(tags=["queries"])


def _to_query_out(q: Query, today: date, staleness_days: int) -> QueryOut:
    return QueryOut(
        id=q.id,
        invoice_id=q.invoice_id,
        invoice_no=q.invoice.invoice_no,
        supplier_name=q.invoice.supplier.name,
        query_type=q.query_type,
        raised_by_id=q.raised_by_id,
        raised_by_name=q.raised_by.name,
        date_raised=q.date_raised,
        resolution=q.resolution,
        date_resolved=q.date_resolved,
        status=q.status,
        days_open=days_open(q.date_raised, q.date_resolved, today),
        is_sla_breached=is_sla_breached(q.status, q.date_raised, today, staleness_days),
    )


@router.get("/queries", response_model=list[QueryOut])
def list_queries(status: QueryStatus | None = None, db: Session = Depends(get_db)):
    today = date.today()
    staleness_days = get_app_config(db).staleness_days
    q = db.query(Query)
    if status is not None:
        q = q.filter(Query.status == status)
    rows = q.order_by(Query.date_raised).all()
    return [_to_query_out(r, today, staleness_days) for r in rows]


@router.post("/invoices/{invoice_id}/queries", response_model=QueryOut, status_code=201)
def create_query(invoice_id: int, payload: QueryCreate, db: Session = Depends(get_db)):
    invoice = db.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")

    query = Query(
        invoice_id=invoice_id,
        query_type=payload.query_type,
        raised_by_id=payload.raised_by_id,
        date_raised=payload.date_raised or date.today(),
        status=QueryStatus.OPEN,
    )
    db.add(query)
    db.commit()
    db.refresh(query)

    today = date.today()
    staleness_days = get_app_config(db).staleness_days
    return _to_query_out(query, today, staleness_days)


@router.patch("/queries/{query_id}/resolve", response_model=QueryOut)
def resolve_query(query_id: int, payload: QueryResolve, db: Session = Depends(get_db)):
    query = db.get(Query, query_id)
    if query is None:
        raise HTTPException(status_code=404, detail="Query not found")
    if query.status == QueryStatus.CLOSED:
        raise HTTPException(status_code=409, detail="Query is already closed")

    query.resolution = payload.resolution
    query.date_resolved = payload.date_resolved or date.today()
    query.status = QueryStatus.CLOSED
    db.commit()
    db.refresh(query)

    today = date.today()
    staleness_days = get_app_config(db).staleness_days
    return _to_query_out(query, today, staleness_days)
