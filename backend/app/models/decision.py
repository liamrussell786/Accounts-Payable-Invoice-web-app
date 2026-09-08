import enum
from datetime import date, datetime

from sqlalchemy import Enum, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.invoice import Invoice
from app.models.reference import Reviewer


class DecisionType(str, enum.Enum):
    APPROVED = "Approved"
    REJECTED = "Rejected"
    SENT_BACK_FOR_QUERY = "Sent Back for Query"


class Decision(Base):
    """Append-only decision log — the audit trail. Unlike the workbook (which
    assumed one decision row per invoice), this table allows multiple rows
    per invoice over time; latest event order is decided_at, created_at, id.
    Invoice-level approval additionally requires all tier sign-offs.
    This is a deliberate improvement noted in the migration plan: it removes
    the ambiguity the workbook had for genuinely duplicated invoice numbers,
    and it means re-review/correction is just a new row, not an edit that
    destroys history.

    No invoice can be marked payable anywhere in the app without a row here
    — this table is the one and only place a human "approves" anything."""

    __tablename__ = "decisions"

    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id"), index=True)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("reviewers.id"))
    decision: Mapped[DecisionType] = mapped_column(Enum(DecisionType, name="decision_type"))
    decided_at: Mapped[date]
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    reviewer: Mapped[Reviewer] = relationship()
    invoice: Mapped[Invoice] = relationship()
