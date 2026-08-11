# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A web application for AP invoice triage, decisioning, and payment-run workflow — the successor to an Excel workbook (`AP_Invoice_Triage_Toolkit.xlsx`) that lives in a **sibling directory outside this repo** and must remain untouched; it's the specification of record, not a build artifact. `docs/01-spreadsheet-documentation.md`, `docs/02-classification-matrix.md`, and `docs/03-migration-plan.md` are the audit of that workbook and the phased plan this codebase follows — read them before assuming a business rule's origin or intent. `README.md`'s "Status" section is a running log of what's been built, verified, and (in one case) deliberately reverted; check it before assuming a feature exists.

There is currently **no authentication**. It was built once (JWT + password hashing), then deliberately and fully removed at the user's request pending a proper security design — decisions and queries take a client-supplied `reviewer_id` (picked from a dropdown, or created inline via `POST /reviewers`), the same trust model the original spreadsheet had. Don't reintroduce auth without being asked.

## Commands

### Backend (`backend/`) — Python 3.14, FastAPI, SQLAlchemy, PostgreSQL

```
python -m venv .venv
./.venv/Scripts/pip install -r requirements.txt
# copy .env.example to .env; DATABASE_URL must point at a real Postgres instance
./.venv/Scripts/python -m alembic upgrade head
./.venv/Scripts/python -m app.seed          # config-only seed (tolerances, tiers, departments, etc.) — no invoices
./.venv/Scripts/python -m uvicorn app.main:app --reload   # serves on :8000
```

Run tests (from `backend/`, using the venv's pytest — `pytest.ini` sets `pythonpath = .` so `app` imports without extra setup):
```
./.venv/Scripts/python -m pytest                                  # everything
./.venv/Scripts/python -m pytest tests/logic/                     # pure logic only, no DB needed
./.venv/Scripts/python -m pytest tests/logic/test_status.py       # one file
./.venv/Scripts/python -m pytest tests/logic/test_status.py::test_duplicate_outranks_missing_po  # one test
./.venv/Scripts/python -m pytest tests/services/                  # integration tests, need a live DB
```
`tests/conftest.py`'s `db_session` fixture wraps every integration test in a transaction that's rolled back at teardown — the dev database must stay empty of transactional data outside of what a test creates and unwinds itself. Don't add a test that commits data without going through this fixture.

Migrations:
```
./.venv/Scripts/python -m alembic revision --autogenerate -m "description"
./.venv/Scripts/python -m alembic upgrade head
./.venv/Scripts/python -m alembic check      # confirms models match the schema, no drift
```

Database setup: `backend/scripts/setup_db.sql` creates the dedicated `ap_webapp` database/role (run with `psql -U postgres -f setup_db.sql`, needs the Postgres superuser password). `backend/scripts/reset_postgres_password.ps1` is a one-time recovery script if that password is lost (temporarily flips `pg_hba.conf` to trust auth, resets, flips it back).

No backend linter/formatter is configured — don't invent one.

### Frontend (`frontend/`) — React + TypeScript, Vite

```
npm install
npm run dev       # :5173
npm run build      # tsc -b && vite build — treat a failing build as a real error, not just a lint nit
npm run lint       # oxlint
```

The API client (`src/api/client.ts`) defaults to `http://localhost:8000`; override with `VITE_API_BASE_URL`. The backend's CORS config in `app/main.py` only allows `localhost:5173`/`127.0.0.1:5173` — update both sides if the frontend port ever changes.

### Windows/environment specifics worth knowing before debugging something that looks broken

- The backend uses **`pg8000`**, not `psycopg2-binary`, and password hashing (when it existed) used stdlib `hashlib.pbkdf2_hmac`, not `bcrypt` — deliberate, because the system Python here is newer than the prebuilt wheels for those compiled packages. Don't "fix" this by swapping back without checking wheel availability first.
- `node`/`npm`/`psql` may not be on `PATH` in a fresh shell even though they're installed — refresh from the registry first: `$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")` (PowerShell).
- Dev servers started via the Bash tool's `cwd` reset between calls — always `cd` explicitly rather than relying on a previous command's directory.

## Architecture

**Layering (backend), strictly in this direction — don't let a router import another router, or logic import a service:**

```
app/models/    SQLAlchemy ORM — the persisted schema only
app/logic/     pure functions, no DB/ORM/FastAPI imports at all — the actual business rules
app/services/  wires logic + DB together (e.g. compute_triage() in services/triage.py)
app/api/       FastAPI routers — thin, call services, shape responses via schemas.py
app/schemas.py Pydantic request/response models — deliberately separate from models/,
               allowed to diverge (e.g. InvoiceOut embeds a computed TriageResult with no table)
```

**The central architectural decision**: exception flags and status (duplicate, missing PO, price/qty mismatch, overdue, stale, days-pending, "Ready for Review" vs "Escalate — No PO" etc.) are **never stored** — they're recomputed on every read by `compute_triage()` (`app/services/triage.py`), which composes the pure functions in `app/logic/`. This mirrors the spreadsheet's live-formula behaviour without needing a second materialised copy of every invoice row the way Excel did. If you're tempted to add a `status` column to `Invoice`, don't — recompute it instead.

**Business-rule provenance**: every function in `app/logic/` has a docstring citing the exact spreadsheet formula/column it replaces (see `docs/01-spreadsheet-documentation.md` for the originals). The status-priority order in `app/logic/status.py` (Duplicate > Missing PO > Currency > Price > Qty > Ready) is load-bearing and tested exhaustively in `tests/logic/test_status.py` — treat any change to that ordering as a business decision, not a refactor.

**Config, not constants**: tolerances, the approval-tier table, and the "staleness" threshold (used identically by both decision-pending and query-SLA logic — previously duplicated as two separate hardcoded `5`s in the spreadsheet, now one `Config.staleness_days` row) all live in the `config`/`approval_tiers`/`payment_terms` tables, read via `app/services/config_service.py`. Don't hardcode a threshold that already has a config key.

**Reviewer identity**: `Reviewer.is_business_owner` marks the one reviewer per department who receives value-tier sign-off routing — the spreadsheet had exactly one named Business Owner per department; this app allows several reviewers per department, so the flag (not "any reviewer in that department") is what identifies the accountable one. It's not enforced as at-most-one per department at the DB level.

**Frontend structure**: `src/pages/` (one per screen, matching the workbook's sheets — Invoice Queue, Invoice Detail, Approval Routing, Supplier Query Log, Payment Run Builder, Creditor Reconciliation, Dashboard, New Invoice), `src/api/client.ts` (single typed fetch wrapper, one method per endpoint), `src/components/` (shared: `Layout`, `StatusBadge`/`DecisionBadge`, `BarChart` — the Dashboard charts are hand-rolled SVG/CSS, not a charting library dependency). `src/types.ts` mirrors `app/schemas.py` by hand — there's no codegen, so a backend schema change needs a matching manual edit here.

**Cross-cutting gap, by design**: the Payment Run Builder's "payable" rule (`is_payable()` in `app/logic/payment_run.py`) only checks Approved-and-due-within-cutoff — no currency grouping, no bank-file shape. Creditor Reconciliation matches purely on exact invoice number — no fuzzy/alternate-reference matching yet. Both are documented as intentional v1 gaps in `docs/03-migration-plan.md`, not oversights to silently fix.
