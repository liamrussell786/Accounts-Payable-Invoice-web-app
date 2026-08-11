from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.logic.reconciliation import balance_mismatch, found_in_ledger, timing_difference
from app.models import Invoice, StatementLine, Supplier
from app.schemas import ReconciliationOut, StatementLineCreate, StatementLineOut

router = APIRouter(tags=["reconciliation"])


def _get_or_create_supplier(db: Session, name: str) -> Supplier:
    normalized = name.strip()
    existing = db.query(Supplier).filter(Supplier.name.ilike(normalized)).one_or_none()
    if existing:
        return existing
    supplier = Supplier(name=normalized)
    db.add(supplier)
    db.flush()
    return supplier


def _enrich(line: StatementLine, db: Session) -> StatementLineOut:
    ledger_invoice_numbers = [inv_no for (inv_no,) in db.query(Invoice.invoice_no).all()]
    found = found_in_ledger(line.statement_invoice_no, ledger_invoice_numbers)

    ledger_invoice = None
    if found:
        ledger_invoice = (
            db.query(Invoice).filter(Invoice.invoice_no == line.statement_invoice_no).first()
        )

    is_timing = (
        timing_difference(line.statement_date, ledger_invoice.invoice_date) if ledger_invoice else False
    )
    is_balance = (
        balance_mismatch(line.statement_amount, ledger_invoice.amount) if ledger_invoice else False
    )
    difference = (
        line.statement_amount - ledger_invoice.amount if ledger_invoice else None
    )

    return StatementLineOut(
        id=line.id,
        supplier_name=line.supplier.name,
        statement_invoice_no=line.statement_invoice_no,
        statement_date=line.statement_date,
        statement_amount=line.statement_amount,
        found_in_ledger=found,
        ledger_invoice_date=ledger_invoice.invoice_date if ledger_invoice else None,
        ledger_amount=ledger_invoice.amount if ledger_invoice else None,
        ledger_currency=ledger_invoice.currency_code if ledger_invoice else None,
        is_timing_difference=is_timing,
        is_balance_mismatch=is_balance,
        difference=difference,
    )


@router.get("/reconciliation", response_model=ReconciliationOut)
def get_reconciliation(db: Session = Depends(get_db)):
    lines = db.query(StatementLine).order_by(StatementLine.statement_date).all()
    enriched = [_enrich(line, db) for line in lines]

    statement_total = sum((line.statement_amount for line in enriched), Decimal("0"))
    ledger_total_matched = sum(
        (line.ledger_amount for line in enriched if line.found_in_ledger and line.ledger_amount),
        Decimal("0"),
    )
    variance = statement_total - ledger_total_matched

    return ReconciliationOut(
        lines=enriched,
        statement_total=statement_total,
        ledger_total_matched=ledger_total_matched,
        variance=variance,
    )


@router.post("/statement-lines", response_model=StatementLineOut, status_code=201)
def create_statement_line(payload: StatementLineCreate, db: Session = Depends(get_db)):
    supplier = _get_or_create_supplier(db, payload.supplier_name)
    line = StatementLine(
        supplier_id=supplier.id,
        statement_invoice_no=payload.statement_invoice_no,
        statement_date=payload.statement_date,
        statement_amount=payload.statement_amount,
    )
    db.add(line)
    db.commit()
    db.refresh(line)
    return _enrich(line, db)
