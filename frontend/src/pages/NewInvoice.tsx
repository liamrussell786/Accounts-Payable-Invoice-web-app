import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { Currency, Department, PaymentTerm, Supplier } from "../types";

const emptyForm = {
  invoice_no: "",
  supplier_name: "",
  invoice_date: "",
  due_date: "",
  amount: "",
  currency_code: "GBP",
  po_number: "",
  po_amount: "",
  qty_ordered: "",
  qty_received: "",
  department_id: "",
  payment_terms_id: "",
};

export function NewInvoicePage() {
  const navigate = useNavigate();
  const [departments, setDepartments] = useState<Department[]>([]);
  const [paymentTerms, setPaymentTerms] = useState<PaymentTerm[]>([]);
  const [currencies, setCurrencies] = useState<Currency[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [form, setForm] = useState(emptyForm);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api.departments().then(setDepartments).catch(() => {});
    api.paymentTerms().then(setPaymentTerms).catch(() => {});
    api.currencies().then(setCurrencies).catch(() => {});
    api.suppliers().then(setSuppliers).catch(() => {});
  }, []);

  function set<K extends keyof typeof form>(key: K, value: string) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  const hasPo = form.po_number.trim().length > 0;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const invoice = await api.createInvoice({
        invoice_no: form.invoice_no,
        supplier_name: form.supplier_name,
        invoice_date: form.invoice_date,
        due_date: form.due_date,
        amount: form.amount,
        currency_code: form.currency_code,
        po_number: form.po_number || null,
        po_amount: hasPo && form.po_amount ? form.po_amount : null,
        qty_ordered: hasPo && form.qty_ordered ? Number(form.qty_ordered) : null,
        qty_received: hasPo && form.qty_received ? Number(form.qty_received) : null,
        department_id: Number(form.department_id),
        payment_terms_id: Number(form.payment_terms_id),
      });
      navigate(`/invoices/${invoice.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create invoice");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">New Invoice</h1>
          <p className="page-subtitle">
            It'll be matched against its PO and triaged automatically the moment you save it.
          </p>
        </div>
      </div>

      {error && <div className="banner banner-error">{error}</div>}

      <form className="card card-pad" onSubmit={handleSubmit}>
        <div className="section-title">Invoice</div>
        <div className="form-grid">
          <div className="form-field">
            <label>Invoice No.</label>
            <input
              required
              value={form.invoice_no}
              onChange={(e) => set("invoice_no", e.target.value)}
              placeholder="INV-1001"
            />
          </div>
          <div className="form-field">
            <label>Supplier</label>
            <input
              required
              list="supplier-options"
              value={form.supplier_name}
              onChange={(e) => set("supplier_name", e.target.value)}
              placeholder="Type to search or add new"
            />
            <datalist id="supplier-options">
              {suppliers.map((s) => (
                <option key={s.id} value={s.name} />
              ))}
            </datalist>
          </div>
          <div className="form-field">
            <label>Invoice Date</label>
            <input
              required
              type="date"
              value={form.invoice_date}
              onChange={(e) => set("invoice_date", e.target.value)}
            />
          </div>
          <div className="form-field">
            <label>Due Date</label>
            <input required type="date" value={form.due_date} onChange={(e) => set("due_date", e.target.value)} />
          </div>
          <div className="form-field">
            <label>Amount</label>
            <input
              required
              type="number"
              step="0.01"
              min="0.01"
              value={form.amount}
              onChange={(e) => set("amount", e.target.value)}
            />
          </div>
          <div className="form-field">
            <label>Currency</label>
            <select value={form.currency_code} onChange={(e) => set("currency_code", e.target.value)}>
              {currencies.map((c) => (
                <option key={c.code} value={c.code}>
                  {c.code} — {c.name}
                </option>
              ))}
            </select>
          </div>
          <div className="form-field">
            <label>Department / Cost Centre</label>
            <select required value={form.department_id} onChange={(e) => set("department_id", e.target.value)}>
              <option value="" disabled>
                Select…
              </option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
          </div>
          <div className="form-field">
            <label>Payment Terms</label>
            <select
              required
              value={form.payment_terms_id}
              onChange={(e) => set("payment_terms_id", e.target.value)}
            >
              <option value="" disabled>
                Select…
              </option>
              {paymentTerms.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="section-title" style={{ marginTop: 24 }}>
          Purchase Order{" "}
          <span style={{ textTransform: "none", fontWeight: 400 }}>
            (leave blank if there is no PO on file — this will Escalate for review)
          </span>
        </div>
        <div className="form-grid">
          <div className="form-field">
            <label>PO Number</label>
            <input value={form.po_number} onChange={(e) => set("po_number", e.target.value)} placeholder="PO-4001" />
          </div>
          <div className="form-field">
            <label>PO Amount</label>
            <input
              type="number"
              step="0.01"
              min="0"
              disabled={!hasPo}
              value={form.po_amount}
              onChange={(e) => set("po_amount", e.target.value)}
            />
          </div>
          <div className="form-field">
            <label>Qty Ordered</label>
            <input
              type="number"
              min="0"
              disabled={!hasPo}
              value={form.qty_ordered}
              onChange={(e) => set("qty_ordered", e.target.value)}
            />
          </div>
          <div className="form-field">
            <label>Qty Received</label>
            <input
              type="number"
              min="0"
              disabled={!hasPo}
              value={form.qty_received}
              onChange={(e) => set("qty_received", e.target.value)}
            />
          </div>
        </div>

        <div style={{ marginTop: 24, display: "flex", gap: 10 }}>
          <button className="btn btn-primary" type="submit" disabled={submitting}>
            {submitting ? "Saving…" : "Save Invoice"}
          </button>
          <button className="btn btn-secondary" type="button" onClick={() => navigate("/")}>
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
}
