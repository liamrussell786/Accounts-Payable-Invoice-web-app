import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { Invoice } from "../types";

function formatCurrency(amount: string, currency: string): string {
  return new Intl.NumberFormat("en-GB", { style: "currency", currency }).format(Number(amount));
}

export function ApprovalRoutingPage() {
  const [invoices, setInvoices] = useState<Invoice[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    api
      .invoices()
      .then(setInvoices)
      .catch((err) => setError(err.message ?? "Failed to load invoices"));
  }, []);

  const pending = useMemo(() => {
    return (invoices ?? [])
      .filter((inv) => inv.triage.current_decision_status === "Pending")
      .sort((a, b) => (b.triage.days_pending ?? 0) - (a.triage.days_pending ?? 0));
  }, [invoices]);

  const staleCount = pending.filter((inv) => inv.triage.is_stale).length;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Approval Routing</h1>
          <p className="page-subtitle">
            Every invoice still awaiting a decision, who it routes to, and what's going stale.
          </p>
        </div>
      </div>

      {error && <div className="banner banner-error">{error}</div>}

      {invoices !== null && (
        <div className="stat-row">
          <div className="stat-card">
            <div className="stat-value">{pending.length}</div>
            <div className="stat-label">Awaiting Decision</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{staleCount}</div>
            <div className="stat-label">Stale (&gt;5 days pending)</div>
          </div>
        </div>
      )}

      <div className="card">
        {invoices === null ? (
          <div className="empty-state">Loading…</div>
        ) : pending.length === 0 ? (
          <div className="empty-state">
            <div className="empty-state-title">Nothing pending</div>
            <p>Every invoice already has a decision recorded.</p>
          </div>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Invoice No.</th>
                <th>Supplier</th>
                <th>Amount</th>
                <th>Department</th>
                <th>Reviewers Req.</th>
                <th>Owner Sign-off</th>
                <th>Business Owner</th>
                <th>Days Pending</th>
              </tr>
            </thead>
            <tbody>
              {pending.map((inv) => (
                <tr key={inv.id} onClick={() => navigate(`/invoices/${inv.id}`)}>
                  <td>{inv.invoice_no}</td>
                  <td>{inv.supplier_name}</td>
                  <td>{formatCurrency(inv.amount, inv.currency_code)}</td>
                  <td>{inv.department_name}</td>
                  <td>{inv.triage.reviewers_required}</td>
                  <td>
                    {inv.triage.owner_signoff_required ? (
                      <span className="badge badge-amber">Required</span>
                    ) : (
                      <span className="badge badge-gray">—</span>
                    )}
                  </td>
                  <td>
                    {inv.business_owner_name ?? (
                      <span style={{ color: "var(--color-text-muted)" }}>Unassigned</span>
                    )}
                  </td>
                  <td>
                    {inv.triage.days_pending}
                    {inv.triage.is_stale && (
                      <span className="badge badge-red" style={{ marginLeft: 8 }}>
                        Stale
                      </span>
                    )}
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
