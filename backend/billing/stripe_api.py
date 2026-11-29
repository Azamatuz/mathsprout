"""The only module that talks to Stripe. Small functions with plain inputs and
outputs, so the rest of the code (and the tests) never touch the SDK.

No card data ever reaches our server: Stripe Checkout and the Customer Portal
are pages hosted by Stripe.
"""
import json

import stripe
from django.conf import settings


def enabled() -> bool:
    """Billing is on with a secret key and all four prices (monthly/yearly x USD/CAD)."""
    return bool(settings.STRIPE_SECRET_KEY) and all(
        p["month"] and p["year"] for p in settings.STRIPE_PRICES.values())


def price_id(currency: str, interval: str) -> str:
    return settings.STRIPE_PRICES[currency][interval]


def _client() -> stripe.StripeClient:
    return stripe.StripeClient(settings.STRIPE_SECRET_KEY)


def create_customer(email: str, user_id: int) -> str:
    customer = _client().v1.customers.create(params={"email": email, "metadata": {"user_id": str(user_id)}})
    return customer.id


def create_checkout_session(*, customer_id: str, price_id: str, user_id: int,
                            success_url: str, cancel_url: str, promotion_code: str = "") -> str:
    """Returns the URL of a Stripe-hosted checkout page for a subscription.

    With `promotion_code` (an id like promo_...) the discount is already applied.
    Stripe doesn't allow that together with a box for typing codes, so the box is
    only shown when no code is applied.
    """
    params = {
        "mode": "subscription",
        "customer": customer_id,
        "client_reference_id": str(user_id),
        "line_items": [{"price": price_id, "quantity": 1}],
        "success_url": success_url,
        "cancel_url": cancel_url,
        "automatic_tax": {"enabled": settings.STRIPE_AUTOMATIC_TAX},
    }
    if promotion_code:
        params["discounts"] = [{"promotion_code": promotion_code}]
    else:
        params["allow_promotion_codes"] = True
    return _client().v1.checkout.sessions.create(params=params).url


def promotion_code_status(promo_id: str) -> dict:
    """{active, max_redemptions, times_redeemed} of a promotion code."""
    promo = _client().v1.promotion_codes.retrieve(promo_id)
    return {"active": promo.active, "max_redemptions": promo.max_redemptions,
            "times_redeemed": promo.times_redeemed}


def create_portal_session(*, customer_id: str, return_url: str) -> str:
    """Stripe Customer Portal: change card, switch plan, cancel, invoices."""
    session = _client().v1.billing_portal.sessions.create(params={"customer": customer_id, "return_url": return_url})
    return session.url


def retrieve_subscription(subscription_id: str) -> dict:
    return _client().v1.subscriptions.retrieve(subscription_id).to_dict()


def set_cancel_at_period_end(subscription_id: str, cancel: bool) -> dict:
    """Cancel (stop renewing; Premium continues until the period ends) or undo that."""
    return _client().v1.subscriptions.update(
        subscription_id, params={"cancel_at_period_end": cancel}).to_dict()


def subscription_details(subscription_id: str) -> dict:
    """The subscription with its price and latest invoice, for the billing section."""
    return _client().v1.subscriptions.retrieve(
        subscription_id, params={"expand": ["latest_invoice"]}).to_dict()


def list_invoices(customer_id: str, limit: int = 24) -> list[dict]:
    """The customer's invoices, newest first, as plain dicts."""
    page = _client().v1.invoices.list(params={"customer": customer_id, "limit": limit})
    return [inv.to_dict() for inv in page.data]


def cancel_subscription(subscription_id: str) -> None:
    _client().v1.subscriptions.cancel(subscription_id)


def verify_webhook(payload: bytes, signature: str) -> dict:
    """Raises if the signature is wrong; returns the event as a plain dict."""
    _client().construct_event(payload, signature, settings.STRIPE_WEBHOOK_SECRET)
    return json.loads(payload)
