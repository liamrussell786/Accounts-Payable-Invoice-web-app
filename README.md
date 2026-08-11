# AP Invoice Web App

A web application for AP invoice triage, decisioning, and payment-run workflow — the successor to `AI powered AP spreadsheet/AP_Invoice_Triage_Toolkit.xlsx`, which remains untouched as the specification of record. See `docs/` for the full spreadsheet audit, the A–E component classification, and the migration plan this project follows.

## Stack

- **Backend:** Python 3.14, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL (via `pg8000`, a pure-Python driver — the system Python is newer than `psycopg2-binary`'s published wheels, so `pg8000` avoids requiring a C build toolchain)
- **Frontend:** React + TypeScript, scaffolded with Vite, routed with `react-router-dom`

## Status

**Phase 1 complete:** database schema (11 tables) migrated via Alembic; config-only seed data loaded (currencies, departments, payment terms, approval tiers, and the Rules-tab settings — price/qty tolerance, home currency, staleness threshold, default payment-run cutoff). No invoices, decisions, queries, or reviewers are seeded — the app starts genuinely empty of transactional data, by design.

Backend verified end-to-end (`/health` confirms live DB connectivity). Frontend verified to install and build cleanly.

**Phase 2 complete:** every business rule identified in the spreadsheet audit is now a tested Python function in `backend/app/logic/` — price/qty matching, duplicate detection (both signatures), the 6-way exception-priority classifier, approval-tier lookup, decision/staleness derivation, payment-run eligibility, and statement reconciliation. `backend/app/services/triage.py` wires these into `compute_triage()`, the on-demand successor to the Triage Output sheet — nothing is materialised as a second copy of invoice data the way the workbook had to. 84 tests pass (`cd backend && ./.venv/Scripts/python -m pytest`), including integration tests against the real database that leave zero residue (transaction-rollback fixture).

**Phase 3 complete:** the triage queue is a real, working screen. API endpoints for reference data, suppliers, reviewers, invoices, and decisions (`backend/app/api/`); a React frontend with an invoice queue (filterable by exception category, live counts), an invoice detail page (full exception breakdown + decision history), decision recording (mandatory named reviewer — the "no auto-approval" rule enforced structurally, not just by convention), and a new-invoice form. Verified by actually running both dev servers and clicking through the full flow in a browser: created an invoice, watched it resolve to "Ready for Review," added a reviewer, recorded an Approved decision, then created a second invoice sharing the same invoice number and watched **both** invoices flip live to "Hold — Duplicate Suspected" — proving the duplicate-priority-ordering logic (tested in isolation in Phase 2) also holds correctly through the full stack. Zero console/network errors during the session; all test/demo data was deleted afterward so the database is genuinely empty again.

**Phase 4 complete:** the two remaining "workflow" screens from the spreadsheet, both built as views over the existing data rather than new parallel structures — consistent with the classification matrix's finding that Approval Routing was always a *report*, not a table of its own. Added: a `Reviewer.is_business_owner` flag (the workbook had one designated Business Owner per department; the app allows multiple reviewers per department, so this flag identifies the accountable one), a centralised `days_pending` on the triage result, and a full Supplier Query Log data model (`queries` table, already scaffolded in Phase 1, now with working endpoints). The 5-day staleness threshold — hardcoded twice, independently, in the original workbook (Approval Routing and the Query Log) — is one `Config.staleness_days` value here, read by both `is_stale()` and the new `is_sla_breached()`. 90 tests pass.

New screens: **Approval Routing** (a sortable worklist of everything still awaiting a decision — business owner, reviewer count, days pending, stale flag) and **Supplier Query Log** (raise a query from any invoice's detail page, track it centrally, resolve it from either place). Verified in a real browser: assigned a Business Owner, watched it correctly appear on the invoice and in the routing worklist; raised a query from an invoice, saw it in the standalone log, resolved it, watched it move from Open to Closed in place. One thing worth recording: an early attempt to check the "Business Owner" checkbox via the test tool's scripted input silently failed (passed the string `"true"` instead of clicking it) — the UI looked right but the database said `false`. Caught only because I verified against the actual API response rather than trusting the rendered page text. Redone with a real click; confirmed correct.

**Payment Run Builder, Creditor Reconciliation, and Dashboard complete** (Payment Run Builder was actually scoped as the tail end of Phase 4 in the migration plan, not Phase 5 as an earlier version of this note said — corrected here). Payment Run Builder reuses `is_payable()` from Phase 2 directly, with a trivial Python filter/group-by replacing the workbook's rank-and-INDEX/MATCH workaround, as planned. Creditor Reconciliation and the Dashboard are both pure aggregation over live data — no new business rules, just the `reconciliation.py` and dashboard-aggregation logic reading through `compute_triage()`. The two Dashboard charts are hand-rolled SVG/CSS bar charts rather than a charting library dependency, kept in the same design system as the rest of the app.

Verified in a real browser: built a payable invoice and a blocked one, watched the cutoff-day input reactively move an invoice between "ready" and "pending" as the window changed; added a matching statement line (clean reconciliation) and a mismatched one (correctly flagged with the exact £ difference); confirmed every Dashboard KPI and both charts against hand-computed expected values. One test-tooling flake recorded here too: the "Add Line" button failed to register a `computer` click twice in a row (no network request fired) despite correct form values, but fired immediately via a direct DOM `.click()` — treated as a tool quirk, not an app bug, since the same click mechanism had worked reliably dozens of times elsewhere in the same session. All demo data deleted afterward; 90 tests still pass.

**Phase 6, part 1 (auth/identity) complete.** Phase 6 was deliberately left "not yet scoped" in the migration plan — a grab-bag of candidate features, discussed and prioritised rather than assumed. Decision: build the algorithmic features (fuzzy matching, auth, export) now; hold the features that need a live LLM call (natural-language queue search, drafted supplier emails) for later; do auth first, since it's the one gap that actually mattered structurally.

Real authentication now exists: `Reviewer` accounts have a `password_hash` (stdlib `hashlib.pbkdf2_hmac`, 260,000 iterations — bcrypt/argon2 were avoided as another likely victim of the Python-3.14-wheel problem that forced `pg8000` earlier, not a security downgrade), JWT-based sessions (`PyJWT`, pure Python), and `POST /auth/register` / `POST /auth/login` / `GET /auth/me`. This closes the actual gap the migration plan flagged: **decisions and queries are now written under the authenticated caller's identity, not a client-supplied `reviewer_id`** — the old inline "+ Add a new reviewer while recording someone else's decision" flow is gone entirely. `DecisionCreate` and `QueryCreate` no longer even accept a reviewer field; the server derives it from the bearer token. Every protected route redirects to `/login` if you're not signed in. 96 tests pass.

Verified in a real browser: registered a new account (as a designated department Business Owner), got redirected straight into the app, created an invoice, and recorded a decision — the form shows "Recording as {your name}" with no picker at all. Logged out (redirected to `/login`), logged back in, session and data both intact. Two more test-tooling click flakes surfaced and were resolved the same way as before (verify via direct DOM `.click()`/API state, not just the rendered page) — by this point a consistent enough pattern in this test harness that it's worth naming outright: `computer`-tool clicks on checkboxes and submit buttons in this environment are occasionally unreliable, and the fix is always the same, verify against real state, not appearance.

Read-only endpoints (invoice/statement browsing, invoice **creation**) remain unauthenticated by deliberate scope choice — the gap being closed was specifically "who gets to approve/query," not general app access. Worth flagging if you want that tightened further.

**Auth removed again, deliberately, at the user's request.** Having seen it working, the call was: don't carry a login system forward until it can be done with a proper security design behind it, rather than leave a partial one in place. Reverted cleanly rather than just hidden — `app/auth.py`, the `/auth` router, `PyJWT`, the `password_hash` column (dropped via a new migration, not just left dangling), and the frontend's `AuthContext`/`ProtectedRoute`/`Login`/`Register` are all gone. Decisions and queries are back to a client-supplied `reviewer_id` picked from a dropdown (with the same inline "+ Add a new reviewer" quick-create the app had before Phase 6), exactly the pre-auth design — this is a real revert, not auth-with-a-bypass-flag left sitting in the codebase. 90 tests pass, same as before auth was added. All existing demo data (the reviewer accounts, invoices, decisions, queries) survived the migration untouched, since dropping a column doesn't touch rows.

Remaining from Phase 6, unaffected by the above: fuzzy/AI-assisted statement matching, near-duplicate detection, and CSV/XLSX export (all algorithmic, no LLM needed) — not yet built. Natural-language queue search, drafted supplier query emails, and a real auth system are all on hold — the first two pending a decision on live LLM integration, auth pending a proper security design.

## Quick Start (Docker)

The fastest way to run this — clone the repo and run one command, no local Python/Node/Postgres install needed:

```
git clone https://github.com/liamrussell786/Accounts-Payable-Invoice-web-app.git
cd Accounts-Payable-Invoice-web-app
docker compose up
```

That starts Postgres, runs migrations, seeds config-only reference data (currencies, departments, payment terms, approval tiers, tolerances), and starts both the API and the frontend. Once it settles, open **http://localhost:5173** — the app starts genuinely empty (no invoices), ready to use.

Requires [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running (on Windows this means WSL2 enabled — Docker Desktop prompts you to set this up on first run if it isn't already). First run builds the images and takes a few minutes; after that, `docker compose up` starts in seconds. `docker compose down` stops everything; add `-v` to also wipe the database volume for a fully fresh start. Both the backend and frontend run in dev mode with live-reload — editing code on your host machine (`backend/` or `frontend/`) is reflected in the running containers immediately.

Verified end-to-end on Windows: cold build, clean restart from a fully stopped state, and a full create-invoice-through-the-browser flow (submitted, correctly triaged as "Escalate — No PO," then confirmed the database returns to empty on teardown) all confirmed working with zero manual setup beyond installing Docker Desktop.

## Local setup (without Docker)

If you'd rather run the backend and frontend directly on your machine instead of in containers:

**Backend**
```
cd backend
python -m venv .venv
./.venv/Scripts/pip install -r requirements.txt
# copy .env.example to .env and fill in your local DB password
./.venv/Scripts/python -m alembic upgrade head
./.venv/Scripts/python -m app.seed
./.venv/Scripts/python -m uvicorn app.main:app --reload
```

**Frontend**
```
cd frontend
npm install
npm run dev
```

**Database:** see `backend/scripts/setup_db.sql` for creating the dedicated `ap_webapp` database/role. Requires PostgreSQL running locally with a known superuser password (`backend/scripts/reset_postgres_password.ps1` is a one-time recovery script if that password is lost).

**Running the full app locally:** start the backend (`uvicorn app.main:app --reload`, port 8000) and the frontend (`npm run dev`, port 5173) in separate terminals, then open http://localhost:5173. The frontend defaults to calling the API at `http://localhost:8000`; override with a `VITE_API_BASE_URL` env var if needed.
