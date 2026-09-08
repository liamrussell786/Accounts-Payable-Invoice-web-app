# AP Invoice Triage

A full-stack web application that automates the first, highest-volume step of Accounts Payable: taking every incoming invoice, matching it against its purchase order, and routing it to the right human with the right context — without ever approving anything itself.

It exists to show three things together: real Accounts Payable domain knowledge, disciplined software engineering, and effective use of AI tooling to build both quickly and correctly.

## The AP control logic this implements

Every rule below reflects a real, deliberate AP control decision — not a generic CRUD app with an invoices table.

- **Zero-tolerance 3-way matching.** Invoice amount and quantity are checked against the PO on file; both price and quantity tolerance default to **0%**, configurable centrally rather than per-invoice. A missing PO number is its own distinct exception (`Escalate — No PO`), never silently treated as a match.
- **No auto-approval, structurally, not just by convention.** The system computes exceptions; it never writes "Approved." That word can only appear in the database as a row in the decisions table, entered by a named human — there is no code path that sets it any other way.
- **Duplicate detection uses two independent signatures.** An invoice is flagged as a possible duplicate if its invoice number collides with another *or* if supplier + amount + invoice date collide — either one fires the check. Invoice numbers are deliberately **not** a unique database constraint: a collision is a detection event for a human to investigate (a legitimate resubmission, or a real fraud attempt), not something the system should silently reject.
- **A strict exception-priority order.** When an invoice trips more than one rule at once, only one status is shown — and which one wins is a genuine business judgment call, not an implementation detail: Duplicate Suspected outranks Missing PO, then Incomplete PO Data, then Currency Mismatch, which outranks Price Mismatch, which outranks Quantity Mismatch. Documentation risk is treated as more urgent than a value dispute, which is treated as more urgent than routine review.
- **Value-based approval routing.** Invoices under £1,000 route to a single reviewer; £1,000–£9,999.99 requires two; £10,000 and above requires two reviewers *and* sign-off from the department's designated Business Owner. Approvals count distinct reviewer IDs; required owner sign-off is additional to those reviewers. Partial approvals remain Pending and cannot enter a payment run. A rejection or query resets all approvals, so the next review round needs fresh sign-offs. Reviewer identity is still selected locally, not authenticated; this enforces workflow counts, not verified human identity.
- **Query and pending-decision SLAs share one threshold.** An invoice awaiting approvals (including partial approvals), or a supplier query with no resolution yet, is flagged stale after 5 days — the same configured value drives both, so the policy can't drift out of sync between the two workflows the way hardcoded duplicates tend to.
- **Creditor reconciliation** matches supplier statement lines against the ledger by invoice number and independently flags two different problems: a timing difference (found, but dated differently) versus a genuine balance mismatch (found, but off by more than a penny) — because an AP team needs to know which one it's looking at before it can act.
- **Payment run eligibility** is intentionally narrow: an invoice is only payable once its required reviewer approvals and any additional department-owner sign-off are complete, its current decision is Approved, and its due date is on or before the cutoff. Payment-run totals and supplier summaries are separated by currency; no currency conversion is performed. Discount capture remains outside v1.

### Decision ordering and incomplete PO data

Decision history uses business date, then the server creation timestamp, then row ID. This makes same-day approvals and reversals deterministic without changing the schema. New decisions require an existing reviewer and cannot be future-dated.

A PO number without its amount, quantity ordered, or quantity received is **Escalate — Incomplete PO Data**, not Ready for Review. Entered zero values remain valid data and are evaluated by the normal matching rules. A blank or whitespace-only PO number is **Escalate — No PO**.

The payment API now returns `ready_totals: [{ currency_code, total_amount }]` instead of the ambiguous `ready_total`. Each supplier summary also includes `currency_code`. Update any external consumers alongside the frontend.

## Engineering

- **Backend:** Python, FastAPI, SQLAlchemy 2.0, Alembic migrations, PostgreSQL. Every business rule above lives as a small, pure, independently-tested Python function in `app/logic/` — no database or web-framework imports allowed in that layer. `app/services/` wires those functions to live data; `app/api/` stays thin. Exception status is **never stored** — it's recomputed from live data on every read (`compute_triage()`), the same way the underlying control logic has to hold true at any moment in a real AP system, not just at the moment it was last saved.
- **Automated unit, service and HTTP regression tests**, including integration tests that run against a real Postgres database inside a transaction that's rolled back after every test — so the suite leaves zero residue and can run repeatedly against the same database without ever needing a reset.
- **Frontend:** React + TypeScript (Vite), with an invoice queue, full exception breakdown per invoice, an approval-routing worklist, a supplier query log, a payment-run builder, creditor reconciliation, and a KPI dashboard with hand-rolled SVG/CSS charts — no charting library dependency for something this small.
- **Docker Compose one-command setup**, verified by actually cloning the public repo fresh into an isolated directory and running `docker compose up` from a cold, unmodified state — not just written and assumed to work.
- **Authentication:** deliberately not present yet. A full JWT-based login system was built and verified working, then removed again on purpose rather than shipped half-secured — every action in the system is still individually attributed to a named reviewer, it's just selected rather than logged into. Real auth is scoped for later, once it can be paired with a proper security review rather than bolted on as a checkbox.
- **No auth means no network exposure, on purpose.** All three Docker Compose ports are bound to `127.0.0.1` explicitly, and Postgres isn't published to the host at all — the app is reachable only from the exact machine running it, never from anything else on the same network, which is the right tradeoff for something with no login system.

## Built with AI-assisted engineering

This project was built in close collaboration with an AI coding agent — used deliberately, not just for autocomplete. The workflow that produced it: audit the business domain and write down every rule *before* writing implementation code, classify what does and doesn't belong in a rewrite, get explicit sign-off on the plan, then implement it in reviewed, tested phases. The auth build-then-remove decision above is a direct product of that loop — the agent could build a working feature quickly, but the call to *not ship it yet* was a deliberate engineering judgment, not something automated away. The result is a codebase where AI accelerated the mechanical work — schema design, boilerplate, test scaffolding, migrations — while the business logic, architectural boundaries, and risk decisions stayed under direct human control throughout.

## Quick Start (Docker)

Clone the repo and run one command — no local Python/Node/Postgres install needed:

```
git clone https://github.com/liamrussell786/Accounts-Payable-Invoice-web-app.git
cd Accounts-Payable-Invoice-web-app
docker compose up
```

That starts Postgres, runs migrations, seeds config-only reference data (currencies, departments, payment terms, approval tiers, tolerances), and starts the API — the frontend container is configured to wait until the API is actually healthy before it starts, so there's no window where the page loads but the data doesn't. Once it settles, open **http://localhost:5173** — the app starts genuinely empty (no invoices), ready to use.

Requires [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running (on Windows this means WSL2 enabled — Docker Desktop prompts you to set this up on first run if it isn't already). First run builds the images and takes a few minutes — keep the terminal open and watch it; it's done once you see a line like `Local: http://localhost:5173/`. If you open the page and it shows a "failed to load" error, the frontend's own dev server (Node/Vite) is very likely still finishing its own few-second startup — just refresh once. After the first run, `docker compose up` starts in seconds. `docker compose down` stops everything; add `-v` to also wipe the database volume for a fully fresh start. Both the backend and frontend run in dev mode with live-reload — editing code on your host machine (`backend/` or `frontend/`) is reflected in the running containers immediately.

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

## Running regression tests

Against a dedicated, migrated and seeded PostgreSQL database:

```sh
cd backend
# Set DATABASE_URL to your test database first.
python -m alembic upgrade head
python -m app.seed
python -m pytest -q
```

The HTTP tests use the same rollback-isolated database fixture as the service tests. They cover approval tiers, repeated reviewers, separate owner sign-off, same-day reversals, fresh approvals after rejection/query, mixed-currency payment totals and incomplete PO data.

```sh
cd frontend
npm ci
npm run build
npm run lint
```

## What's built vs. what's next

**Built and verified:** invoice triage queue, full exception breakdown, decision recording, approval routing worklist, supplier query log, payment run builder, creditor reconciliation, KPI dashboard, Docker one-command setup.

**On the roadmap, not yet built:** fuzzy/near-duplicate detection for statement reconciliation (algorithmic, no external AI service required), CSV/XLSX export, natural-language queue search, and a properly-scoped authentication system.
