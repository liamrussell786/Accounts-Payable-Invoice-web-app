from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Currency, Department, PaymentTerm
from app.schemas import CurrencyOut, DepartmentOut, PaymentTermOut

router = APIRouter(tags=["reference"])


@router.get("/departments", response_model=list[DepartmentOut])
def list_departments(db: Session = Depends(get_db)):
    return db.query(Department).order_by(Department.name).all()


@router.get("/payment-terms", response_model=list[PaymentTermOut])
def list_payment_terms(db: Session = Depends(get_db)):
    return db.query(PaymentTerm).order_by(PaymentTerm.id).all()


@router.get("/currencies", response_model=list[CurrencyOut])
def list_currencies(db: Session = Depends(get_db)):
    return db.query(Currency).order_by(Currency.code).all()
