"""Stripe Checkout / Portal / webhooks. The Stripe calls are replaced, so these
tests never touch the network."""
import json

import pytest
from django.test import Client

from accounts.models import User

pytestmark = pytest.mark.django_db

PERIOD_END = 1_800_000_000


@pytest.fixture
def fake_stripe(monkeypatch):
    calls = {}

    def record(name, value):
        def fn(*args, **kwargs):
            calls.setdefault(name, []).append(kwargs or args)
            return value
        return fn

    monkeypatch.setattr("billing.stripe_api.create_customer", record("customer", "cus_123"))
    monkeypatch.setattr("billing.stripe_api.create_checkout_session", record("checkout", "https://checkout.stripe.test/s"))
    monkeypatch.setattr("billing.stripe_api.create_portal_session", record("portal", "https://billing.stripe.test/p"))
    monkeypatch.setattr("billing.stripe_api.retrieve_subscription", record(
        "retrieve", {"id": "sub_1", "status": "active", "items": {"data": [{"current_period_end": PERIOD_END}]}}))
    return calls


def test_config(client):
    data = client.get("/api/billing/config").json()
    assert data["enabled"] is True and set(data["prices"]) == {"month", "year"}


def test_checkout(parent_client, parent, fake_stripe):
    r = parent_client.post("/api/billing/checkout", {"interval": "year"}, format="json")
    assert r.status_code == 200 and r.json()["url"].startswith("https://checkout.stripe.test")
    kwargs = fake_stripe["checkout"][0]
    assert kwargs["price_id"] == "price_year" and kwargs["customer_id"] == "cus_123"
    assert kwargs["user_id"] == parent.pk
    parent.refresh_from_db()
    assert parent.stripe_customer_id == "cus_123" and parent.plan == "free"   # only webhooks change the plan
    parent_client.post("/api/billing/checkout", {"interval": "month"}, format="json")
    assert len(fake_stripe["customer"]) == 1                                  # customer is reused


def test_checkout_validation(parent_client, client, parent, fake_stripe):
    assert parent_client.post("/api/billing/checkout", {"interval": "week"}, format="json").status_code == 400
    assert client.post("/api/billing/checkout", {"interval": "month"}, format="json").status_code == 403
    parent.plan = "premium"
    parent.save()
    assert parent_client.post("/api/billing/checkout", {"interval": "month"}, format="json").status_code == 400


def test_checkout_needs_parent_unlocked(parent_client, fake_stripe):
    parent_client.post("/api/auth/pin", {"pin": "1357", "password": "correct-horse-battery-9"}, format="json")
    parent_client.post("/api/auth/lock")
    assert parent_client.post("/api/billing/checkout", {"interval": "month"}, format="json").status_code == 403


def test_billing_off_without_keys(parent_client, settings):
    settings.STRIPE_SECRET_KEY = ""
    assert parent_client.get("/api/billing/config").json()["enabled"] is False
    assert parent_client.post("/api/billing/checkout", {"interval": "month"}, format="json").status_code == 503


def test_portal(parent_client, parent, fake_stripe):
    assert parent_client.post("/api/billing/portal").status_code == 400      # no customer yet
    parent.stripe_customer_id = "cus_9"
    parent.save()
    assert parent_client.post("/api/billing/portal").json()["url"].startswith("https://billing.stripe.test")


# --- webhooks -------------------------------------------------------------------

def post_event(monkeypatch, event, valid=True):
    def verify(payload, signature):
        if not valid:
            raise ValueError("bad signature")
        return json.loads(payload)
    monkeypatch.setattr("billing.stripe_api.verify_webhook", verify)
    return Client().post("/api/billing/webhook", data=json.dumps(event), content_type="application/json",
                         HTTP_STRIPE_SIGNATURE="t=1,v1=x")


def test_webhook_rejects_bad_signature(monkeypatch, parent):
    r = post_event(monkeypatch, {"type": "customer.subscription.updated", "data": {"object": {}}}, valid=False)
    assert r.status_code == 400


def test_checkout_completed_turns_on_premium(monkeypatch, parent, fake_stripe):
    event = {"type": "checkout.session.completed", "data": {"object": {
        "client_reference_id": str(parent.pk), "customer": "cus_123", "subscription": "sub_1"}}}
    assert post_event(monkeypatch, event).status_code == 200
    parent.refresh_from_db()
    assert parent.plan == "premium" and parent.subscription_status == "active"
    assert parent.stripe_customer_id == "cus_123" and parent.stripe_subscription_id == "sub_1"
    assert int(parent.current_period_end.timestamp()) == PERIOD_END
    # the same event again changes nothing
    assert post_event(monkeypatch, event).status_code == 200
    parent.refresh_from_db()
    assert parent.plan == "premium"


@pytest.mark.parametrize("kind,sub_status,plan", [
    ("customer.subscription.updated", "active", "premium"),
    ("customer.subscription.updated", "past_due", "premium"),   # grace while Stripe retries the card
    ("customer.subscription.updated", "unpaid", "free"),
    ("customer.subscription.updated", "canceled", "free"),
    ("customer.subscription.deleted", "active", "free"),
])
def test_subscription_changes(monkeypatch, parent, kind, sub_status, plan):
    parent.stripe_customer_id = "cus_5"
    parent.save()
    event = {"type": kind, "data": {"object": {"id": "sub_5", "customer": "cus_5", "status": sub_status,
                                               "current_period_end": PERIOD_END}}}
    assert post_event(monkeypatch, event).status_code == 200
    parent.refresh_from_db()
    assert parent.plan == plan


def test_webhook_unknown_customer_is_ignored(monkeypatch, parent):
    event = {"type": "customer.subscription.updated", "data": {"object": {"customer": "cus_nobody", "status": "active"}}}
    assert post_event(monkeypatch, event).status_code == 200
    assert User.objects.get().plan == "free"


def test_webhook_off_without_secret(settings, parent):
    settings.STRIPE_WEBHOOK_SECRET = ""
    assert Client().post("/api/billing/webhook", data="{}", content_type="application/json").status_code == 503
