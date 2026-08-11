"""Decision-status derivation and staleness.

Source of truth:
    Triage Output column R (Decision Status):
        =IFERROR(INDEX('Decision Log'!Decision, MATCH(InvoiceNo, 'Decision Log'!InvoiceNo, 0)), "Pending")
    Approval Routing columns I/J (Days Pending / Stale):
        =IF(DecisionStatus="Pending", TODAY()-InvoiceDate, "—")
        =IF(AND(DecisionStatus="Pending", DaysPending>5), "STALE", "")

Two differences from the workbook, both deliberate (see migration plan):
  1. `current_decision` here picks the LATEST of possibly many decision rows
     per invoice, not "the first matching row" — decisions are an
     append-only log, not a one-row-per-invoice table, which also removes
     the workbook's documented ambiguity for duplicate invoice numbers.
  2. The staleness threshold (previously hardcoded as `5` independently in
     both Approval Routing and the Supplier Query Log) is a single
     parameter here, sourced from Config.staleness_days.
"""

from dataclasses import dataclass
from datetime import date

from app.models.decision import DecisionType


@dataclass(frozen=True)
class DecisionRecord:
    decision: DecisionType
    decided_at: date


def get_current_decision(decisions: list[DecisionRecord]) -> DecisionRecord | None:
    """None means "Pending" — no decision has been recorded yet."""
    if not decisions:
        return None
    return max(decisions, key=lambda d: d.decided_at)


def days_to_decision(invoice_date: date, decided_at: date) -> int:
    return (decided_at - invoice_date).days


def days_pending(invoice_date: date, today: date) -> int:
    return (today - invoice_date).days


def is_stale(
    current_decision: DecisionRecord | None,
    invoice_date: date,
    today: date,
    staleness_days: int,
) -> bool:
    """Only a Pending invoice (no decision recorded at all) can be stale —
    an invoice that's been Rejected or Sent Back for Query is no longer
    "awaiting a decision" in the sense this flag means."""
    if current_decision is not None:
        return False
    return days_pending(invoice_date, today) > staleness_days
