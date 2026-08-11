import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { Reconciliation } from "../types";

function formatCurrency(amount: string): string {
  return new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP" }).format(Number(amount));
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

const emptyForm = {
  supplier_name: "",
  statement_invoice_no: "",
  statement_date: "",
  statement_amount: "",
};

export function CreditorReconciliationPage() {
  const [data, setData] = useState<Reconciliation | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState(emptyForm);
  const [submitting, setSubmitting] = useState(false);

  function reload() {
    api
      .reconciliation()
      .then(setData)
      .catch((err) => setError(err.message ?? "Failed to load reconciliation"));
  }

  useEffect(() => {
    reload();
  }, []);

  function set<K extends keyof typeof form>(key: K, value: string) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await api.createStatementLine(form);
      setForm(emptyForm);
      reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add statement line");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Creditor Reconciliation</h1>
          <p className="page-subtitle">
            Paste in a supplier statement line — everything else is checked against the ledger automatically.
          </p>
        </div>
      </div>

      {error && <div className="banner banner-error">{error}</div>}

      <form className="card card-pad" onSubmit={handleSubmit} style={{ marginBottom: 24 }}>
        <div className="section-title">Add Statement Line</div>
        <div className="form-grid">
          <div className="form-field">
            <label>Supplier</label>
            <input required value={form.supplier_name} onChange={(e) => set("supplier_name", e.target.value)} />
          </div>
          <div className="form-field">
            <label>Statement Invoice No.</label>
            <input
              required
              value={form.statement_invoice_no}
              onChange={(e) => set("statement_invoice_no", e.target.value)}
            />
          </div>
          <div className="form-field">
            <label>Statement Date</label>
            <input
              required
              type="date"
              value={form.statement_date}
              onChange={(e) => set("statement_date", e.target.value)}
            />
          </div>
          <div className="form-field">
            <label>Statement Amount</label>
            <input
              required
              type="number"
              step="0.01"
              min="0.01"
              value={form.statement_amount}
              onChange={(e) => set("statement_amount", e.target.value)}
            />
          </div>
        </div>
        <button className="btn btn-primary" type="submit" disabled={submitting} style={{ marginTop: 16 }}>
          {submitting ? "Adding…" : "Add Line"}
        </button>
      </form>

      {data && (
        <>
          <div className="stat-row">
            <div className="stat-card">
              <div className="stat-value">{formatCurrency(data.statement_total)}</div>
              <div className="stat-label">Statement Total</div>
            </div>
            <div className="stat-card">
              <div className="stat-value">{formatCurrency(data.ledger_total_matched)}</div>
              <div className="stat-label">Ledger Total (Matched Only)</div>
            </div>
            <div className="stat-card">
              <div className="stat-value" style={{ color: Number(data.variance) !== 0 ? "var(--color-red)" : undefined }}>
                {formatCurrency(data.variance)}
              </div>
              <div className="stat-label">Variance</div>
            </div>
          </div>

          <div className="card">
            {data.lines.length === 0 ? (
              <div className="empty-state">
                <div className="empty-state-title">No statement lines yet</div>
                <p>Add one above to start reconciling against the ledger.</p>
              </div>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Supplier</th>
                    <th>Statement Invoice No.</th>
                    <th>Statement Date</th>
                    <th>Statement Amount</th>
                    <th>Found in Ledger?</th>
                    <th>Ledger Amount</th>
                    <th>Timing Diff.</th>
                    <th>Balance Mismatch</th>
                  </tr>
                </thead>
                <tbody>
                  {data.lines.map((line) => (
                    <tr key={line.id} style={{ cursor: "default" }}>
                      <td>{line.supplier_name}</td>
                      <td>{line.statement_invoice_no}</td>
                      <td>{formatDate(line.statement_date)}</td>
                      <td>{formatCurrency(line.statement_amount)}</td>
                      <td>
                        {line.found_in_ledger ? (
                          <span className="badge badge-green">Yes</span>
                        ) : (
                          <span className="badge badge-red">No</span>
                        )}
                      </td>
                      <td>{line.ledger_amount ? formatCurrency(line.ledger_amount) : "—"}</td>
                      <td>
                        {!line.found_in_ledger ? (
                          <span className="badge badge-gray">N/A</span>
                        ) : line.is_timing_difference ? (
                          <span className="badge badge-amber">Yes</span>
                        ) : (
                          <span className="badge badge-green">No</span>
                        )}
                      </td>
                      <td>
                        {!line.found_in_ledger ? (
                          <span className="badge badge-gray">N/A</span>
                        ) : line.is_balance_mismatch ? (
                          <span className="badge badge-red">
                            Yes ({formatCurrency(line.difference ?? "0")})
                          </span>
                        ) : (
                          <span className="badge badge-green">No</span>
                        )}
                      </td>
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
