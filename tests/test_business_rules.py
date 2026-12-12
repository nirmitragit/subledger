"""Tests for the core business rules, exercised through the public HTTP API."""

from decimal import Decimal


def make_customer(client, email="asha@example.com"):
    r = client.post("/customers", json={"email": email, "name": "Asha"})
    assert r.status_code == 201, r.text
    return r.json()


def make_plan(client, price="100.00", code="pro"):
    r = client.post(
        "/plans",
        json={"code": code, "name": "Pro", "price": price, "currency": "USD"},
    )
    assert r.status_code == 201, r.text
    return r.json()


def make_subscription(client, customer_id, plan_id):
    r = client.post("/subscriptions", json={"customer_id": customer_id, "plan_id": plan_id})
    assert r.status_code == 201, r.text
    return r.json()


def make_invoice(client, subscription_id, period_start="2026-01-01"):
    r = client.post(
        f"/subscriptions/{subscription_id}/invoices",
        json={"period_start": period_start},
    )
    assert r.status_code == 201, r.text
    return r.json()


def pay(client, invoice_id, amount, status="succeeded", reference="ref-1"):
    return client.post(
        f"/invoices/{invoice_id}/payments",
        json={
            "amount": str(amount),
            "currency": "USD",
            "status": status,
            "provider_reference": reference,
            "failure_reason": "card_declined" if status == "failed" else None,
        },
    )


def test_plan_price_must_be_greater_than_zero(client):
    r = client.post(
        "/plans",
        json={"code": "free", "name": "Free", "price": "0", "currency": "USD"},
    )
    assert r.status_code == 422


def test_customer_email_must_be_unique(client):
    make_customer(client, "dup@example.com")
    r = client.post("/customers", json={"email": "DUP@example.com", "name": "Other"})
    assert r.status_code == 409


def test_cannot_subscribe_to_inactive_plan(client):
    customer = make_customer(client)
    plan = make_plan(client)
    assert client.patch(f"/plans/{plan['id']}/deactivate").status_code == 200

    r = client.post("/subscriptions", json={"customer_id": customer["id"], "plan_id": plan["id"]})
    assert r.status_code == 422


def test_customer_cannot_have_two_active_subscriptions_to_same_plan(client):
    customer = make_customer(client)
    plan = make_plan(client)
    make_subscription(client, customer["id"], plan["id"])

    r = client.post("/subscriptions", json={"customer_id": customer["id"], "plan_id": plan["id"]})
    assert r.status_code == 409


def test_invoice_amount_due_comes_from_plan_price(client):
    customer = make_customer(client)
    plan = make_plan(client, price="49.50")
    sub = make_subscription(client, customer["id"], plan["id"])

    invoice = make_invoice(client, sub["id"])

    assert Decimal(invoice["amount_due"]) == Decimal("49.50")
    assert Decimal(invoice["amount_paid"]) == Decimal("0")
    assert invoice["status"] == "open"


def test_partial_then_full_payment_moves_invoice_through_statuses(client):
    customer = make_customer(client)
    plan = make_plan(client, price="100.00")
    invoice = make_invoice(client, make_subscription(client, customer["id"], plan["id"])["id"])

    r1 = pay(client, invoice["id"], "40.00", reference="ref-partial")
    assert r1.status_code == 201, r1.text
    assert r1.json()["invoice"]["status"] == "partially_paid"
    assert Decimal(r1.json()["invoice"]["amount_paid"]) == Decimal("40.00")

    r2 = pay(client, invoice["id"], "60.00", reference="ref-final")
    assert r2.status_code == 201, r2.text
    assert r2.json()["invoice"]["status"] == "paid"
    assert Decimal(r2.json()["invoice"]["amount_paid"]) == Decimal("100.00")


def test_payment_cannot_exceed_remaining_unpaid_amount(client):
    customer = make_customer(client)
    plan = make_plan(client, price="100.00")
    invoice = make_invoice(client, make_subscription(client, customer["id"], plan["id"])["id"])

    r = pay(client, invoice["id"], "150.00")
    assert r.status_code == 422

    current = client.get(f"/invoices/{invoice['id']}").json()
    assert Decimal(current["amount_paid"]) == Decimal("0")
    assert current["status"] == "open"


def test_failed_payment_does_not_increase_amount_paid(client):
    customer = make_customer(client)
    plan = make_plan(client, price="100.00")
    invoice = make_invoice(client, make_subscription(client, customer["id"], plan["id"])["id"])

    r = pay(client, invoice["id"], "100.00", status="failed", reference="ref-failed")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["payment_attempt"]["status"] == "failed"
    assert body["payment_attempt"]["failure_reason"] == "card_declined"
    assert Decimal(body["invoice"]["amount_paid"]) == Decimal("0")
    assert body["invoice"]["status"] == "open"

    ledger = client.get(f"/customers/{customer['id']}/ledger").json()
    assert [e["event_type"] for e in ledger] == ["invoice_created", "payment_failure"]


def test_ledger_entries_are_traceable_through_reference_id(client):
    customer = make_customer(client)
    plan = make_plan(client, price="100.00")
    invoice = make_invoice(client, make_subscription(client, customer["id"], plan["id"])["id"])
    payment = pay(client, invoice["id"], "100.00").json()

    ledger = client.get(f"/customers/{customer['id']}/ledger").json()

    assert [(e["event_type"], e["reference_id"]) for e in ledger] == [
        ("invoice_created", f"invoice:{invoice['id']}"),
        ("payment_success", f"payment_attempt:{payment['payment_attempt']['id']}"),
    ]
    assert all(e["invoice_id"] == invoice["id"] for e in ledger)


def test_duplicate_provider_reference_is_rejected(client):
    customer = make_customer(client)
    plan = make_plan(client, price="100.00")
    invoice = make_invoice(client, make_subscription(client, customer["id"], plan["id"])["id"])

    assert pay(client, invoice["id"], "10.00", reference="same-ref").status_code == 201
    assert pay(client, invoice["id"], "10.00", reference="same-ref").status_code == 409
