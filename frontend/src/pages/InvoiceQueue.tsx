import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { DecisionBadge, StatusBadge } from "../components/StatusBadge";
import type { Invoice } from "../types";

type FilterKey = "all" | "ready" | "query" | "escalate" | "hold";

const FILTERS: { key: FilterKey; label: string }[] = [
  { key: "all", label: "All" },
  { key: "ready", label: "Ready for Review" },
  { key: "query", label: "Query" },
  { key: "escalate", label: "Escalate" },
  { key: "hold", label: "Hold" },
];

function matchesFilter(invoice: Invoice, filter: FilterKey): boolean {
  const status = invoice.triage.status;
  switch (filter) {
    case "all":
      return true;
    case "ready":
      return status === "Ready for Review";
    case "query":
      return status.startsWith("Query");
    case "escalate":
      return status.startsWith("Escalate");
    case "hold":
      return status.startsWith("Hold");
  }
}

function formatCurrency(amount: string, currency: string): string {
  const value = Number(amount);
  return new Intl.NumberFormat("en-GB", { style: "currency", currency }).format(value);
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

export function InvoiceQueuePage() {
  const [invoices, setInvoices] = useState<Invoice[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<FilterKey>("all");
  const navigate = useNavigate();

  useEffect(() => {
    api
      .invoices()
      .then(setInvoices)
      .catch((err) => setError(err.message ?? "Failed to load invoices"));
  }, []);

  const filtered = useMemo(
    () => (invoices ?? []).filter((inv) => matchesFilter(inv, filter)),
    [invoices, filter],
  );

  const counts = useMemo(() => {
    const c: Record<FilterKey, number> = { all: 0, ready: 0, query: 0, escalate: 0, hold: 0 };
    for (const inv of invoices ?? []) {
      for (const f of FILTERS) {
        if (matchesFilter(inv, f.key)) c[f.key] += 1;
      }
    }
    return c;
  }, [invoices]);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Invoice Queue</h1>
          <p className="page-subtitle">
            Every invoice, auto-triaged against its PO. Nothing here is ever auto-approved.
          </p>
        </div>
        <button className="btn btn-primary" onClick={() => navigate("/invoices/new")}>
          + New Invoice
        </button>
      </div>

      {error && <div className="banner banner-error">{error}</div>}

      <div className="filter-bar">
        {FILTERS.map((f) => (
          <button
            key={f.key}
            className={`filter-pill ${filter === f.key ? "active" : ""}`}
            onClick={() => setFilter(f.key)}
          >
            {f.label} · {counts[f.key]}
          </button>
        ))}
      </div>

      <div className="card">
        {invoices === null ? (
          <div className="empty-state">Loading…</div>
        ) : invoices.length === 0 ? (
          <div className="empty-state">
            <div className="empty-state-title">No invoices yet</div>
            <p>Add your first invoice to see it triaged automatically.</p>
            <button className="btn btn-primary" onClick={() => navigate("/invoices/new")}>
              + New Invoice
            </button>
          </div>
        ) : filtered.length === 0 ? (
          <div className="empty-state">No invoices match this filter.</div>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Invoice No.</th>
                <th>Supplier</th>
                <th>Amount</th>
                <th>Due Date</th>
                <th>Status</th>
                <th>Reviewers</th>
                <th>Decision</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((inv) => (
                <tr key={inv.id} onClick={() => navigate(`/invoices/${inv.id}`)}>
                  <td>{inv.invoice_no}</td>
                  <td>{inv.supplier_name}</td>
                  <td>{formatCurrency(inv.amount, inv.currency_code)}</td>
                  <td>
                    {formatDate(inv.due_date)}
                    {inv.triage.is_overdue && (
                      <span className="badge badge-red" style={{ marginLeft: 8 }}>
                        Overdue
                      </span>
                    )}
                  </td>
                  <td>
                    <StatusBadge status={inv.triage.status} />
                  </td>
                  <td>{inv.triage.reviewers_required}</td>
                  <td>
                    <DecisionBadge decision={inv.triage.current_decision_status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
