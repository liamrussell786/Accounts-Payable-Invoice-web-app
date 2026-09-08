"""Pydantic request/response models. Kept separate from the SQLAlchemy
models in app/models/ on purpose — the API's shape and the database's shape
are allowed to diverge (e.g. InvoiceOut embeds a computed TriageResult that
has no table of its own)."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.logic.matching import MatchResult
from app.logic.status import TriageStatus
from app.models.decision import DecisionType
from app.models.query import QueryStatus

# --- reference data (read-only from the API's point of view) ---


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class PaymentTermOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    net_days: int
    discount_pct: Decimal
    discount_days: int


class CurrencyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    code: str
    name: str


# --- suppliers ---


class SupplierOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


# --- reviewers ---


class ReviewerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    email: EmailStr
    department_id: int | None = None
    is_business_owner: bool = False


class ReviewerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    department_id: int | None = None
    is_business_owner: bool


# --- decisions ---


class DecisionCreate(BaseModel):
    reviewer_id: int
    decision: DecisionType
    decided_at: date | None = None  # defaults to today server-side
    comments: str | None = None


class DecisionOut(BaseModel):
    id: int
    reviewer_id: int
    reviewer_name: str
    decision: DecisionType
    decided_at: date
    comments: str | None
    created_at: datetime


# --- supplier queries ---


class QueryCreate(BaseModel):
    query_type: str = Field(min_length=1, max_length=64)
    raised_by_id: int
    date_raised: date | None = None  # defaults to today server-side


class QueryResolve(BaseModel):
    resolution: str = Field(min_length=1, max_length=512)
    date_resolved: date | None = None  # defaults to today server-side


class QueryOut(BaseModel):
    id: int
    invoice_id: int
    invoice_no: str
    supplier_name: str
    query_type: str
    raised_by_id: int
    raised_by_name: str
    date_raised: date
    resolution: str | None
    date_resolved: date | None
    status: QueryStatus
    days_open: int
    is_sla_breached: bool


# --- invoices ---


class InvoiceCreate(BaseModel):
    invoice_no: str = Field(min_length=1, max_length=64)
    supplier_name: str = Field(min_length=1, max_length=128)
    invoice_date: date
    due_date: date
    amount: Decimal = Field(gt=0)
    currency_code: str = Field(min_length=3, max_length=3)
    po_number: str | None = None
    po_amount: Decimal | None = Field(default=None, ge=0)
    qty_ordered: int | None = Field(default=None, ge=0)
    qty_received: int | None = Field(default=None, ge=0)
    department_id: int
    payment_terms_id: int


class TriageResultOut(BaseModel):
    price_match: MatchResult
    qty_match: MatchResult
    is_duplicate: bool
    is_missing_po: bool
    is_incomplete_po: bool
    is_missing_receipt: bool
    currency_match: MatchResult
    is_overdue: bool
    reviewers_required: int
    owner_signoff_required: bool
    reviewers_approved: int
    owner_approved: bool
    approval_complete: bool
    current_decision_status: str  # DecisionType value, or "Pending"
    is_stale: bool
    days_pending: int | None  # Includes invoices awaiting the rest of their approvals.
    status: TriageStatus


class InvoiceOut(BaseModel):
    id: int
    invoice_no: str
    supplier_id: int
    supplier_name: str
    invoice_date: date
    due_date: date
    amount: Decimal
    currency_code: str
    po_number: str | None
    po_amount: Decimal | None
    qty_ordered: int | None
    qty_received: int | None
    department_id: int
    department_name: str
    payment_terms_id: int
    business_owner_name: str | None
    business_owner_email: str | None
    triage: TriageResultOut


class InvoiceDetailOut(InvoiceOut):
    decisions: list[DecisionOut]
    queries: list[QueryOut]


# --- payment run ---


class PaymentRunLineOut(BaseModel):
    id: int
    invoice_no: str
    supplier_name: str
    amount: Decimal
    currency_code: str
    due_date: date
    decision_status: str
    reason: TriageStatus


class PaymentRunSupplierSummaryOut(BaseModel):
    supplier_name: str
    currency_code: str
    invoice_count: int
    total_amount: Decimal


class PaymentRunCurrencyTotalOut(BaseModel):
    currency_code: str
    total_amount: Decimal


class PaymentRunOut(BaseModel):
    cutoff_days: int
    summary: list[PaymentRunSupplierSummaryOut]
    ready_totals: list[PaymentRunCurrencyTotalOut]
    ready: list[PaymentRunLineOut]
    pending: list[PaymentRunLineOut]


# --- creditor reconciliation ---


class StatementLineCreate(BaseModel):
    supplier_name: str = Field(min_length=1, max_length=128)
    statement_invoice_no: str = Field(min_length=1, max_length=64)
    statement_date: date
    statement_amount: Decimal = Field(gt=0)


class StatementLineOut(BaseModel):
    id: int
    supplier_name: str
    statement_invoice_no: str
    statement_date: date
    statement_amount: Decimal
    found_in_ledger: bool
    ledger_invoice_date: date | None
    ledger_amount: Decimal | None
    ledger_currency: str | None
    is_timing_difference: bool
    is_balance_mismatch: bool
    difference: Decimal | None


class ReconciliationOut(BaseModel):
    lines: list[StatementLineOut]
    statement_total: Decimal
    ledger_total_matched: Decimal
    variance: Decimal


# --- dashboard ---


class ExceptionBreakdownOut(BaseModel):
    price_mismatch: int
    qty_mismatch: int
    duplicate: int
    missing_po: int
    incomplete_po: int
    missing_receipt: int
    currency_mismatch: int


class PendingByOwnerOut(BaseModel):
    owner_name: str
    pending_count: int


class DashboardOut(BaseModel):
    total_invoices: int
    exception_rate: float
    overdue_count: int
    total_overdue_amount: Decimal
    avg_days_to_decision: float | None
    invoices_pending_decision: int
    exception_breakdown: ExceptionBreakdownOut
    pending_by_owner: list[PendingByOwnerOut]
