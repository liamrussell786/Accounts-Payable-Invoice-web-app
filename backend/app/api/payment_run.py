from collections import defaultdict
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.logic.payment_run import is_payable
from app.models import Invoice
from app.schemas import (
    PaymentRunLineOut,
    PaymentRunOut,
    PaymentRunSupplierSummaryOut,
)
from app.services.config_service import get_app_config
from app.services.triage import compute_triage

router = APIRouter(prefix="/payment-run", tags=["payment-run"])


@router.get("", response_model=PaymentRunOut)
def get_payment_run(cutoff_days: int | None = None, db: Session = Depends(get_db)):
    today = date.today()
    config = get_app_config(db)
    cutoff = cutoff_days if cutoff_days is not None else config.default_cutoff_days

    invoices = db.query(Invoice).order_by(Invoice.due_date).all()

    ready: list[PaymentRunLineOut] = []
    pending: list[PaymentRunLineOut] = []
    supplier_totals: dict[str, list] = defaultdict(lambda: [0, Decimal("0")])

    for invoice in invoices:
        result = compute_triage(invoice, db, today=today, config=config)
        decision_status = (
            result.current_decision.decision.value if result.current_decision else "Pending"
        )
        payable = is_payable(result.current_decision, invoice.due_date, today, cutoff)

        line = PaymentRunLineOut(
            id=invoice.id,
            invoice_no=invoice.invoice_no,
            supplier_name=invoice.supplier.name,
            amount=invoice.amount,
            currency_code=invoice.currency_code,
            due_date=invoice.due_date,
            decision_status=decision_status,
            reason=result.status,
        )

        if payable:
            ready.append(line)
            totals = supplier_totals[invoice.supplier.name]
            totals[0] += 1
            totals[1] += invoice.amount
        else:
            pending.append(line)

    summary = [
        PaymentRunSupplierSummaryOut(supplier_name=name, invoice_count=count, total_amount=total)
        for name, (count, total) in sorted(supplier_totals.items())
    ]
    ready_total = sum((line.amount for line in ready), Decimal("0"))

    return PaymentRunOut(
        cutoff_days=cutoff,
        summary=summary,
        ready_total=ready_total,
        ready=ready,
        pending=pending,
    )
