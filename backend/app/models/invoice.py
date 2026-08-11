from datetime import date

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.reference import Department, Supplier


class Invoice(Base):
    """Mirrors Invoice Input's 12 columns exactly. invoice_no is intentionally
    NOT unique — duplicate invoice numbers are a real-world event the app must
    detect (see business logic), not a constraint violation to reject at
    entry. Empty at app start; no sample data is seeded here."""

    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_no: Mapped[str] = mapped_column(String(64), index=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"))
    invoice_date: Mapped[date]
    due_date: Mapped[date]
    amount: Mapped[float] = mapped_column(Numeric(14, 2))
    currency_code: Mapped[str] = mapped_column(ForeignKey("currencies.code"))
    po_number: Mapped[str | None] = mapped_column(String(64), nullable=True)
    po_amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    qty_ordered: Mapped[int | None] = mapped_column(nullable=True)
    qty_received: Mapped[int | None] = mapped_column(nullable=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    payment_terms_id: Mapped[int] = mapped_column(ForeignKey("payment_terms.id"))

    supplier: Mapped[Supplier] = relationship()
    department: Mapped[Department] = relationship()
