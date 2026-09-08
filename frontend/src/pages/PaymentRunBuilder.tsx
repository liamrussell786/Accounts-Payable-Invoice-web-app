import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { PaymentRun } from "../types";

function formatCurrency(amount: string, currency: string): string {
  return new Intl.NumberFormat("en-GB", { style: "currency", currency }).format(Number(amount));
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

export function PaymentRunBuilderPage() {
  const [cutoffDays, setCutoffDays] = useState(7);
  const [run, setRun] = useState<PaymentRun | null>(null);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    api
      .paymentRun(cutoffDays)
      .then(setRun)
      .catch((err) => setError(err.message ?? "Failed to load payment run"));
  }, [cutoffDays]);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Payment Run Builder</h1>
          <p className="page-subtitle">
            Required approvals complete and due within the window below. Totals are kept in each invoice's currency.
          </p>
        </div>
      </div>

      {error && <div className="banner banner-error">{error}</div>}

      <div className="card card-pad" style={{ marginBottom: 20, display: "flex", alignItems: "center", gap: 12 }}>
        <label style={{ fontSize: 13, fontWeight: 600 }}>Pay invoices due within</label>
        <input
          type="number"
          min={0}
          value={cutoffDays}
          onChange={(e) => setCutoffDays(Number(e.target.value))}
          style={{ width: 80 }}
        />
        <span style={{ fontSize: 13, color: "var(--color-text-muted)" }}>days</span>
      </div>

      {run && (
        <>
          <div className="stat-row">
            <div className="stat-card">
              <div className="stat-value">{run.ready.length}</div>
              <div className="stat-label">Invoices Ready to Pay</div>
            </div>
            {run.ready_totals.map((total) => (
              <div className="stat-card" key={total.currency_code}>
                <div className="stat-value">{formatCurrency(total.total_amount, total.currency_code)}</div>
                <div className="stat-label">Total Amount Due · {total.currency_code}</div>
              </div>
            ))}
            <div className="stat-card">
              <div className="stat-value">{run.pending.length}</div>
              <div className="stat-label">Still Blocked</div>
            </div>
          </div>

          <div className="section-title">Supplier Summary — Ready for Payment</div>
          <div className="card" style={{ marginBottom: 24 }}>
            {run.summary.length === 0 ? (
              <div className="empty-state">Nothing is ready to pay yet.</div>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Supplier</th>
                    <th>Invoices Ready</th>
                    <th>Total Amount Due</th>
                  </tr>
                </thead>
                <tbody>
                  {run.summary.map((s) => (
                    <tr key={`${s.supplier_name}-${s.currency_code}`} style={{ cursor: "default" }}>
                      <td>{s.supplier_name}</td>
                      <td>{s.invoice_count}</td>
                      <td>{formatCurrency(s.total_amount, s.currency_code)} ({s.currency_code})</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          <div className="section-title">Payment Run Detail — Ready for Payment</div>
          <div className="card" style={{ marginBottom: 24 }}>
            {run.ready.length === 0 ? (
              <div className="empty-state">No invoices are Approved and due within this window.</div>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Invoice No.</th>
                    <th>Supplier</th>
                    <th>Amount</th>
                    <th>Due Date</th>
                  </tr>
                </thead>
                <tbody>
                  {run.ready.map((line) => (
                    <tr key={line.id} onClick={() => navigate(`/invoices/${line.id}`)}>
                      <td>{line.invoice_no}</td>
                      <td>{line.supplier_name}</td>
                      <td>{formatCurrency(line.amount, line.currency_code)}</td>
                      <td>{formatDate(line.due_date)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          <div className="section-title">Pending Decision — Not Yet Payable</div>
          <div className="card">
            {run.pending.length === 0 ? (
              <div className="empty-state">Everything else is already payable.</div>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Invoice No.</th>
                    <th>Supplier</th>
                    <th>Amount</th>
                    <th>Reason</th>
                    <th>Decision Status</th>
                  </tr>
                </thead>
                <tbody>
                  {run.pending.map((line) => (
                    <tr key={line.id} onClick={() => navigate(`/invoices/${line.id}`)}>
                      <td>{line.invoice_no}</td>
                      <td>{line.supplier_name}</td>
                      <td>{formatCurrency(line.amount, line.currency_code)}</td>
                      <td>{line.reason}</td>
                      <td>{line.decision_status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </>
      )}
    </div>
  );
}
