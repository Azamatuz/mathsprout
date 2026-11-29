"""The only module that talks to Stripe. Small functions with plain inputs and
outputs, so the rest of the code (and the tests) never touch the SDK.

No card data ever reaches our server: Stripe Checkout and the Customer Portal
are pages hosted by Stripe.
"""
import json

import stripe
from django.conf import settings


def _has_ids(prices: dict) -> bool:
    return bool(prices.get("month") and prices.get("year"))


def enabled() -> bool:
    """Billing is on when there's a secret key and the USD prices (the fallback)."""
    return bool(settings.STRIPE_SECRET_KEY and _has_ids(settings.PRICES["US"]))


def prices_for(country: str) -> dict:
    """The price set for a country: its own currency if its Stripe prices are set
    (or billing is off and we're only showing labels), otherwise USD."""
    own = settings.PRICES.get(country)
    if own and (_has_ids(own) or not enabled()):
        return own
    return settings.PRICES["US"]


def _client() -> stripe.StripeClient:
    return stripe.StripeClient(settings.STRIPE_SECRET_KEY)


def create_customer(email: str, user_id: int) -> str:
    customer = _client().v1.customers.create(params={"email": email, "metadata": {"user_id": str(user_id)}})
    return customer.id


def create_checkout_session(*, customer_id: str, price_id: str, user_id: int,
                            success_url: str, cancel_url: str) -> str:
    """Returns the URL of a Stripe-hosted checkout page for a subscription."""
    session = _client().v1.checkout.sessions.create(params={
        "mode": "subscription",
        "customer": customer_id,
        "client_reference_id": str(user_id),
        "line_items": [{"price": price_id, "quantity": 1}],
        "success_url": success_url,
        "cancel_url": cancel_url,
        "allow_promotion_codes": True,
        "automatic_tax": {"enabled": settings.STRIPE_AUTOMATIC_TAX},
    })
    return session.url


def create_portal_session(*, customer_id: str, return_url: str) -> str:
    """Stripe Customer Portal: change card, switch plan, cancel, invoices."""
    session = _client().v1.billing_portal.sessions.create(params={"customer": customer_id, "return_url": return_url})
    return session.url


def retrieve_subscription(subscription_id: str) -> dict:
    return _client().v1.subscriptions.retrieve(subscription_id).to_dict()


def cancel_subscription(subscription_id: str) -> None:
    _client().v1.subscriptions.cancel(subscription_id)


def verify_webhook(payload: bytes, signature: str) -> dict:
    """Raises if the signature is wrong; returns the event as a plain dict."""
    _client().construct_event(payload, signature, settings.STRIPE_WEBHOOK_SECRET)
    return json.loads(payload)
