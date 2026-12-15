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
        "retrieve", {"id": "sub_1", "status": "active", "currency": "cad",
                     "items": {"data": [{"current_period_end": PERIOD_END}]}}))
    return calls


FOUNDING = {"active": True, "max_redemptions": 100, "times_redeemed": 0}


@pytest.fixture
def founding(monkeypatch, settings):
    """The founding-family promotion code, with a fake redemption count."""
    settings.STRIPE_FOUNDING_PROMO_ID = "promo_founding"
    state = dict(FOUNDING)
    calls = []

    def status(promo_id):
        calls.append(promo_id)
        return dict(state)
    monkeypatch.setattr("billing.stripe_api.promotion_code_status", status)
    return {"state": state, "calls": calls}


def _set(user, **fields):
    for k, v in fields.items():
        setattr(user, k, v)
    user.save()


# --- prices and currency ------------------------------------------------------

def test_config_usd(client):
    data = client.get("/api/billing/config").json()
    assert data["enabled"] is True and data["currency"] == "USD"
    assert data["family_children"] == 5 and data["founding"] is None
    assert data["free_daily"] == 1   # the free plan's sheets a day, shown on the site
    assert data["prices"] == {"month_cents": 399, "year_cents": 3199, "year_per_month_cents": 267,
                              "save_cents": 1589, "save_percent": 33}


def test_config_cad(client):
    data = client.get("/api/billing/config", HTTP_CF_IPCOUNTRY="CA").json()
    assert data["currency"] == "CAD"
    assert data["prices"] == {"month_cents": 499, "year_cents": 3999, "year_per_month_cents": 333,
                              "save_cents": 1989, "save_percent": 33}


@pytest.mark.parametrize("ip_country,language,currency", [
    ("CA", "", "CAD"),
    ("US", "", "USD"),
    ("GB", "en-GB", "USD"),          # every other country pays in USD
    ("DE", "en-CA", "USD"),          # the IP address beats the browser's language
    ("ca", "", "CAD"),
    ("XX", "fr-CA", "CAD"),          # unknown IP country: fall back to the language region
    ("T1", "", "USD"),               # Tor
    ("", "en-CA,en;q=0.9", "CAD"),   # no CDN (local development)
    ("", "en;q=0.9,fr-CA;q=0.8", "CAD"),
    ("", "en-GB;q=0.5,en-CA;q=0.9", "CAD"),   # ordered by q, not by position
    ("", "zh-Hant-TW", "USD"),
    ("", "garbage;;q=x", "USD"),
    ("", "", "USD"),
])
def test_visitor_currency_from_ip_country(client, ip_country, language, currency):
    r = client.get("/api/billing/config", HTTP_CF_IPCOUNTRY=ip_country, HTTP_ACCEPT_LANGUAGE=language)
    assert r.json()["currency"] == currency
    assert client.get("/api/auth/me", HTTP_CF_IPCOUNTRY=ip_country, HTTP_ACCEPT_LANGUAGE=language
                      ).json()["country"] == ("US" if ip_country == "US" else "CA")   # Canada first


def test_visitors_cant_pick_a_currency(client):
    assert client.get("/api/billing/config?currency=CAD").json()["currency"] == "USD"


def test_geoip_header_is_configurable(client, settings):
    settings.GEOIP_COUNTRY_HEADER = "HTTP_X_COUNTRY"
    assert client.get("/api/billing/config", HTTP_X_COUNTRY="CA").json()["currency"] == "CAD"
    assert client.get("/api/billing/config", HTTP_CF_IPCOUNTRY="CA").json()["currency"] == "USD"


def test_account_currency_follows_country_then_locks(parent_client, parent):
    assert parent_client.get("/api/billing/config", HTTP_CF_IPCOUNTRY="CA").json()["currency"] == "USD"
    _set(parent, country="CA")
    data = parent_client.get("/api/billing/config").json()
    assert data["currency"] == "CAD" and data["currency_locked"] is False
    _set(parent, currency="CAD", country="US")       # subscribed in CAD, then moved
    data = parent_client.get("/api/billing/config").json()
    assert data["currency"] == "CAD" and data["currency_locked"] is True
    me = parent_client.get("/api/auth/me").json()
    assert me["currency"] == "CAD" and me["currency_locked"] is True


def test_billing_needs_all_four_prices(settings, client):
    settings.STRIPE_PRICES = {**settings.STRIPE_PRICES,
                              "CAD": {**settings.STRIPE_PRICES["CAD"], "year": ""}}
    assert client.get("/api/billing/config").json()["enabled"] is False


# --- checkout -----------------------------------------------------------------

def test_checkout(parent_client, parent, fake_stripe):
    r = parent_client.post("/api/billing/checkout", {"interval": "year"}, format="json")
    assert r.status_code == 200 and r.json()["url"].startswith("https://checkout.stripe.test")
    kwargs = fake_stripe["checkout"][0]
    assert kwargs["price_id"] == "price_year_usd" and kwargs["customer_id"] == "cus_123"
    assert kwargs["user_id"] == parent.pk and not kwargs.get("promotion_code")
    parent.refresh_from_db()
    assert parent.stripe_customer_id == "cus_123" and parent.plan == "free"   # only webhooks change the plan
    assert parent.currency == ""                                              # locked only once paid
    parent_client.post("/api/billing/checkout", {"interval": "month"}, format="json")
    assert len(fake_stripe["customer"]) == 1                                  # customer is reused
    assert fake_stripe["checkout"][1]["price_id"] == "price_month_usd"


def test_canadian_account_checks_out_in_cad(parent_client, parent, fake_stripe):
    _set(parent, country="CA")
    parent_client.post("/api/billing/checkout", {"interval": "month"}, format="json")
    parent_client.post("/api/billing/checkout", {"interval": "year"}, format="json")
    assert [c["price_id"] for c in fake_stripe["checkout"]] == ["price_month_cad", "price_year_cad"]


def test_locked_currency_wins_over_country(parent_client, parent, fake_stripe):
    _set(parent, country="CA", currency="USD")   # subscribed in USD before moving
    parent_client.post("/api/billing/checkout", {"interval": "year"}, format="json")
    assert fake_stripe["checkout"][0]["price_id"] == "price_year_usd"


def test_checkout_stripe_error_is_friendly(parent_client, monkeypatch, fake_stripe):
    def boom(**kwargs):
        raise RuntimeError("stripe says no")
    monkeypatch.setattr("billing.stripe_api.create_checkout_session", boom)
    r = parent_client.post("/api/billing/checkout", {"interval": "month"}, format="json")
    assert r.status_code == 502 and "payment page" in r.json()["error"]


# --- founding-family offer ----------------------------------------------------

def test_founding_offer_shown_with_spots_left(client, founding):
    founding["state"]["times_redeemed"] = 58
    data = client.get("/api/billing/config", HTTP_CF_IPCOUNTRY="CA").json()
    assert data["founding"] == {"spots_left": 42, "year_cents": 2999}
    assert client.get("/api/billing/config").json()["founding"]["year_cents"] == 2299
    assert len(founding["calls"]) == 1                     # cached: Stripe asked once


@pytest.mark.parametrize("state", [
    {"times_redeemed": 100},
    {"times_redeemed": 120},
    {"active": False},
    {"max_redemptions": None},
])
def test_founding_offer_hidden_when_over(client, founding, state):
    founding["state"].update(state)
    assert client.get("/api/billing/config").json()["founding"] is None


def test_founding_offer_hidden_when_stripe_fails(client, founding, monkeypatch):
    def boom(promo_id):
        raise RuntimeError("stripe down")
    monkeypatch.setattr("billing.stripe_api.promotion_code_status", boom)
    assert client.get("/api/billing/config").json()["founding"] is None


def test_founding_code_applied_to_yearly_only(parent_client, fake_stripe, founding):
    parent_client.post("/api/billing/checkout", {"interval": "year"}, format="json")
    parent_client.post("/api/billing/checkout", {"interval": "month"}, format="json")
    year, month = fake_stripe["checkout"]
    assert year["promotion_code"] == "promo_founding"
    assert not month.get("promotion_code")


def test_founding_code_not_applied_when_over(parent_client, fake_stripe, founding):
    founding["state"]["times_redeemed"] = 100
    parent_client.post("/api/billing/checkout", {"interval": "year"}, format="json")
    assert not fake_stripe["checkout"][0].get("promotion_code")


def test_founding_code_refused_falls_back_to_normal_price(parent_client, monkeypatch, fake_stripe, founding):
    calls = []

    def checkout(**kwargs):
        calls.append(kwargs)
        if kwargs.get("promotion_code"):
            raise RuntimeError("This promotion code has been used up")
        return "https://checkout.stripe.test/normal"
    monkeypatch.setattr("billing.stripe_api.create_checkout_session", checkout)
    r = parent_client.post("/api/billing/checkout", {"interval": "year"}, format="json")
    assert r.status_code == 200 and r.json()["url"].endswith("/normal")
    assert calls[0]["promotion_code"] == "promo_founding" and not calls[1].get("promotion_code")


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
    obj = (event.get("data") or {}).get("object") or {}
    if event.get("type") in ("customer.subscription.created", "customer.subscription.updated"):
        # the webhook re-reads the subscription from Stripe; here Stripe agrees with the event
        monkeypatch.setattr("billing.stripe_api.retrieve_subscription", lambda sub_id: obj)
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
    assert parent.currency == "CAD"                       # locked from the subscription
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


def test_currency_lock_survives_cancel_and_never_flips(monkeypatch, parent):
    _set(parent, stripe_customer_id="cus_7")

    def sub_event(kind, currency):
        return {"type": kind, "data": {"object": {"id": "sub_7", "customer": "cus_7", "status": "active",
                                                  "currency": currency, "current_period_end": PERIOD_END}}}
    post_event(monkeypatch, sub_event("customer.subscription.created", "usd"))
    parent.refresh_from_db()
    assert parent.currency == "USD" and parent.plan == "premium"
    post_event(monkeypatch, sub_event("customer.subscription.deleted", "usd"))
    parent.refresh_from_db()
    assert parent.currency == "USD" and parent.plan == "free"    # still locked after cancelling
    post_event(monkeypatch, sub_event("customer.subscription.created", "cad"))   # shouldn't happen
    parent.refresh_from_db()
    assert parent.currency == "USD"
