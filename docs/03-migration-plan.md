# Migration Plan — From Workbook to Web Application

This plan turns the classification in `02-classification-matrix.md` into an ordered build sequence. It proposes a stack and a data model; both are flagged as **decisions for you to confirm**, not commitments — nothing gets built until you say go.

---

## Guiding principles (carried over from the workbook, non-negotiable)

1. **No auto-approval, ever.** Every screen that touches a decision must require a named user action. This is the single rule most worth protecting through the rewrite.
2. **Nothing hardcoded.** Tolerances, tiers, the 5-day staleness threshold, department mappings — all config, all editable, all in one place (an admin/config section), never inlined in business-logic functions.
3. **Business logic lives in one layer, once.** The workbook accidentally proved this is possible — every sheet reads from Rules, nothing duplicates a threshold... except the 5-day staleness constant, which *did* get duplicated (Approval Routing and Supplier Query Log independently). The app should have zero such duplication — one function, called from wherever it's needed.
4. **Presentation is not logic.** The spreadsheet's colour-coded cells did double duty as both signal and structure. In the app, define status/exception types as a proper backend enum, and let the frontend own how it's *displayed* (badge, colour, icon) entirely separately.

---

## Confirmed technical stack

| Layer | Choice | Why |
|---|---|---|
| Backend API | **Python + FastAPI** | Typed, fast to build, natural fit for the pure-function business logic identified in the classification matrix (each Triage rule becomes one testable function behind a thin API layer) |
| Database | **PostgreSQL** | Real foreign keys and constraints finally let us fix the "invoice number isn't actually unique" problem properly, and enum types map cleanly to Decision/Status |
| ORM | **SQLAlchemy** | Standard pairing with FastAPI |
| Frontend | **React + TypeScript** | Component-based, most room for a genuinely different, polished visual language from Excel — a status-driven queue/inbox UI, not a grid |
| Charts | A web charting library (e.g. Recharts) | Direct successor to the two Dashboard BarCharts — different look, same underlying aggregation queries |
| Auth | Deferred to Phase 6 | The workbook has no real identity layer (reviewer names are free text); the app needs one before "who decided this" means anything |

## Confirmed seed data approach

**The app starts empty.** No sample invoices are migrated from the workbook. The 50 sample rows remain in the spreadsheet only, as a reference dataset for comparing behaviour during development (e.g. as test fixtures in Phase 2), not as live app data.

---

## Proposed data model (first pass)

Derived directly from the Cross-Sheet Relationships section of the documentation, with the fixes noted in the classification matrix already folded in (proper FKs, decisions as an append-only log, invoice number non-unique).

```
suppliers            (id, name)
departments          (id, name)
reviewers            (id, name, email, department_id FK)        -- was: Rules Dept→Owner mapping
payment_terms        (id, name, net_days, discount_pct, discount_days)
approval_tiers       (id, min_value, max_value, reviewers_required, owner_signoff_required)
config               (key, value)                                -- tolerances, home currency, staleness_days, cutoff_days default

invoices             (id, invoice_no, supplier_id FK, invoice_date, due_date,
                       amount, currency, po_number, po_amount,
                       qty_ordered, qty_received, department_id FK, payment_terms_id FK)
                       -- invoice_no: indexed, NOT unique — duplicate detection is a query, not a constraint

decisions            (id, invoice_id FK, reviewer_id FK, decision, decided_at, comments)
                       -- append-only; "current decision" = latest row per invoice_id

queries              (id, invoice_id FK, query_type, raised_by FK, date_raised,
                       resolution, date_resolved, status)

statement_lines      (id, supplier_id FK, statement_invoice_no, statement_date, statement_amount)
```

**Derived, not stored** (computed on read — these were formulas, not data, and should stay that way):
exception flags (price/qty/duplicate/missing-PO/missing-receipt/currency), days-to-due, overdue flag, status classification, reviewers-required, decision status, days-pending, stale flag, days-open, payable/pending-payment membership, all Dashboard KPIs.

This distinction — *stored data* vs *derived-on-read logic* — is the actual architectural upgrade this migration buys you. The spreadsheet had to physically materialise Triage Output as a second copy of every invoice row because formulas need cells to live in; a database doesn't have that constraint.

---

## Phased roadmap

### Phase 0 — Documentation (this deliverable)
Complete. Nothing built yet.

### Phase 1 — Schema & seed data
- Stand up the data model above.
- Seed only genuine configuration: the Rules values (tolerances, approval tiers, payment terms reference, staleness/cutoff thresholds) and reference lists (currencies, departments) — no invoices, decisions, or queries. The app starts with real config but zero transactional data.
- The workbook's 50 sample invoices remain reference-only, reused as test fixtures in Phase 2 (they already exercise every exception type deliberately).

### Phase 2 — Core business logic (Python, unit-tested)
Every function in the classification matrix's **B** column, built and tested against the *exact same cases* the workbook's sample data already exercises (its deliberate duplicates, currency mismatches, missing POs, etc. become your test fixtures for free):
- `match_price`, `match_qty`
- `check_duplicate` (both signatures)
- `check_missing_po`, `check_missing_receipt`, `check_currency`
- `classify_status` (the 6-way priority function — the most important one)
- `get_reviewers_required` (tier lookup)
- `get_current_decision`, `days_to_decision`
- `is_stale` (single shared implementation, config-driven threshold)
- `is_payable` (Approved + due-within-cutoff filter)
- reconciliation functions (`found_in_ledger`, `timing_difference`, `balance_mismatch`)

### Phase 3 — Triage queue (the core screen)
The web equivalent of Triage Output + the Supplier Query Log's lookup box, merged into one experience:
- An invoice queue/inbox, filterable and sortable by status — replaces the "dense grid" pattern with something closer to a real work queue
- An invoice detail view (this *is* the old lookup box, but as a proper page every invoice gets, not a single search field)
- Decision recording, with mandatory reviewer identity — the "no auto-approval" rule made structurally impossible to bypass, not just discouraged by convention

### Phase 4 — Workflow screens
- Approval Routing → reviewer worklist/inbox view
- Supplier Query Log → query tracker with SLA (>5 day) indicators
- Payment Run Builder → payment-run screen (supplier summary + ready-to-pay + pending), built on `is_payable()` from Phase 2 with a trivial `WHERE`/`ORDER BY` in place of the rank-and-INDEX/MATCH workaround

### Phase 5 — Reconciliation & reporting
- Creditor Reconciliation → statement upload/paste + reconciliation results
- Dashboard → KPI tiles + 2 redesigned charts, same underlying aggregations

### Phase 6 — Identity, polish, and the "AI-assisted" angle
This is where the brief's "built by someone who understands AP *and* uses AI to work efficiently" gets demonstrated concretely, not just claimed. Candidate features (for discussion, not yet scoped):
- **Fuzzy/AI-assisted statement matching** — closes the exact gap flagged in the reconciliation logic (today: invoice-number-only matching)
- **Natural-language query over the invoice queue** ("show me everything Priya's waited on more than a week")
- **Drafted supplier query emails** — an LLM-drafted first pass of the query text in the Supplier Query Log, for a human to edit and send, consistent with the workbook's "AI assists, human decides" philosophy applied to the *whole app*, not just payment decisions
- **Anomaly detection beyond exact duplicate matching** — near-duplicate detection (fuzzy supplier name + close amount/date) as a second-tier warning below the hard "Hold" block
- Proper auth/roles (this is also a prerequisite for Phase 3's "mandatory reviewer identity" to mean anything in production)
- CSV/XLSX export of any view — the "still available in Excel when you want it" escape hatch, done as a feature rather than a parallel file

---

## Explicit gaps and decisions carried over from the workbook (not fixed by migration alone — need your call)

1. Early-payment discount terms are captured but never used in a calculation — worth adding as a real "discount capture" metric, or leave as reference data for now?
2. No FX conversion — multi-currency is still flag-only unless you want real conversion in scope.
3. Segregation of duties is a reviewer *count*, not an enforced "must not be the same person" identity check — needs an auth/roles model to actually enforce, which is Phase 6.
4. The payment run gates only on Approved + due date — no currency grouping or bank-file shape. Fine for v1 parity with the workbook; flag if you want more.

---

## What does *not* move

Per the classification matrix: the rank-and-INDEX/MATCH filtering technique in Payment Run Builder is Excel-only plumbing with no business meaning and won't be reproduced. The workbook itself stays exactly where it is, untouched, as the specification of record and an offline fallback — this plan describes building *alongside* it, not replacing it.
