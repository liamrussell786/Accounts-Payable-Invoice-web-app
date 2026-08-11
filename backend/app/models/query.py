import enum
from datetime import date

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.invoice import Invoice
from app.models.reference import Reviewer


class QueryStatus(str, enum.Enum):
    OPEN = "Open"
    CLOSED = "Closed"


class Query(Base):
    """Mirrors the Supplier Query Log table. Linked to Invoice via a real
    foreign key (invoice_id) rather than the workbook's manual invoice-number
    matching — this is the one relationship the spreadsheet left loosest,
    tightened up here."""

    __tablename__ = "queries"

    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id"), index=True)
    query_type: Mapped[str] = mapped_column(String(64))
    raised_by_id: Mapped[int] = mapped_column(ForeignKey("reviewers.id"))
    date_raised: Mapped[date]
    resolution: Mapped[str | None] = mapped_column(String(512), nullable=True)
    date_resolved: Mapped[date | None] = mapped_column(nullable=True)
    status: Mapped[QueryStatus] = mapped_column(Enum(QueryStatus, name="query_status"))

    invoice: Mapped[Invoice] = relationship()
    raised_by: Mapped[Reviewer] = relationship()
