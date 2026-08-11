# AP Invoice Triage Toolkit — Spreadsheet Documentation

**Source file:** `AI powered AP spreadsheet/AP_Invoice_Triage_Toolkit.xlsx` (untouched, read-only reference for this project)
**Purpose of this document:** a complete technical and business inventory of the existing Excel workbook, as the factual basis for planning a web application. Nothing here has been rewritten — it is a description of what already exists.

---

## 1. Workbook Overview & the AP Workflow It Represents

The workbook models a **purchase-order-backed invoice triage process** for an Accounts Payable function, end to end:

```
Invoice arrives → entered (Invoice Input)
   → auto-matched against its PO (Triage Output)
   → exceptions routed to the right people (Approval Routing)
   → a human reviews and records a decision (Decision Log)
   → open questions tracked separately until resolved (Supplier Query Log)
   → approved + due invoices are grouped into a payment run (Payment Run Builder)
   → supplier statements are reconciled against the ledger (Creditor Reconciliation)
   → the whole queue is monitored (Dashboard)
```

**Governing principle:** the workbook never auto-approves. Every sheet either *classifies* an invoice (Triage Output), *routes* it to a person (Approval Routing, Rules tiers), or *records what a person decided* (Decision Log). This is deliberate segregation of duties, not an accident of design — it is the single most important business rule to preserve in any successor system.

**Matching discipline:** zero-tolerance by default. Price and quantity tolerances are configurable (`Rules!B5`, `Rules!B6`) but ship at 0%, meaning *any* variance is flagged rather than silently accepted.

---

## 2. Worksheet Inventory

| # | Sheet | Purpose | Row-level unit |
|---|---|---|---|
| — | README | Human-readable overview, sheet guide, colour key, assumptions. Not a data sheet. | n/a |
| 1 | Invoice Input | Single entry point for every new invoice | 1 row = 1 invoice |
| 2 | Rules | Configuration: tolerances, approval tiers, department/owner mapping, payment terms, currency list | Multiple small config tables |
| 3 | Triage Output | Derived: every invoice re-evaluated against Rules for exceptions | 1 row = 1 invoice (mirrors Invoice Input row-for-row) |
| 4 | Decision Log | Human decisions: Approved / Rejected / Sent Back for Query | 1 row = 1 decision event |
| 5 | Supplier Query Log | Open questions raised with suppliers/stakeholders, tracked to resolution | 1 row = 1 query |
| 6 | Approval Routing | Who needs to review what, and staleness | 1 row = 1 invoice (mirrors Triage Output) |
| 7 | Payment Run Builder | What's actually payable now, grouped by supplier | Summary table (per supplier) + 2 detail tables (per invoice) |
| 8 | Creditor Reconciliation | Supplier statement vs ledger reconciliation | 1 row = 1 statement line |
| 9 | Dashboard | KPIs and 2 charts | Aggregate only, no row-level data |

---

## 3. Per-Sheet Deep Dive

### 3.1 Invoice Input

**Table columns (A–L):**

| Col | Field | Type | Notes |
|---|---|---|---|
| A | Invoice No. | Text | Free entry — *not* enforced unique at entry (uniqueness is checked downstream) |
| B | Supplier | Text | Free entry |
| C | Invoice Date | Date | |
| D | Due Date | Date | |
| E | Invoice Amount | Number | Invoice's own currency |
| F | Currency | Text, dropdown | GBP / USD / EUR |
| G | PO Number | Text | Blank = no PO on file |
| H | PO Amount | Number | Blank when no PO |
| I | Qty Ordered | Number | |
| J | Qty Received | Number | 0 = nothing received yet |
| K | Department/Cost Centre | Text, dropdown | Sourced from Rules |
| L | Payment Terms | Text, dropdown | Sourced from Rules |

**Validation rules (data validation, list-type):**
- F (Currency): list = `Rules!$A$34:$A$36`
- K (Department): list = `Rules!$A$18:$A$23`
- L (Payment Terms): list = `Rules!$A$27:$A$30`

**No formulas** — this is the only pure-input sheet besides Rules and the paste-in area of Creditor Reconciliation.

**Business rule embedded in structure, not formula:** PO Amount/Qty Ordered are captured *at invoice entry* rather than pulled from a live PO system — i.e., the workbook assumes AP staff transcribe the PO's expected value onto the invoice row. This is a significant scope boundary (see §7, Assumptions).

---

### 3.2 Rules

The single configuration table. Nothing is hardcoded into any other sheet's formulas — everything downstream reads from here via absolute references.

**Section 1 — Matching Tolerance** (`B5:B7`)
| Cell | Setting | Ships as |
|---|---|---|
| B5 | Price Tolerance (%) | 0% |
| B6 | Quantity Tolerance (%) | 0% |
| B7 | Home Currency | GBP |

**Section 2 — Approval Tiers** (`A10:E13`, header row 10)
| Tier | Min Value (£) | Max Value (£) | Reviewers Required | Business Owner Sign-off |
|---|---|---|---|---|
| 1 | 0 | 999.99 | 1 | No |
| 2 | 1,000 | 9,999.99 | 2 | No |
| 3 | 10,000 | 999,999,999 | 2 | Yes |

This is a **routing** matrix, not an approval matrix — it says how many people must look at an invoice, never that the workbook may itself approve it.

**Section 3 — Department → Business Owner Mapping** (`A17:C23`, header row 17)
6 departments (Operations, Marketing, IT, Facilities, Finance, Sales), each mapped to one named Business Owner/Buyer + email.

**Section 4 — Payment Terms Reference** (`A26:D30`, header row 26)
| Term | Net Days | Early Discount % | Discount Days |
|---|---|---|---|
| Net 30 | 30 | 0% | 0 |
| Net 45 | 45 | 0% | 0 |
| Net 60 | 60 | 0% | 0 |
| 2/10 Net 30 | 30 | 2% | 10 |

**Section 5 — Currency dropdown list** (`A34:A36`): GBP, USD, EUR.

**No formulas on this sheet** — it is pure configuration, consumed everywhere else via `INDEX`/`MATCH`.

---

### 3.3 Triage Output — the core exception engine

Every row is derived from the *same* row in Invoice Input (row 2 ↔ row 2, etc.) — a 1:1 positional mirror, not a lookup-based join.

**Columns and their exact formulas** (row `r`, mirroring Invoice Input row `ii_r`):

| Col | Field | Formula (as built) | What it does |
|---|---|---|---|
| A–H | Invoice No., Supplier, Invoice Date, Due Date, Invoice Amount, Currency, PO Number, Department | `='Invoice Input'!A{r}` etc. | Straight pull-through |
| I | Price Match | `=IF(PO="","N/A",IF(ABS(InvAmt-POAmt)<=(POAmt*Rules!$B$5),"MATCH","MISMATCH"))` | Tolerance-based price check |
| J | Qty Match | `=IF(PO="","N/A",IF(ABS(QtyOrd-QtyRecv)<=(QtyOrd*Rules!$B$6),"MATCH","MISMATCH"))` | Tolerance-based quantity check |
| K | Duplicate Check | `=IF(OR(COUNTIF(all InvoiceNo,this)>1, COUNTIFS(Supplier,Amount,Date all match)>1),"DUPLICATE","OK")` | Two independent duplicate signatures |
| L | Missing PO | `=IF(PO="","MISSING","OK")` | |
| M | Missing Receipt | `=IF(AND(PO<>"",QtyRecv=0,QtyOrd>0),"MISSING RECEIPT","OK")` | Goods never receipted against a valid PO |
| N | Currency Check | `=IF(Currency=Rules!$B$7,"MATCH","MISMATCH")` | vs Home Currency |
| O | Days to Due Date | `=DueDate-TODAY()` | Negative = overdue |
| P | Overdue Flag | `=IF(O<0,"OVERDUE","OK")` | |
| Q | Reviewers Required | `=INDEX(Rules!$D$11:$D$13,MATCH(InvAmt,Rules!$B$11:$B$13,1))` | Approximate-match tier lookup |
| R | Decision Status | `=IFERROR(INDEX('Decision Log'!$C:$C,MATCH(InvoiceNo,'Decision Log'!$A:$A,0)),"Pending")` | Pulls latest decision, defaults to Pending |
| S | **Status** | Nested `IFS`, priority order below | The single field a human actually works from |

**Status priority (nested IFS, first match wins):**
1. Duplicate Check = DUPLICATE → **"Hold — Duplicate Suspected"**
2. Missing PO = MISSING → **"Escalate — No PO"**
3. Currency Check = MISMATCH → **"Escalate — Currency Mismatch"**
4. Price Match = MISMATCH → **"Query — Price Mismatch"**
5. Qty Match = MISMATCH → **"Query — Qty Mismatch"**
6. else → **"Ready for Review"**

This priority order *is* a business rule in itself: duplicates and missing documentation outrank value disputes, which outrank routine review. It should be preserved exactly, not re-derived, when ported to code.

**Conditional formatting** (all formula-driven, no manual colouring):
- I, J (Price/Qty Match): MISMATCH → red fill; MATCH → green fill
- K (Duplicate): DUPLICATE → red fill
- L (Missing PO): MISSING → orange fill
- M (Missing Receipt): MISSING RECEIPT → orange fill
- N (Currency): MISMATCH → red fill
- P (Overdue): OVERDUE → orange fill
- S (Status): contains "Escalate" → red; "Hold" → orange; "Query" → yellow; "Ready" → green (via `SEARCH`-based `FormulaRule`s)

---

### 3.4 Decision Log

**Columns:** Invoice No. | Reviewed By | Decision | Date | Comments | *(helper)* Invoice Date (ref) | *(helper)* Days to Decision

**Validation:** Decision — list-type, values `Approved`, `Rejected`, `Sent Back for Query` (hardcoded list, not sourced from Rules).

**Formulas (helper columns only):**
- Invoice Date (ref): `=IFERROR(INDEX('Invoice Input'!$C:$C,MATCH(InvoiceNo,'Invoice Input'!$A:$A,0)),"")`
- Days to Decision: `=Date - InvoiceDateRef`

**Business rule:** one decision row is assumed per invoice number. Where an invoice number is *genuinely* duplicated (the duplicate-detection test cases), both Triage Output rows resolve to the *same, first-matching* decision — a known and documented limitation of keying purely on invoice number.

**Feeds:** Triage Output column R (Decision Status), Approval Routing column H, Dashboard's average-turnaround KPI.

---

### 3.5 Supplier Query Log

**Two independent structures on one sheet:**

**A. Instant lookup box** (`B4` = input; `B5:B11` = results)
Type an Invoice No. into B4; seven `INDEX`/`MATCH` formulas pull Supplier, Status, Price Match, Qty Match, Duplicate Check, Currency Check, and Decision Status live from Triage Output. This is a single-record "detail view" pattern.

**B. Query Log table** (columns A–J, header row 16)
Query ID | Invoice No. | Supplier | Query Type | Date Raised | Raised By | Resolution | Date Resolved | Status | Days Open

Days Open formula: `=IF(Status="Open", TODAY()-DateRaised, DateResolved-DateRaised)`

**Conditional formatting:** any row where Status="Open" AND Days Open > 5 → red fill (a manual SLA breach flag).

**Business rule:** a query is a *separate workflow object* from the triage exception that spawned it — an invoice can be "Query — Price Mismatch" in Triage Output while its actual query sits open for 12 days in this log. The two are linked only by Invoice No., not by a formal foreign key/ID relationship.

---

### 3.6 Approval Routing

One row per invoice (mirrors Triage Output, same positional convention as 3.3).

**Columns:** Invoice No. | Supplier | Invoice Amount | Status | Reviewers Required | Business Owner/Buyer | Business Owner Email | Decision Status | Days Pending | Stale (>5 days)

**Key formulas:**
- Business Owner/Email: `=INDEX(Rules!B18:B23 or C18:C23, MATCH('Triage Output'!Department, Rules!A18:A23,0))`
- Days Pending: `=IF(DecisionStatus="Pending", TODAY()-InvoiceDate, "—")`
- Stale flag: `=IF(AND(DecisionStatus="Pending", DaysPending>5),"STALE","")`

**Business rule:** "stale" is defined workbook-wide as **pending for more than 5 calendar days** — the same threshold used independently in the Supplier Query Log. This is a repeated business constant that exists in two formulas rather than one Rules cell — worth centralising in the web app.

---

### 3.7 Payment Run Builder — the most structurally complex sheet

**Input:** `B2` = cutoff window in days (default 7) — "pay invoices due within N days."

**Table 1 — Supplier Summary** (SUMIFS/COUNTIFS grouped by the 12 known suppliers)
Supplier | Invoices Ready to Pay | Total Amount Due (£), each row:
```
COUNTIFS('Triage Output'!Supplier=X, DecisionStatus="Approved", DueDate<=TODAY()+cutoff)
SUMIFS(...same criteria..., sum range = Invoice Amount)
```
Plus a grand-total row.

**Table 2 — Payment Run Detail (Ready for Payment)**
Because native Excel `FILTER`/dynamic arrays were deliberately avoided (compatibility), this table is built with a **rank-and-INDEX/MATCH pattern**:
- A hidden helper block (`N2:Q51`, row-aligned with Triage Output) computes, per invoice: `QualifyPay` (1/0 flag for Approved + within cutoff), `RankPay` (a running `SUM` of the flag column up to that row — i.e. a manual cumulative rank), and the mirror pair `QualifyPending`/`RankPending` for everything *not* approved.
- The visible detail table then does `=IFERROR(INDEX('Triage Output'!col, MATCH(rank_target, HelperRankColumn, 0)),"")` for each field, where `rank_target` is simply the table row's position (1, 2, 3…).
- A running subtotal column: `=SUM($first_row:$this_row)`.

**Table 3 — Pending Decision (Not Yet Payable)**
Same rank-and-INDEX/MATCH technique against `RankPending`, showing Invoice No., Supplier, Amount, Reason (Triage Status), Decision Status for everything not yet payable.

**Business rule:** "payable" = Decision Status is exactly `"Approved"` **and** Due Date falls inside the cutoff window. Nothing else — not currency, not value tier — gates the payment run. This is a deliberate simplification worth flagging for the app (real payment runs usually also gate on currency/bank file grouping).

---

### 3.8 Creditor Reconciliation

**Paste-in area (columns A–D):** Supplier | Statement Invoice No. | Statement Date | Statement Amount

**Computed columns (E–K):**
| Col | Field | Formula logic |
|---|---|---|
| E | Found in Ledger? | `IFERROR(MATCH(StmtInvNo, InvoiceInput!InvoiceNo,0)>0, "Yes","No")` else "No" |
| F | Ledger Invoice Date | INDEX/MATCH into Invoice Input |
| G | Ledger Amount | INDEX/MATCH into Invoice Input |
| H | Ledger Currency | INDEX/MATCH into Invoice Input |
| I | Timing Difference | `IF(NotFound,"N/A",IF(StmtDate<>LedgerDate,"Y","N"))` |
| J | Balance Mismatch | `IF(NotFound,"N/A",IF(ABS(StmtAmt-LedgerAmt)>0.01,"Y","N"))` |
| K | Difference (Stmt − Ledger) | `IF(NotFound,"",StmtAmt-LedgerAmt)` |

**Totals block:** Statement Total (`SUM`), Ledger Total matched only (`SUMIF(Found="Yes")`), Variance (difference of the two).

**Business rule:** reconciliation is keyed purely on invoice number matching Invoice Input — there is no logic here for the supplier statement citing an invoice under a different number/reference (a real-world reconciliation edge case, noted as a gap).

---

### 3.9 Dashboard — reporting layer

No row-level data of its own; everything is aggregated live from other sheets.

**KPI tiles (6):**
| Tile | Formula pattern |
|---|---|
| Total Invoices | `COUNTA('Triage Output'!InvoiceNo range)` |
| Exception Rate | `SUMPRODUCT` across 5 flag columns (Price/Qty/Duplicate/MissingPO/Currency) — counts a row once if *any* flag fires, divided by total |
| Overdue Count | `COUNTIF(OverdueFlag,"OVERDUE")` |
| Total £ Overdue | `SUMIF(OverdueFlag,"OVERDUE", Amount)` |
| Avg Days: Invoice to Decision | `ROUND(AVERAGE('Decision Log'!DaysToDecision helper column),1)` |
| Invoices Pending Decision | `COUNTIF(DecisionStatus,"Pending")` |

**Exception Breakdown table** (6 rows, one COUNTIF each): Price Mismatch, Qty Mismatch, Duplicate, Missing PO, Missing Receipt, Currency Mismatch.

**Pending by Business Owner table** (6 rows): `COUNTIFS('Approval Routing'!Owner=X, DecisionStatus="Pending")` for each of the 6 owners.

**Charts (2, native Excel `BarChart`, no PivotTables/PivotCharts used anywhere in the workbook):**
1. "Exceptions by Type" — vertical bar, sourced from the Exception Breakdown table
2. "Pending Decisions by Business Owner" — horizontal bar, sourced from the Pending-by-Owner table
Both have direct value data labels, a value-axis title, and no category-axis title (removed deliberately — tick labels are self-explanatory).

**No true PivotTable exists anywhere in the workbook** — all "reporting" is SUMIFS/COUNTIFS/SUMPRODUCT against live ranges, which is functionally a pivot but authored as flat formulas.

---

## 4. Cross-Sheet Relationships

| From | To | Mechanism | Nature |
|---|---|---|---|
| Invoice Input | Triage Output | Positional row mirror (`row r ↔ row r`) | 1:1, *not* a keyed join |
| Triage Output | Decision Log | `INDEX/MATCH` on Invoice No. | Many Triage rows can resolve to one Decision row if invoice numbers collide (duplicate test case) |
| Triage Output | Approval Routing | Positional row mirror + `INDEX/MATCH` on Department into Rules | 1:1 |
| Triage Output | Payment Run Builder | Row-aligned helper columns (rank technique) | 1:1, filtered |
| Triage Output | Dashboard | Aggregate formulas over the whole range | Many:1 (aggregation) |
| Decision Log | Dashboard | Aggregate (`AVERAGE` of helper column) | Many:1 |
| Approval Routing | Dashboard | `COUNTIFS` by owner | Many:1 |
| Rules | *every other sheet* | `INDEX/MATCH` / direct cell reference | 1:many (configuration fan-out) |
| Invoice Input | Creditor Reconciliation | `INDEX/MATCH` on Invoice No. | Independent lookup, not row-aligned |
| Supplier Query Log | Triage Output | Manual, by Invoice No. only (no formula link) | Loosest relationship in the workbook — human-maintained |

**Implicit primary key:** Invoice No. is the de facto key used everywhere, but it is **not enforced unique** at entry — uniqueness violations are a *feature* (duplicate detection), not a data integrity bug. Any relational schema must model this deliberately (e.g., a surrogate invoice ID, with invoice number as a separate, non-unique business field).

---

## 5. Business Rules Implemented Through Formulas (consolidated)

1. Price/Qty match tolerance is 0% by default, globally configurable (Rules).
2. An invoice is a duplicate if *either* its invoice number repeats, *or* the (supplier, amount, date) triple repeats — two independent signatures, both must be checked.
3. A missing PO always escalates, regardless of any other flag.
4. A currency mismatch always escalates.
5. Exception priority order: Duplicate > Missing PO > Currency > Price > Quantity > none (Ready for Review).
6. Reviewer count scales with invoice value via 3 fixed tiers; the ≥£10,000 tier additionally requires Business Owner sign-off.
7. "Stale" = pending decision for more than 5 days (used identically in Approval Routing and Supplier Query Log).
8. A "payable" invoice = Decision Status is exactly Approved AND Due Date ≤ today + configurable cutoff.
9. Early payment discount terms (2/10 Net 30) are captured in Rules but **not currently used in any calculation** — reference data only, not yet operationalised. (Flag for the app: an obvious v2 feature — a discount-capture opportunity metric.)
10. Overdue is purely a date comparison (`Due Date < today`), independent of decision status — an invoice can be simultaneously Approved and Overdue.

## 6. Validation Rules (consolidated)

| Sheet | Field | Rule |
|---|---|---|
| Invoice Input | Currency | Must be one of GBP/USD/EUR (list) |
| Invoice Input | Department | Must be one of the 6 Rules departments (list) |
| Invoice Input | Payment Terms | Must be one of the 4 Rules terms (list) |
| Decision Log | Decision | Must be Approved/Rejected/Sent Back for Query (list) |

No numeric range validation exists anywhere (e.g. nothing stops a negative Invoice Amount or a Due Date before the Invoice Date) — a gap worth closing in the app layer.

## 7. Assumptions Made in the Workbook (as documented in its own README)

1. "PO's expected currency" is read as the organisation's single Home Currency (Rules!B7), not a per-PO field — there is no per-PO currency in Invoice Input.
2. One decision row per invoice in Decision Log; a genuinely duplicated invoice number resolves to the first matching decision for *both* physical rows.
3. The Supplier Query Log's lookup box searches by Invoice No. only; supplier-level review means filtering the table manually.
4. Sample data (50 invoices) is synthetic, deliberately seeded to exercise every exception type — not real supplier data.
5. PO Amount and Qty Ordered are transcribed onto the invoice row at entry, implying no live integration with a separate PO/purchasing system.
6. Approval tiers are for **routing** only; the workbook makes no assumption about who is authorised to make the final call — that's left to the organisation's own delegation of authority.

## 8. Accounting Logic

- **Three-way-match-lite**: price and quantity matching against a PO line, without a formal three-way match against a separate goods-receipt document (receipt is inferred from Qty Received captured on the same invoice row, not a separate GRN).
- **Payment terms and early-discount reference data** exists (Net 30/45/60, 2/10 Net 30) but the discount is not yet calculated into any "amount to pay" figure — the workbook stops at *terms lookup*, not *discount capture*.
- **Multi-currency handling** is flag-only: the workbook detects a currency mismatch but performs no FX conversion or dual-currency reporting.
- **Segregation of duties** is encoded as a reviewer *count* requirement by value tier, not as an enforced identity check (nothing stops the same person entering, matching, and "reviewing" — that's a process control outside the spreadsheet's reach, same as it would be outside a first-cut web app's reach without an auth/roles layer).
- **Duplicate payment prevention** is the one control implemented with real rigour (two independent detection signatures, hard-blocks to "Hold" status).

## 9. AP Workflow Represented

Invoice received → entered → matched against PO → exceptions triaged and routed by value/type → human review and decision logged → open queries chased to resolution → approved-and-due invoices grouped into a payment run by supplier → supplier statements periodically reconciled against the ledger → performance monitored via KPI dashboard.

This is a **triage-and-audit-trail workflow**, not a payment-execution workflow — the workbook stops at "here is what's ready to pay, grouped by supplier," and does not touch bank files, remittance advice, or GL posting. That boundary should probably hold for the web app's v1 scope too.
