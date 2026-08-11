# Classification Matrix — Every Component, A–E

**Key**
- **A** — Data → application database
- **B** — Business logic → Python code
- **C** — Reporting logic → application/Excel-style reporting layer
- **D** — Presentation → recreated (redesigned) in the web interface
- **E** — Should remain Excel-only / not migrated as-is

Most rows carry more than one tag, because a spreadsheet formula usually fuses *data*, *rule*, and *display* into one cell — separating those three is most of the point of this migration.

---

## Invoice Input

| Component | Tags | Notes |
|---|---|---|
| Invoice record schema (12 fields) | **A** | Becomes an `invoices` table. Invoice No. should stay a plain non-unique text field, *not* a primary key (see §Duplicate Check) |
| Currency/Department/Payment Terms dropdown lists | **A**, **D** | Reference tables in the DB (`currencies`, `departments`, `payment_terms`); rendered as `<select>`/combobox inputs |
| Bulk paste-in entry pattern | **D** | Redesigned as a proper form with inline validation, plus a CSV/paste-in bulk-import feature for parity with the "paste a batch of invoices" real-world habit |

## Rules

| Component | Tags | Notes |
|---|---|---|
| Price/Qty tolerance % | **A**, **B** | Value is data (an admin-editable setting); the *act* of applying it in a match comparison is business logic |
| Home Currency setting | **A** | Simple config value |
| Approval tier table (3 tiers) | **A**, **B** | Table is data; the tier-lookup function (given an amount, return reviewer count + sign-off requirement) is a pure Python function |
| Department → Business Owner/email mapping | **A** | Becomes a real `users`/`reviewers` table with a `department` FK — this is the seed of an actual roles/ownership model, not just a lookup list |
| Payment terms reference (Net Days, discount %) | **A** | Data; currently unused downstream in any calculation (see doc §5.9) — a genuine v2 opportunity, not a v1 migration blocker |
| "Nothing hardcoded" design principle | **B** | Preserve as an architectural rule for the app too: thresholds and tiers belong in config/DB, never inlined in business-logic functions |

## Triage Output

| Component | Tags | Notes |
|---|---|---|
| Row-mirror structure (Invoice Input → Triage Output) | **B** | Not migrated as a structure — becomes a computed view: either derived fields calculated on read, or a nightly/on-write recompute. No separate "mirrored table" needed once logic is in code |
| Price Match / Qty Match logic | **B** | Two pure functions: `match_price(invoice, po_amount, tolerance)`, `match_qty(...)` — straightforward, high-value unit-test targets |
| Duplicate Check (2 signatures: exact invoice no., and supplier+amount+date) | **B** | Becomes a query/service function, not a formula — this is exactly the kind of check a real DB does better than Excel (`SELECT ... GROUP BY ... HAVING COUNT(*) > 1`, or a proper unique-with-exceptions constraint) |
| Missing PO / Missing Receipt flags | **B** | Simple boolean rules |
| Currency Check | **B** | Simple rule, reads Home Currency from config (A) |
| Days to Due / Overdue flag | **B** | Compute live (don't store — it changes every day without any underlying data changing) |
| Reviewers Required (tier lookup) | **B** | Reuses the Rules tier function above |
| Decision Status (pull from Decision Log) | **B** | A query/join, not stored data — "latest decision for this invoice" |
| **Status** (6-way prioritised exception classification) | **B** | The single most important piece of logic in the whole workbook. Migrate the exact priority order (Duplicate > Missing PO > Currency > Price > Qty > Ready) as one well-named, well-tested function — this is the workbook's core intellectual property |
| Conditional formatting (red/orange/yellow/green by flag) | **D** | Recreated as status badges/chips/colour tokens in the UI design system — not literal cell fills |

## Decision Log

| Component | Tags | Notes |
|---|---|---|
| Decision record schema | **A** | `decisions` table: invoice_id (FK), reviewer_id (FK), decision, date, comments |
| Decision enum validation (Approved/Rejected/Sent Back for Query) | **A**, **B** | Enum type in DB + validated in the API layer, not just a UI dropdown |
| Days to Decision | **B**, **C** | Simple derived value at write-time; feeds a reporting KPI |
| "One decision per invoice" assumption | **B** | Worth *improving*, not just porting: model decisions as a proper append-only log (multiple rows per invoice over time is normal — re-review, appeal, correction) and define "current decision" as the latest row. This fixes the duplicate-invoice-number ambiguity documented in the spreadsheet for free |

## Supplier Query Log

| Component | Tags | Notes |
|---|---|---|
| Query record schema | **A** | `queries` table: invoice_id (FK, proper relationship this time, not string-matched), type, raised_by, date_raised, resolution, date_resolved, status |
| Instant invoice lookup box | **B**, **D** | Backend: a single "get invoice detail" endpoint. Frontend: this *is* the invoice detail page, not a separate search box — the spreadsheet's biggest UX limitation (one invoice at a time, no navigation) disappears entirely in a web app |
| Days Open ageing | **B** | Live-computed, not stored |
| >5-day-open SLA flag | **B**, **D** | The 5-day constant should live in config (A) next to the identical constant in Approval Routing (see next), not be hardcoded twice as it is today |

## Approval Routing

| Component | Tags | Notes |
|---|---|---|
| Whole sheet | **C**, **D** | This *is* a report (a saved query: "invoices pending decision, with routing info"), not a data table of its own — redesign as a reviewer's task inbox / worklist view, not a spreadsheet-style grid |
| Business Owner/email routing lookup | **B** | Reuses the Rules department-mapping data (A) |
| Days Pending / Stale flag | **B** | Same 5-day constant as above — **centralise this as one config value**, used by both the query log and the routing view |

## Payment Run Builder

| Component | Tags | Notes |
|---|---|---|
| Cutoff-window input (days) | **A**, **D** | A user-adjustable report parameter, not permanent data — session/query-param, with a sensible stored default |
| "Payable" business rule (Approved AND due ≤ cutoff) | **B** | A pure filter function — this is the actual business rule worth preserving |
| Supplier-grouped summary (SUMIFS/COUNTIFS) | **C** | A `GROUP BY supplier` query — trivial in SQL |
| Rank-and-INDEX/MATCH helper-column technique | **E** *(retire, don't port)* | This entire mechanism exists only because Excel lacks a native filtered/sorted view without volatile array functions. It has zero business meaning — a SQL `WHERE ... ORDER BY` replaces ~50 formulas' worth of plumbing. Document it as clever prior art; do not carry the *pattern* forward |
| Running subtotal | **C** | Cumulative sum in the report/export layer, or computed client-side for the payment-run view |
| Detail tables (Ready to Pay / Pending) | **D** | Two views/tabs in the UI, backed by the same filter function (B) with the condition inverted |

## Creditor Reconciliation

| Component | Tags | Notes |
|---|---|---|
| Statement paste-in area | **A**, **D** | `statement_lines` table; UI becomes a proper CSV/PDF-statement upload with a parsed preview, not a raw paste-in grid |
| Found in Ledger / Timing Difference / Balance Mismatch logic | **B** | Three more pure, testable functions — the same "reconciliation" pattern generalises well to future feeds (bank statement reconciliation, GL reconciliation) |
| Totals block (Statement/Ledger/Variance) | **C** | Computed report summary |
| Matching purely on invoice number (no fuzzy/alternate-reference matching) | **B** *(gap to close, not just port)* | A real opportunity for the "AI-assisted" angle — fuzzy/AI-assisted matching when a supplier cites a different reference than AP's invoice number |

## Dashboard

| Component | Tags | Notes |
|---|---|---|
| 6 KPI tiles | **C** | Aggregation queries, computed on demand or cached with a short TTL |
| Exception Breakdown table | **C** | `GROUP BY exception_type` |
| Pending-by-Owner table | **C** | `GROUP BY reviewer` |
| 2 native Excel BarCharts | **D** | Redesigned entirely with a web charting library (not a literal re-skin) — same underlying data, genuinely different visual language as requested |
| Absence of any true PivotTable | *(finding)* | Confirms all "reporting" in the workbook is really just SQL aggregation wearing a spreadsheet costume — good news, it maps to the app's reporting layer with no conceptual translation needed |

## README (workbook tab)

| Component | Tags | Notes |
|---|---|---|
| Sheet-by-sheet guide, colour key, assumptions | **E** *(superseded by this doc set)*, informs **D** | The content's *job* — orienting a new user/reviewer — becomes onboarding/help content in the app (an About/Help page), not a literal migrated artifact |

## The Workbook Itself

| Component | Tags | Notes |
|---|---|---|
| `AP_Invoice_Triage_Toolkit.xlsx` | **E** | Remains untouched as (1) the specification of record for this migration, (2) a portable/offline fallback tool, and (3) the interim tool for any workflow not yet built in the app (see Migration Plan, Phase gaps) |
| CSV/XLSX export of app data | **D** *(new capability, not a port)* | Recommended app feature: any AP manager who wants to do free-form ad hoc analysis should be able to export a working view straight into Excel — this is the "stays available in Excel" story done properly, as an escape hatch rather than a parallel system |
