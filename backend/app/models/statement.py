from datetime import date

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.reference import Supplier


class StatementLine(Base):
    """Mirrors Creditor Reconciliation's paste-in area (columns A-D). The
    computed columns (Found in Ledger, Timing Difference, Balance Mismatch,
    etc.) are NOT stored here — they're derived on read by business logic,
    same as every other computed flag in this schema."""

    __tablename__ = "statement_lines"

    id: Mapped[int] = mapped_column(primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"))
    statement_invoice_no: Mapped[str] = mapped_column(String(64))
    statement_date: Mapped[date]
    statement_amount: Mapped[float] = mapped_column(Numeric(14, 2))

    supplier: Mapped[Supplier] = relationship()
