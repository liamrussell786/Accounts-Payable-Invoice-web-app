"""HTTP regressions for approval, payment totals, decision order and PO gaps."""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def invoice(client, **overrides):
    payload = dict(
        invoice_no="INV-CONTROLS", supplier_name="Controls Supplier",
        invoice_date=str(date.today() - timedelta(days=10)),
        due_date=str(date.today()), amount="15000.00", currency_code="GBP",
        po_number="PO-CONTROLS", po_amount="15000.00", qty_ordered=10, qty_received=10,
        department_id=client.get("/departments").json()[0]["id"],
        payment_terms_id=client.get("/payment-terms").json()[0]["id"],
    )
    payload.update(overrides)
    response = client.post("/invoices", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def reviewer(client, name, **overrides):
    response = client.post("/reviewers", json={
        "name": name, "email": f"{name}@example.com", **overrides,
    })
    assert response.status_code == 201, response.text
    return response.json()["id"]


def decide(client, inv, who, decision="Approved", **overrides):
    response = client.post(f"/invoices/{inv['id']}/decisions", json={
        "reviewer_id": who, "decision": decision, **overrides,
    })
    assert response.status_code == 201, response.text
    return client.get(f"/invoices/{inv['id']}").json()


def test_high_value_needs_two_distinct_reviewers_and_separate_department_owner(client):
    inv = invoice(client)
    first, second = reviewer(client, "first"), reviewer(client, "second")
    owner = reviewer(client, "owner", department_id=inv["department_id"], is_business_owner=True)
    departments = client.get("/departments").json()
    other_department = next(d["id"] for d in departments if d["id"] != inv["department_id"])
    wrong_owner = reviewer(client, "wrongowner", department_id=other_department, is_business_owner=True)

    decide(client, inv, first)
    partial = decide(client, inv, first)
    assert partial["triage"]["reviewers_approved"] == 1
    assert partial["triage"]["current_decision_status"] == "Pending"
    assert partial["triage"]["is_stale"] is True
    assert client.get("/dashboard").json()["invoices_pending_decision"] == 1
    assert client.get("/payment-run").json()["ready"] == []

    partial = decide(client, inv, owner)
    assert partial["triage"]["owner_approved"] is True
    assert partial["triage"]["reviewers_approved"] == 1
    assert partial["triage"]["approval_complete"] is False
    assert client.get("/payment-run").json()["ready"] == []

    complete = decide(client, inv, second)
    assert complete["triage"]["approval_complete"] is True
    assert complete["triage"]["current_decision_status"] == "Approved"
    assert [line["id"] for line in client.get("/payment-run").json()["ready"]] == [inv["id"]]

    # Starting again must not retain any old approvals or owner sign-off.
    decide(client, inv, first, "Rejected")
    decide(client, inv, first)
    decide(client, inv, second)
    partial = decide(client, inv, wrong_owner)
    assert partial["triage"]["owner_approved"] is False
    assert partial["triage"]["approval_complete"] is False
    assert client.get("/payment-run").json()["ready"] == []


@pytest.mark.parametrize("amount,required", [("999.99", 1), ("1000.00", 2), ("9999.99", 2)])
def test_approval_tier_boundaries(client, amount, required):
    inv = invoice(client, amount=amount, po_amount=amount)
    first = reviewer(client, "first")
    result = decide(client, inv, first)
    assert result["triage"]["approval_complete"] is (required == 1)
    if required == 2:
        result = decide(client, inv, reviewer(client, "second"))
    assert result["triage"]["approval_complete"] is True
    assert len(client.get("/payment-run").json()["ready"]) == 1


def test_unassigned_owner_blocks_at_10000(client):
    inv = invoice(client, amount="10000.00", po_amount="10000.00")
    decide(client, inv, reviewer(client, "first"))
    result = decide(client, inv, reviewer(client, "second"))
    assert result["triage"]["owner_signoff_required"] is True
    assert result["triage"]["approval_complete"] is False
    assert client.get("/payment-run").json()["ready"] == []


@pytest.mark.parametrize("blocking_decision", ["Rejected", "Sent Back for Query"])
def test_same_day_reversal_blocks_payment_and_requires_fresh_approvals(client, blocking_decision):
    inv = invoice(client, amount="1000.00", po_amount="1000.00")
    first, second = reviewer(client, "first"), reviewer(client, "second")
    decide(client, inv, first)
    decide(client, inv, second)
    result = decide(client, inv, second, blocking_decision)
    assert result["triage"]["current_decision_status"] == blocking_decision
    assert result["decisions"][0]["decision"] == blocking_decision
    assert client.get("/payment-run").json()["ready"] == []
    result = decide(client, inv, first)
    assert result["triage"]["current_decision_status"] == "Pending"
    assert result["triage"]["reviewers_approved"] == 1
    result = decide(client, inv, second)
    assert result["triage"]["approval_complete"] is True


def test_payment_totals_are_per_currency_even_for_same_supplier(client):
    who = reviewer(client, "first")
    for index, (currency, amount) in enumerate([("GBP", "100.10"), ("USD", "200.20"), ("GBP", "50.05")]):
        inv = invoice(client, invoice_no=f"INV-{index}", currency_code=currency, amount=amount, po_amount=amount)
        decide(client, inv, who)
    run = client.get("/payment-run").json()
    assert "ready_total" not in run
    assert run["ready_totals"] == [
        {"currency_code": "GBP", "total_amount": "150.15"},
        {"currency_code": "USD", "total_amount": "200.20"},
    ]
    assert [(s["currency_code"], s["invoice_count"], s["total_amount"]) for s in run["summary"]] == [
        ("GBP", 2, "150.15"), ("USD", 1, "200.20"),
    ]


def test_empty_payment_run_has_no_currency_totals(client):
    result = client.get("/payment-run").json()
    assert result["ready_totals"] == []
    assert result["summary"] == []


def test_payment_totals_exclude_partial_approvals_and_outside_cutoff(client):
    who = reviewer(client, "first")
    inv = invoice(client, amount="1000.00", po_amount="1000.00")
    decide(client, inv, who)
    inv = invoice(client, invoice_no="FUTURE", amount="100.00", po_amount="100.00",
                  due_date=str(date.today() + timedelta(days=8)))
    decide(client, inv, who)
    run = client.get("/payment-run", params={"cutoff_days": 7}).json()
    assert run["ready_totals"] == []
    assert run["summary"] == []
    assert len(run["pending"]) == 2


def test_all_po_details_missing_is_incomplete_but_duplicate_has_priority(client):
    inv = invoice(client, po_amount=None, qty_ordered=None, qty_received=None)
    assert inv["triage"]["status"] == "Escalate — Incomplete PO Data"
    duplicate = invoice(client, amount="100", po_amount=None, qty_ordered=None, qty_received=None)
    assert duplicate["triage"]["is_incomplete_po"] is True
    assert duplicate["triage"]["status"] == "Hold — Duplicate Suspected"


@pytest.mark.parametrize("missing", ["po_amount", "qty_ordered", "qty_received"])
def test_incomplete_po_is_an_exception_in_detail_queue_and_dashboard(client, missing):
    inv = invoice(client, **{missing: None})
    assert inv["triage"]["status"] == "Escalate — Incomplete PO Data"
    assert inv["triage"]["is_incomplete_po"] is True
    result = client.get("/invoices", params={"status": "Escalate — Incomplete PO Data"}).json()
    assert [row["id"] for row in result] == [inv["id"]]
    dashboard = client.get("/dashboard").json()
    assert dashboard["exception_rate"] == 1
    assert dashboard["exception_breakdown"]["incomplete_po"] == 1


def test_zero_values_are_complete_data_and_blank_po_is_missing(client):
    inv = invoice(client, po_amount="0", qty_ordered=0, qty_received=0)
    assert inv["triage"]["is_incomplete_po"] is False
    assert inv["triage"]["status"] == "Query — Price Mismatch"
    inv = invoice(client, invoice_no="BLANK", amount="10", po_number="  ", po_amount=None)
    assert inv["triage"]["status"] == "Escalate — No PO"


def test_invalid_reviewer_and_future_date_are_rejected(client):
    inv = invoice(client)
    response = client.post(f"/invoices/{inv['id']}/decisions", json={
        "reviewer_id": -1, "decision": "Approved",
    })
    assert response.status_code == 422
    response = client.post(f"/invoices/{inv['id']}/decisions", json={
        "reviewer_id": reviewer(client, "first"), "decision": "Approved",
        "decided_at": str(date.today() + timedelta(days=1)),
    })
    assert response.status_code == 422
