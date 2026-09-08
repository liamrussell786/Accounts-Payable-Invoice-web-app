import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/client";
import { DecisionBadge, StatusBadge } from "../components/StatusBadge";
import type { Department, DecisionType, InvoiceDetail, MatchResult, Reviewer } from "../types";

function formatCurrency(amount: string, currency: string): string {
  return new Intl.NumberFormat("en-GB", { style: "currency", currency }).format(Number(amount));
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

function MatchBadge({ value }: { value: MatchResult }) {
  if (value === "MATCH") return <span className="badge badge-green">Match</span>;
  if (value === "MISMATCH") return <span className="badge badge-red">Mismatch</span>;
  return <span className="badge badge-gray">N/A</span>;
}

function FlagBadge({ flagged, onLabel, offLabel }: { flagged: boolean; onLabel: string; offLabel: string }) {
  return flagged ? (
    <span className="badge badge-red">{onLabel}</span>
  ) : (
    <span className="badge badge-green">{offLabel}</span>
  );
}

function QueryResolveInline({ onResolve }: { onResolve: (resolution: string) => void }) {
  const [open, setOpen] = useState(false);
  const [resolution, setResolution] = useState("");

  if (!open) {
    return (
      <button className="btn btn-secondary" type="button" onClick={() => setOpen(true)}>
        Resolve
      </button>
    );
  }
  return (
    <div style={{ display: "flex", gap: 6, marginTop: 8 }}>
      <input
        autoFocus
        placeholder="Resolution notes…"
        value={resolution}
        onChange={(e) => setResolution(e.target.value)}
        style={{ flex: 1 }}
      />
      <button
        className="btn btn-primary"
        type="button"
        disabled={!resolution}
        onClick={() => onResolve(resolution)}
      >
        Save
      </button>
    </div>
  );
}

export function InvoiceDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [invoice, setInvoice] = useState<InvoiceDetail | null>(null);
  const [reviewers, setReviewers] = useState<Reviewer[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [error, setError] = useState<string | null>(null);

  const [showAddReviewer, setShowAddReviewer] = useState(false);
  const [newReviewerName, setNewReviewerName] = useState("");
  const [newReviewerEmail, setNewReviewerEmail] = useState("");
  const [newReviewerDept, setNewReviewerDept] = useState<string>("");
  const [newReviewerIsOwner, setNewReviewerIsOwner] = useState(false);

  const [reviewerId, setReviewerId] = useState<string>("");
  const [decisionType, setDecisionType] = useState<DecisionType>("Approved");
  const [comments, setComments] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const [showRaiseQuery, setShowRaiseQuery] = useState(false);
  const [queryType, setQueryType] = useState("");
  const [queryRaisedById, setQueryRaisedById] = useState("");
  const [querySubmitting, setQuerySubmitting] = useState(false);

  function reload() {
    if (!id) return;
    api.invoice(Number(id)).then(setInvoice).catch((err) => setError(err.message));
  }

  useEffect(() => {
    reload();
    api.reviewers().then(setReviewers).catch(() => {});
    api.departments().then(setDepartments).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  async function handleAddReviewer(e: React.FormEvent) {
    e.preventDefault();
    try {
      const reviewer = await api.createReviewer({
        name: newReviewerName,
        email: newReviewerEmail,
        department_id: newReviewerDept ? Number(newReviewerDept) : null,
        is_business_owner: newReviewerIsOwner,
      });
      setReviewers((prev) => [...prev, reviewer]);
      setReviewerId(String(reviewer.id));
      setShowAddReviewer(false);
      setNewReviewerName("");
      setNewReviewerEmail("");
      setNewReviewerDept("");
      setNewReviewerIsOwner(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add reviewer");
    }
  }

  async function handleRecordDecision(e: React.FormEvent) {
    e.preventDefault();
    if (!invoice || !reviewerId) return;
    setSubmitting(true);
    setError(null);
    try {
      await api.recordDecision(invoice.id, {
        reviewer_id: Number(reviewerId),
        decision: decisionType,
        comments: comments || null,
      });
      setComments("");
      reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to record decision");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRaiseQuery(e: React.FormEvent) {
    e.preventDefault();
    if (!invoice || !queryRaisedById) return;
    setQuerySubmitting(true);
    setError(null);
    try {
      await api.createQuery(invoice.id, {
        query_type: queryType,
        raised_by_id: Number(queryRaisedById),
      });
      setQueryType("");
      setShowRaiseQuery(false);
      reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to raise query");
    } finally {
      setQuerySubmitting(false);
    }
  }

  async function handleResolveQuery(queryId: number, resolution: string) {
    try {
      await api.resolveQuery(queryId, { resolution });
      reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resolve query");
    }
  }

  if (error && !invoice) {
    return <div className="banner banner-error">{error}</div>;
  }
  if (!invoice) {
    return <div className="empty-state">Loading…</div>;
  }

  const t = invoice.triage;

  return (
    <div>
      <div className="page-header">
        <div>
          <Link to="/" className="page-subtitle">
            ← Back to queue
          </Link>
          <h1 className="page-title" style={{ marginTop: 6 }}>
            {invoice.invoice_no}
          </h1>
          <div style={{ marginTop: 8, display: "flex", gap: 8, alignItems: "center" }}>
            <StatusBadge status={t.status} />
            {t.is_overdue && <span className="badge badge-red">Overdue</span>}
            {t.is_stale && <span className="badge badge-amber">Stale — awaiting decision</span>}
          </div>
        </div>
      </div>

      {error && <div className="banner banner-error">{error}</div>}

      <div className="detail-grid">
        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
          <div className="card card-pad">
            <div className="section-title">Invoice Details</div>
            <div className="kv-list">
              <div className="kv-item">
                <div className="kv-label">Supplier</div>
                <div className="kv-value">{invoice.supplier_name}</div>
              </div>
              <div className="kv-item">
                <div className="kv-label">Department</div>
                <div className="kv-value">{invoice.department_name}</div>
              </div>
              <div className="kv-item">
                <div className="kv-label">Invoice Date</div>
                <div className="kv-value">{formatDate(invoice.invoice_date)}</div>
              </div>
              <div className="kv-item">
                <div className="kv-label">Due Date</div>
                <div className="kv-value">{formatDate(invoice.due_date)}</div>
              </div>
              <div className="kv-item">
                <div className="kv-label">Invoice Amount</div>
                <div className="kv-value">{formatCurrency(invoice.amount, invoice.currency_code)}</div>
              </div>
              <div className="kv-item">
                <div className="kv-label">PO Number</div>
                <div className="kv-value">{invoice.po_number ?? "—"}</div>
              </div>
              <div className="kv-item">
                <div className="kv-label">PO Amount</div>
                <div className="kv-value">
                  {invoice.po_amount ? formatCurrency(invoice.po_amount, invoice.currency_code) : "—"}
                </div>
              </div>
              <div className="kv-item">
                <div className="kv-label">Qty Ordered / Received</div>
                <div className="kv-value">
                  {invoice.qty_ordered ?? "—"} / {invoice.qty_received ?? "—"}
                </div>
              </div>
            </div>
          </div>

          <div className="card card-pad">
            <div className="section-title">Exception Breakdown</div>
            <div className="flag-row">
              <span>Price Match</span>
              <MatchBadge value={t.price_match} />
            </div>
            <div className="flag-row">
              <span>Quantity Match</span>
              <MatchBadge value={t.qty_match} />
            </div>
            <div className="flag-row">
              <span>Duplicate Check</span>
              <FlagBadge flagged={t.is_duplicate} onLabel="Duplicate" offLabel="OK" />
            </div>
            <div className="flag-row">
              <span>Missing PO</span>
              <FlagBadge flagged={t.is_missing_po} onLabel="Missing" offLabel="OK" />
            </div>
            <div className="flag-row">
              <span>Missing Receipt</span>
              <FlagBadge flagged={t.is_missing_receipt} onLabel="Missing Receipt" offLabel="OK" />
            </div>
            <div className="flag-row">
              <span>PO Data (amount and quantities)</span>
              <FlagBadge flagged={t.is_incomplete_po} onLabel="Incomplete" offLabel={t.is_missing_po ? "N/A" : "Complete"} />
            </div>
            <div className="flag-row">
              <span>Currency Check</span>
              <MatchBadge value={t.currency_match} />
            </div>
          </div>

          <div className="card card-pad">
            <div className="section-title">Decision History</div>
            {invoice.decisions.length === 0 ? (
              <p style={{ color: "var(--color-text-muted)", fontSize: 14 }}>
                No decision has been recorded yet.
              </p>
            ) : (
              invoice.decisions.map((d) => (
                <div className="decision-item" key={d.id}>
                  <div className="decision-item-head">
                    <DecisionBadge decision={d.decision} />
                    <span className="decision-item-meta">
                      {d.reviewer_name} · {formatDate(d.decided_at)}
                    </span>
                  </div>
                  {d.comments && <div className="decision-item-comment">{d.comments}</div>}
                </div>
              ))
            )}
          </div>

          <div className="card card-pad">
            <div className="section-title">Supplier Queries</div>
            {invoice.queries.length === 0 ? (
              <p style={{ color: "var(--color-text-muted)", fontSize: 14, marginBottom: 14 }}>
                No queries raised on this invoice.
              </p>
            ) : (
              invoice.queries.map((q) => (
                <div className="decision-item" key={q.id}>
                  <div className="decision-item-head">
                    <span className={`badge ${q.status === "Open" ? "badge-amber" : "badge-green"}`}>
                      {q.status}
                    </span>
                    <span className="decision-item-meta">
                      {q.query_type} · {q.raised_by_name} · {formatDate(q.date_raised)} · {q.days_open}d open
                      {q.is_sla_breached && (
                        <span className="badge badge-red" style={{ marginLeft: 8 }}>
                          SLA Breach
                        </span>
                      )}
                    </span>
                  </div>
                  {q.resolution && <div className="decision-item-comment">{q.resolution}</div>}
                  {q.status === "Open" && (
                    <QueryResolveInline onResolve={(resolution) => handleResolveQuery(q.id, resolution)} />
                  )}
                </div>
              ))
            )}

            {showRaiseQuery ? (
              <form
                onSubmit={handleRaiseQuery}
                style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 14 }}
              >
                <div className="form-field">
                  <label>Query Type</label>
                  <input
                    value={queryType}
                    onChange={(e) => setQueryType(e.target.value)}
                    placeholder="Price Discrepancy"
                    required
                  />
                </div>
                <div className="form-field">
                  <label>Raised By</label>
                  <select value={queryRaisedById} onChange={(e) => setQueryRaisedById(e.target.value)} required>
                    <option value="" disabled>
                      Select a reviewer…
                    </option>
                    {reviewers.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                  <button className="btn btn-primary" type="submit" disabled={querySubmitting}>
                    Raise Query
                  </button>
                  <button className="btn btn-secondary" type="button" onClick={() => setShowRaiseQuery(false)}>
                    Cancel
                  </button>
                </div>
              </form>
            ) : (
              <button className="btn btn-secondary" type="button" style={{ marginTop: 14 }} onClick={() => setShowRaiseQuery(true)}>
                + Raise a Query
              </button>
            )}
          </div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
          <div className="card card-pad">
            <div className="section-title">Routing</div>
            <div className="kv-list">
              <div className="kv-item">
                <div className="kv-label">Reviewer Approvals</div>
                <div className="kv-value">{t.reviewers_approved} / {t.reviewers_required}</div>
              </div>
              <div className="kv-item">
                <div className="kv-label">Owner Sign-off</div>
                <div className="kv-value">{t.owner_signoff_required ? (t.owner_approved ? "Received" : "Required — outstanding") : "Not required"}</div>
              </div>
              <div className="kv-item">
                <div className="kv-label">Business Owner</div>
                <div className="kv-value">{invoice.business_owner_name ?? "Unassigned"}</div>
              </div>
              {invoice.triage.days_pending !== null && (
                <div className="kv-item">
                  <div className="kv-label">Days Pending</div>
                  <div className="kv-value">{invoice.triage.days_pending}</div>
                </div>
              )}
            </div>
          </div>

          <div className="card card-pad">
            <div className="section-title">Record a Decision</div>
            <p style={{ fontSize: 13, color: "var(--color-text-muted)", marginTop: -4, marginBottom: 14 }}>
              Each reviewer counts once. Required owner sign-off is additional to reviewer approvals.
              A rejection or query resets the approvals; a new review round needs fresh sign-offs.
            </p>
            <form onSubmit={handleRecordDecision} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div className="form-field">
                <label>Reviewer</label>
                <select value={reviewerId} onChange={(e) => setReviewerId(e.target.value)} required>
                  <option value="" disabled>
                    Select a reviewer…
                  </option>
                  {reviewers.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.name} ({r.email})
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  className="hint"
                  style={{ background: "none", border: "none", color: "var(--color-primary)", cursor: "pointer", padding: 0, textAlign: "left" }}
                  onClick={() => setShowAddReviewer((v) => !v)}
                >
                  {showAddReviewer ? "Cancel" : "+ Add a new reviewer"}
                </button>
              </div>

              {showAddReviewer && (
                <div className="card card-pad" style={{ background: "var(--color-gray-tint)" }}>
                  <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                    <div className="form-field">
                      <label>Name</label>
                      <input value={newReviewerName} onChange={(e) => setNewReviewerName(e.target.value)} />
                    </div>
                    <div className="form-field">
                      <label>Email</label>
                      <input
                        type="email"
                        value={newReviewerEmail}
                        onChange={(e) => setNewReviewerEmail(e.target.value)}
                      />
                    </div>
                    <div className="form-field">
                      <label>Department</label>
                      <select value={newReviewerDept} onChange={(e) => setNewReviewerDept(e.target.value)}>
                        <option value="">—</option>
                        {departments.map((d) => (
                          <option key={d.id} value={d.id}>
                            {d.name}
                          </option>
                        ))}
                      </select>
                    </div>
                    <label style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13 }}>
                      <input
                        type="checkbox"
                        checked={newReviewerIsOwner}
                        onChange={(e) => setNewReviewerIsOwner(e.target.checked)}
                        style={{ width: "auto" }}
                      />
                      Business Owner for this department
                    </label>
                    <button className="btn btn-secondary" onClick={handleAddReviewer} type="button">
                      Add Reviewer
                    </button>
                  </div>
                </div>
              )}

              <div className="form-field">
                <label>Decision</label>
                <select value={decisionType} onChange={(e) => setDecisionType(e.target.value as DecisionType)}>
                  <option value="Approved">Approved</option>
                  <option value="Rejected">Rejected</option>
                  <option value="Sent Back for Query">Sent Back for Query</option>
                </select>
              </div>

              <div className="form-field">
                <label>Comments</label>
                <textarea rows={3} value={comments} onChange={(e) => setComments(e.target.value)} />
              </div>

              <button className="btn btn-primary" type="submit" disabled={!reviewerId || submitting}>
                {submitting ? "Recording…" : "Record Decision"}
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
