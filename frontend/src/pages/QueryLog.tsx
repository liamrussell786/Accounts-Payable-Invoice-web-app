import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import type { QueryItem } from "../types";

type FilterKey = "open" | "closed" | "all";

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

function ResolveForm({ query, onResolved }: { query: QueryItem; onResolved: () => void }) {
  const [open, setOpen] = useState(false);
  const [resolution, setResolution] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await api.resolveQuery(query.id, { resolution });
      onResolved();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resolve query");
    } finally {
      setSubmitting(false);
    }
  }

  if (!open) {
    return (
      <button className="btn btn-secondary" onClick={() => setOpen(true)}>
        Resolve
      </button>
    );
  }

  return (
    <form onSubmit={handleSubmit} style={{ display: "flex", gap: 6, alignItems: "flex-start" }}>
      <input
        autoFocus
        placeholder="Resolution notes…"
        value={resolution}
        onChange={(e) => setResolution(e.target.value)}
        required
        style={{ minWidth: 220 }}
      />
      <button className="btn btn-primary" type="submit" disabled={submitting}>
        Save
      </button>
      <button className="btn btn-secondary" type="button" onClick={() => setOpen(false)}>
        Cancel
      </button>
      {error && <span style={{ color: "var(--color-red)", fontSize: 12 }}>{error}</span>}
    </form>
  );
}

export function QueryLogPage() {
  const [queries, setQueries] = useState<QueryItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<FilterKey>("open");

  function reload() {
    api
      .queries()
      .then(setQueries)
      .catch((err) => setError(err.message ?? "Failed to load queries"));
  }

  useEffect(() => {
    reload();
  }, []);

  const filtered = (queries ?? []).filter((q) => {
    if (filter === "all") return true;
    if (filter === "open") return q.status === "Open";
    return q.status === "Closed";
  });

  const openCount = (queries ?? []).filter((q) => q.status === "Open").length;
  const breachedCount = (queries ?? []).filter((q) => q.is_sla_breached).length;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Supplier Query Log</h1>
          <p className="page-subtitle">
            Every open question raised with a supplier or stakeholder, tracked to resolution.
          </p>
        </div>
      </div>

      {error && <div className="banner banner-error">{error}</div>}

      {queries !== null && (
        <div className="stat-row">
          <div className="stat-card">
            <div className="stat-value">{openCount}</div>
            <div className="stat-label">Open Queries</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{breachedCount}</div>
            <div className="stat-label">Open &gt;5 Days (SLA Breach)</div>
          </div>
        </div>
      )}

      <div className="filter-bar">
        {(["open", "closed", "all"] as FilterKey[]).map((f) => (
          <button
            key={f}
            className={`filter-pill ${filter === f ? "active" : ""}`}
            onClick={() => setFilter(f)}
          >
            {f === "open" ? "Open" : f === "closed" ? "Closed" : "All"}
          </button>
        ))}
      </div>

      <div className="card">
        {queries === null ? (
          <div className="empty-state">Loading…</div>
        ) : filtered.length === 0 ? (
          <div className="empty-state">
            <div className="empty-state-title">No queries here</div>
            <p>Raise a query from an invoice's detail page to see it tracked here.</p>
          </div>
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Invoice</th>
                <th>Supplier</th>
                <th>Type</th>
                <th>Raised By</th>
                <th>Date Raised</th>
                <th>Days Open</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((q) => (
                <tr key={q.id} style={{ cursor: "default" }}>
                  <td>
                    <Link to={`/invoices/${q.invoice_id}`} style={{ color: "var(--color-primary)", fontWeight: 600 }}>
                      {q.invoice_no}
                    </Link>
                  </td>
                  <td>{q.supplier_name}</td>
                  <td>{q.query_type}</td>
                  <td>{q.raised_by_name}</td>
                  <td>{formatDate(q.date_raised)}</td>
                  <td>
                    {q.days_open}
                    {q.is_sla_breached && (
                      <span className="badge badge-red" style={{ marginLeft: 8 }}>
                        SLA Breach
                      </span>
                    )}
                  </td>
                  <td>
                    {q.status === "Open" ? (
                      <span className="badge badge-amber">Open</span>
                    ) : (
                      <span className="badge badge-green">Closed</span>
                    )}
                  </td>
                  <td>{q.status === "Open" && <ResolveForm query={q} onResolved={reload} />}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
