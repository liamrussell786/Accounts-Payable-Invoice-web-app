export type MatchResult = "MATCH" | "MISMATCH" | "N/A";

export type TriageStatus =
  | "Hold — Duplicate Suspected"
  | "Escalate — No PO"
  | "Escalate — Incomplete PO Data"
  | "Escalate — Currency Mismatch"
  | "Query — Price Mismatch"
  | "Query — Qty Mismatch"
  | "Ready for Review";

export type DecisionType = "Approved" | "Rejected" | "Sent Back for Query";

export type QueryStatus = "Open" | "Closed";

export interface Department {
  id: number;
  name: string;
}

export interface PaymentTerm {
  id: number;
  name: string;
  net_days: number;
  discount_pct: string;
  discount_days: number;
}

export interface Currency {
  code: string;
  name: string;
}

export interface Supplier {
  id: number;
  name: string;
}

export interface Reviewer {
  id: number;
  name: string;
  email: string;
  department_id: number | null;
  is_business_owner: boolean;
}

export interface TriageResult {
  price_match: MatchResult;
  qty_match: MatchResult;
  is_duplicate: boolean;
  is_missing_po: boolean;
  is_incomplete_po: boolean;
  is_missing_receipt: boolean;
  currency_match: MatchResult;
  is_overdue: boolean;
  reviewers_required: number;
  owner_signoff_required: boolean;
  reviewers_approved: number;
  owner_approved: boolean;
  approval_complete: boolean;
  current_decision_status: string;
  is_stale: boolean;
  days_pending: number | null;
  status: TriageStatus;
}

export interface Invoice {
  id: number;
  invoice_no: string;
  supplier_id: number;
  supplier_name: string;
  invoice_date: string;
  due_date: string;
  amount: string;
  currency_code: string;
  po_number: string | null;
  po_amount: string | null;
  qty_ordered: number | null;
  qty_received: number | null;
  department_id: number;
  department_name: string;
  payment_terms_id: number;
  business_owner_name: string | null;
  business_owner_email: string | null;
  triage: TriageResult;
}

export interface Decision {
  id: number;
  reviewer_id: number;
  reviewer_name: string;
  decision: DecisionType;
  decided_at: string;
  comments: string | null;
  created_at: string;
}

export interface QueryItem {
  id: number;
  invoice_id: number;
  invoice_no: string;
  supplier_name: string;
  query_type: string;
  raised_by_id: number;
  raised_by_name: string;
  date_raised: string;
  resolution: string | null;
  date_resolved: string | null;
  status: QueryStatus;
  days_open: number;
  is_sla_breached: boolean;
}

export interface InvoiceDetail extends Invoice {
  decisions: Decision[];
  queries: QueryItem[];
}

export interface PaymentRunLine {
  id: number;
  invoice_no: string;
  supplier_name: string;
  amount: string;
  currency_code: string;
  due_date: string;
  decision_status: string;
  reason: TriageStatus;
}

export interface PaymentRunSupplierSummary {
  supplier_name: string;
  currency_code: string;
  invoice_count: number;
  total_amount: string;
}

export interface PaymentRun {
  cutoff_days: number;
  summary: PaymentRunSupplierSummary[];
  ready_totals: { currency_code: string; total_amount: string }[];
  ready: PaymentRunLine[];
  pending: PaymentRunLine[];
}

export interface StatementLine {
  id: number;
  supplier_name: string;
  statement_invoice_no: string;
  statement_date: string;
  statement_amount: string;
  found_in_ledger: boolean;
  ledger_invoice_date: string | null;
  ledger_amount: string | null;
  ledger_currency: string | null;
  is_timing_difference: boolean;
  is_balance_mismatch: boolean;
  difference: string | null;
}

export interface Reconciliation {
  lines: StatementLine[];
  statement_total: string;
  ledger_total_matched: string;
  variance: string;
}

export interface ExceptionBreakdown {
  price_mismatch: number;
  qty_mismatch: number;
  duplicate: number;
  missing_po: number;
  incomplete_po: number;
  missing_receipt: number;
  currency_mismatch: number;
}

export interface PendingByOwner {
  owner_name: string;
  pending_count: number;
}

export interface Dashboard {
  total_invoices: number;
  exception_rate: number;
  overdue_count: number;
  total_overdue_amount: string;
  avg_days_to_decision: number | null;
  invoices_pending_decision: number;
  exception_breakdown: ExceptionBreakdown;
  pending_by_owner: PendingByOwner[];
}
