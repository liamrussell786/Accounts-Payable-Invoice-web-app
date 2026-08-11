import type {
  Currency,
  Dashboard,
  Department,
  Invoice,
  InvoiceDetail,
  PaymentRun,
  PaymentTerm,
  QueryItem,
  Reconciliation,
  Reviewer,
  StatementLine,
  Supplier,
} from "../types";

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown) {
    super(typeof detail === "string" ? detail : `Request failed with status ${status}`);
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new ApiError(res.status, body?.detail ?? body);
  }
  return res.json() as Promise<T>;
}

export const api = {
  departments: () => request<Department[]>("/departments"),
  paymentTerms: () => request<PaymentTerm[]>("/payment-terms"),
  currencies: () => request<Currency[]>("/currencies"),
  suppliers: () => request<Supplier[]>("/suppliers"),
  reviewers: () => request<Reviewer[]>("/reviewers"),
  createReviewer: (payload: {
    name: string;
    email: string;
    department_id: number | null;
    is_business_owner?: boolean;
  }) => request<Reviewer>("/reviewers", { method: "POST", body: JSON.stringify(payload) }),

  invoices: (status?: string) =>
    request<Invoice[]>(`/invoices${status ? `?status=${encodeURIComponent(status)}` : ""}`),
  invoice: (id: number) => request<InvoiceDetail>(`/invoices/${id}`),
  createInvoice: (payload: Record<string, unknown>) =>
    request<Invoice>("/invoices", { method: "POST", body: JSON.stringify(payload) }),
  recordDecision: (
    invoiceId: number,
    payload: { reviewer_id: number; decision: string; comments: string | null },
  ) =>
    request(`/invoices/${invoiceId}/decisions`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  queries: (status?: string) =>
    request<QueryItem[]>(`/queries${status ? `?status=${encodeURIComponent(status)}` : ""}`),
  createQuery: (invoiceId: number, payload: { query_type: string; raised_by_id: number }) =>
    request<QueryItem>(`/invoices/${invoiceId}/queries`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  resolveQuery: (queryId: number, payload: { resolution: string }) =>
    request<QueryItem>(`/queries/${queryId}/resolve`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  paymentRun: (cutoffDays?: number) =>
    request<PaymentRun>(
      `/payment-run${cutoffDays !== undefined ? `?cutoff_days=${cutoffDays}` : ""}`,
    ),

  reconciliation: () => request<Reconciliation>("/reconciliation"),
  createStatementLine: (payload: {
    supplier_name: string;
    statement_invoice_no: string;
    statement_date: string;
    statement_amount: string;
  }) =>
    request<StatementLine>("/statement-lines", { method: "POST", body: JSON.stringify(payload) }),

  dashboard: () => request<Dashboard>("/dashboard"),
};

export { ApiError };
