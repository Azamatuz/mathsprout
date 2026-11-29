"""Cancelling in the parent area, the confirmation email, duplicate webhooks and
the billing summary. Stripe calls are replaced, so nothing touches the network."""
import json
from datetime import datetime, timezone

import pytest
from django.core import mail
from django.test import Client

from billing.models import StripeEvent

pytestmark = pytest.mark.django_db

PERIOD_END = 1_800_000_000   # 2027-01-15


def subscriber(user, **extra):
    fields = dict(stripe_customer_id="cus_1", stripe_subscription_id="sub_1", subscription_status="active",
                  plan="premium", currency="CAD",
                  current_period_end=datetime.fromtimestamp(PERIOD_END, tz=timezone.utc))
    fields.update(extra)
    for k, v in fields.items():
        setattr(user, k, v)
    user.save()
    return user


def stripe_sub(**extra):
    sub = {"id": "sub_1", "customer": "cus_1", "status": "active", "currency": "cad",
           "cancel_at_period_end": False, "cancel_at": None,
           "items": {"data": [{"current_period_end": PERIOD_END,
                               "price": {"unit_amount": 3999, "currency": "cad", "recurring": {"interval": "year"}}}]}}
    sub.update(extra)
    return sub


@pytest.fixture
def stripe_updates(monkeypatch):
    """Fake subscriptions.update: returns the subscription with the new flag."""
    calls = []

    def update(sub_id, cancel):
        calls.append((sub_id, cancel))
        return stripe_sub(cancel_at_period_end=cancel)
    monkeypatch.setattr("billing.stripe_api.set_cancel_at_period_end", update)
    return calls


def test_cancel_keeps_premium_until_period_end(parent_client, parent, stripe_updates):
    subscriber(parent)
    r = parent_client.post("/api/billing/cancel")
    assert r.status_code == 200
    assert r.json()["cancel_at_period_end"] is True and r.json()["plan"] == "premium"
    assert stripe_updates == [("sub_1", True)]
    parent.refresh_from_db()
    assert parent.plan == "premium" and parent.cancel_at_period_end
    assert int(parent.current_period_end.timestamp()) == PERIOD_END
    me = parent_client.get("/api/auth/me").json()
    assert me["cancel_at_period_end"] is True and me["plan"] == "premium"
    # one confirmation email, with the end date
    assert len(mail.outbox) == 1
    assert "cancelled" in mail.outbox[0].subject and "January 15, 2027" in mail.outbox[0].body
    assert "won't be charged again" in mail.outbox[0].body


def test_cancel_twice_is_harmless(parent_client, parent, stripe_updates):
    subscriber(parent)
    assert parent_client.post("/api/billing/cancel").status_code == 200
    assert parent_client.post("/api/billing/cancel").status_code == 200
    assert len(stripe_updates) == 1 and len(mail.outbox) == 1


def test_resume_then_cancel_again(parent_client, parent, stripe_updates):
    subscriber(parent, cancel_at_period_end=True)
    r = parent_client.post("/api/billing/resume")
    assert r.status_code == 200 and r.json()["cancel_at_period_end"] is False
    parent.refresh_from_db()
    assert not parent.cancel_at_period_end and len(mail.outbox) == 0
    parent_client.post("/api/billing/cancel")
    assert len(mail.outbox) == 1


def test_cancel_needs_a_running_subscription(parent_client, parent, stripe_updates):
    assert parent_client.post("/api/billing/cancel").status_code == 400
    subscriber(parent, subscription_status="canceled", plan="free")
    assert parent_client.post("/api/billing/cancel").status_code == 400
    assert stripe_updates == []


def test_cancel_needs_unlocked_parent_area(parent_client, parent, stripe_updates):
    subscriber(parent)
    parent_client.post("/api/auth/pin", {"pin": "1357", "password": "correct-horse-battery-9"}, format="json")
    parent_client.post("/api/auth/lock")
    assert parent_client.post("/api/billing/cancel").status_code == 403
    assert Client().post("/api/billing/cancel").status_code in (401, 403)


def test_cancel_stripe_error_changes_nothing(parent_client, parent, monkeypatch):
    subscriber(parent)

    def boom(*a):
        raise RuntimeError("stripe down")
    monkeypatch.setattr("billing.stripe_api.set_cancel_at_period_end", boom)
    r = parent_client.post("/api/billing/cancel")
    assert r.status_code == 502 and "Nothing was changed" in r.json()["error"]
    parent.refresh_from_db()
    assert not parent.cancel_at_period_end and len(mail.outbox) == 0


# --- webhooks -------------------------------------------------------------------

def post_event(monkeypatch, event, current=None):
    monkeypatch.setattr("billing.stripe_api.verify_webhook", lambda payload, sig: json.loads(payload))
    monkeypatch.setattr("billing.stripe_api.retrieve_subscription",
                        lambda sub_id: current or event["data"]["object"])
    return Client().post("/api/billing/webhook", data=json.dumps(event), content_type="application/json",
                         HTTP_STRIPE_SIGNATURE="t=1,v1=x")


def test_cancel_in_stripe_portal_also_sends_one_email(monkeypatch, parent):
    subscriber(parent)
    event = {"id": "evt_1", "type": "customer.subscription.updated",
             "data": {"object": stripe_sub(cancel_at_period_end=True)}}
    assert post_event(monkeypatch, event).status_code == 200
    parent.refresh_from_db()
    assert parent.cancel_at_period_end and parent.plan == "premium"
    assert len(mail.outbox) == 1
    # Stripe sends the same event again: skipped
    r = post_event(monkeypatch, event)
    assert r.status_code == 200 and r.json().get("duplicate") is True
    assert len(mail.outbox) == 1 and StripeEvent.objects.count() == 1


def test_cancel_at_date_counts_as_cancelled(monkeypatch, parent):
    subscriber(parent)
    event = {"id": "evt_2", "type": "customer.subscription.updated",
             "data": {"object": stripe_sub(cancel_at=PERIOD_END)}}
    post_event(monkeypatch, event)
    parent.refresh_from_db()
    assert parent.cancel_at_period_end and len(mail.outbox) == 1


def test_old_event_cant_undo_newer_state(monkeypatch, parent):
    """An out-of-date 'active, renewing' event arrives after the cancellation:
    the webhook reads the current subscription from Stripe instead."""
    subscriber(parent, cancel_at_period_end=True)
    old = {"id": "evt_old", "type": "customer.subscription.updated", "data": {"object": stripe_sub()}}
    post_event(monkeypatch, old, current=stripe_sub(cancel_at_period_end=True))
    parent.refresh_from_db()
    assert parent.cancel_at_period_end


def test_period_ends_premium_ends(monkeypatch, parent):
    subscriber(parent, cancel_at_period_end=True)
    event = {"id": "evt_3", "type": "customer.subscription.deleted",
             "data": {"object": stripe_sub(status="canceled", cancel_at_period_end=True)}}
    post_event(monkeypatch, event)
    parent.refresh_from_db()
    assert parent.plan == "free" and not parent.cancel_at_period_end
    assert parent.currency == "CAD" and len(mail.outbox) == 0


def test_failed_handling_is_retried(monkeypatch, parent):
    subscriber(parent)
    event = {"id": "evt_4", "type": "customer.subscription.updated", "data": {"object": stripe_sub()}}
    monkeypatch.setattr("billing.stripe_api.verify_webhook", lambda payload, sig: json.loads(payload))

    def boom(sub_id):
        raise RuntimeError("stripe down")
    monkeypatch.setattr("billing.stripe_api.retrieve_subscription", boom)
    r = Client().post("/api/billing/webhook", data=json.dumps(event), content_type="application/json")
    assert r.status_code == 500
    assert not StripeEvent.objects.exists()      # not marked as handled: Stripe's retry will work
    assert post_event(monkeypatch, event).status_code == 200


# --- billing summary ----------------------------------------------------------

INVOICES = [
    {"id": "in_2", "number": "MS-0002", "created": PERIOD_END - 100, "total": 3389, "currency": "cad",
     "status": "paid", "hosted_invoice_url": "https://invoice.stripe.test/2", "invoice_pdf": "https://pdf/2"},
    {"id": "in_d", "number": None, "created": PERIOD_END, "total": 0, "currency": "cad",
     "status": "draft", "hosted_invoice_url": None, "invoice_pdf": None},
]


@pytest.fixture
def stripe_reads(monkeypatch):
    state = {"sub": stripe_sub(latest_invoice={"billing_reason": "subscription_create",
                                               "total_excluding_tax": 2999})}
    monkeypatch.setattr("billing.stripe_api.subscription_details", lambda sub_id: state["sub"])
    monkeypatch.setattr("billing.stripe_api.list_invoices", lambda customer: INVOICES)
    return state


def test_summary(parent_client, parent, stripe_reads):
    subscriber(parent)
    data = parent_client.get("/api/billing/summary").json()
    sub = data["subscription"]
    assert sub["interval"] == "year" and sub["currency"] == "CAD" and sub["status"] == "active"
    assert sub["amount_cents"] == 2999                   # what they really pay (founding price)
    assert sub["next_payment"].startswith("2027-01-15") and sub["ends_on"] is None
    assert [i["id"] for i in data["invoices"]] == ["in_2"]   # drafts aren't payments
    assert data["invoices"][0]["url"] == "https://invoice.stripe.test/2"
    assert data["invoices"][0]["amount_cents"] == 3389 and data["invoices"][0]["currency"] == "CAD"


def test_summary_when_cancelled(parent_client, parent, stripe_reads):
    subscriber(parent, cancel_at_period_end=True)
    stripe_reads["sub"] = stripe_sub(cancel_at_period_end=True)
    sub = parent_client.get("/api/billing/summary").json()["subscription"]
    assert sub["cancel_at_period_end"] is True and sub["next_payment"] is None
    assert sub["ends_on"].startswith("2027-01-15") and sub["amount_cents"] == 3999


def test_summary_without_customer_or_on_error(parent_client, parent, monkeypatch):
    assert parent_client.get("/api/billing/summary").json() == {"subscription": None, "invoices": []}
    subscriber(parent)

    def boom(*a):
        raise RuntimeError("stripe down")
    monkeypatch.setattr("billing.stripe_api.subscription_details", boom)
    assert parent_client.get("/api/billing/summary").status_code == 502
