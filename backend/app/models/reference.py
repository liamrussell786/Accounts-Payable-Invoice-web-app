from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Currency(Base):
    """Reference list. Seeded: GBP, USD, EUR. Mirrors Rules!A34:A36."""

    __tablename__ = "currencies"

    code: Mapped[str] = mapped_column(String(3), primary_key=True)
    name: Mapped[str] = mapped_column(String(64))


class Department(Base):
    """Reference list. Seeded with 6 generic department names, editable.
    Mirrors Rules!A18:A23 (department column only — owner mapping lives on Reviewer)."""

    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True)


class Supplier(Base):
    """Not seeded — populated as real invoices/statements are entered."""

    __tablename__ = "suppliers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True)


class Reviewer(Base):
    """AP staff / business owners who can be routed invoices and record decisions.
    Not seeded — organisation-specific, added as real users are onboarded.
    Mirrors Rules!A18:C23 (the name+email half of the department mapping).

    No password/login — reviewer identity on a decision or query is
    whatever reviewer_id the client supplies (picked from a dropdown, or
    created inline), the same trust model the workbook itself had. A real
    login system was built and then deliberately removed at the user's
    request pending a proper security design; see git history / session
    notes rather than this module for that story.

    is_business_owner marks the one reviewer per department who is THE named
    Business Owner/Buyer the workbook's Rules table designated 1:1 per
    department — Approval Routing sends value-tier sign-off requests to
    whichever reviewer in the invoice's department has this flag set. Unlike
    the workbook, the app allows multiple reviewers per department (real
    teams have more than one person who can review), so this flag — not
    "any reviewer in the department" — is what identifies the accountable
    owner. Not enforced as at-most-one per department at the DB level;
    that's an application-level invariant to check on write."""

    __tablename__ = "reviewers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    email: Mapped[str] = mapped_column(String(256), unique=True)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    is_business_owner: Mapped[bool] = mapped_column(default=False)


class PaymentTerm(Base):
    """Reference table. Seeded with the 4 terms from Rules!A27:D30.
    discount_pct is stored as a fraction (0.02 = 2%), matching the workbook's convention."""

    __tablename__ = "payment_terms"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(32), unique=True)
    net_days: Mapped[int]
    discount_pct: Mapped[float] = mapped_column(Numeric(5, 4), default=0)
    discount_days: Mapped[int] = mapped_column(default=0)


class ApprovalTier(Base):
    """Routing matrix. Seeded with the 3 tiers from Rules!A11:E13.
    Never used to auto-approve — only to determine how many reviewers a value
    band requires, and whether Business Owner sign-off is additionally required."""

    __tablename__ = "approval_tiers"

    id: Mapped[int] = mapped_column(primary_key=True)
    min_value: Mapped[float] = mapped_column(Numeric(14, 2))
    max_value: Mapped[float] = mapped_column(Numeric(14, 2))
    reviewers_required: Mapped[int]
    owner_signoff_required: Mapped[bool] = mapped_column(default=False)


class Config(Base):
    """Single key/value settings table — the direct successor to Rules!B5:B7 plus
    the two constants (5-day staleness, default payment-run cutoff) that were
    duplicated across formulas in the workbook and are centralised here instead.

    Seeded keys: price_tolerance_pct, qty_tolerance_pct, home_currency,
    staleness_days, default_cutoff_days.
    """

    __tablename__ = "config"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(256))
