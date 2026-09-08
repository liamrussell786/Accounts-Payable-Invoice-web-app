import { useEffect, useState } from "react";
import { BarChart } from "../components/BarChart";
import { api } from "../api/client";
import type { Dashboard as DashboardData } from "../types";

function formatCurrency(amount: string): string {
  return new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP" }).format(Number(amount));
}

export function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .dashboard()
      .then(setData)
      .catch((err) => setError(err.message ?? "Failed to load dashboard"));
  }, []);

  if (error) {
    return <div className="banner banner-error">{error}</div>;
  }
  if (!data) {
    return <div className="empty-state">Loading…</div>;
  }

  const exceptionChart = [
    { label: "Price", value: data.exception_breakdown.price_mismatch },
    { label: "Qty", value: data.exception_breakdown.qty_mismatch },
    { label: "Duplicate", value: data.exception_breakdown.duplicate },
    { label: "Missing PO", value: data.exception_breakdown.missing_po },
    { label: "Incomplete PO", value: data.exception_breakdown.incomplete_po },
    { label: "Missing Rcpt", value: data.exception_breakdown.missing_receipt },
    { label: "Currency", value: data.exception_breakdown.currency_mismatch },
  ];

  const ownerChart = data.pending_by_owner.map((o) => ({ label: o.owner_name, value: o.pending_count }));

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p className="page-subtitle">Live metrics computed from the same triage logic as the queue.</p>
        </div>
      </div>

      <div className="stat-row">
        <div className="stat-card">
          <div className="stat-value">{data.total_invoices}</div>
          <div className="stat-label">Total Invoices</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{(data.exception_rate * 100).toFixed(1)}%</div>
          <div className="stat-label">Exception Rate</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{data.overdue_count}</div>
          <div className="stat-label">Overdue Count</div>
        </div>
      </div>
      <div className="stat-row">
        <div className="stat-card">
          <div className="stat-value">{formatCurrency(data.total_overdue_amount)}</div>
          <div className="stat-label">Total Overdue Amount</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">
            {data.avg_days_to_decision !== null ? data.avg_days_to_decision.toFixed(1) : "—"}
          </div>
          <div className="stat-label">Avg Days: Invoice to Decision</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{data.invoices_pending_decision}</div>
          <div className="stat-label">Invoices Pending Decision</div>
        </div>
      </div>

      <div className="detail-grid" style={{ marginTop: 8 }}>
        <div className="card card-pad">
          <div className="section-title">Exceptions by Type</div>
          <BarChart data={exceptionChart} />
        </div>
        <div className="card card-pad">
          <div className="section-title">Pending Decisions by Business Owner</div>
          <BarChart data={ownerChart} horizontal />
        </div>
      </div>
    </div>
  );
}
