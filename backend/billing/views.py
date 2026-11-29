"""Billing: Stripe Checkout, Customer Portal and webhooks (all under /api/billing/).

The plan is only ever changed by verified webhooks, never by the browser.
"""
import logging
from datetime import datetime, timezone as dt_timezone

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import require_parent
from accounts.plans import ACTIVE_STATUSES

from . import stripe_api

log = logging.getLogger(__name__)


def _bad(message, code=status.HTTP_400_BAD_REQUEST):
    return Response({"error": message}, status=code)


@api_view(["GET"])
def config(request):
    """What the pricing page needs: is billing on, the currency and the price labels.
    The account's country wins; visitors pass ?country=US|CA."""
    if request.user.is_authenticated:
        country = request.user.country
    else:
        country = str(request.query_params.get("country", "US")).upper()
    prices = stripe_api.prices_for(country)
    return Response({
        "enabled": stripe_api.enabled(),
        "currency": prices["currency"],
        "prices": {"month": prices["label_month"], "year": prices["label_year"]},
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def checkout(request):
    """{interval: "month"|"year"} -> {url} of a Stripe Checkout page."""
    require_parent(request)
    user = request.user
    if not stripe_api.enabled():
        return _bad("Payments aren't set up yet.", status.HTTP_503_SERVICE_UNAVAILABLE)
    if user.is_teacher:
        return _bad("Teacher accounts are free - no subscription needed.")
    if user.plan == User.Plan.PREMIUM:
        return _bad("You already have Premium. Use 'Manage subscription' to change it.")
    interval = (request.data or {}).get("interval") if isinstance(request.data, dict) else None
    if interval not in ("month", "year"):
        return _bad("Choose monthly or yearly.")
    price = stripe_api.prices_for(user.country)[interval]   # CAD for Canadian accounts
    try:
        if not user.stripe_customer_id:
            user.stripe_customer_id = stripe_api.create_customer(user.email, user.pk)
            user.save(update_fields=["stripe_customer_id"])
        url = stripe_api.create_checkout_session(
            customer_id=user.stripe_customer_id, price_id=price, user_id=user.pk,
            success_url=f"{settings.SITE_URL}/parent?billing=success",
            cancel_url=f"{settings.SITE_URL}/pricing",
        )
    except Exception:  # e.g. Stripe down, or a customer who already paid in the other currency
        log.exception("Stripe checkout failed for user %s", user.pk)
        return _bad("We couldn't open the payment page. Please try again later or contact us.",
                    status.HTTP_502_BAD_GATEWAY)
    return Response({"url": url})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def portal(request):
    """-> {url} of the Stripe Customer Portal (change card, cancel, invoices)."""
    require_parent(request)
    if not stripe_api.enabled():
        return _bad("Payments aren't set up yet.", status.HTTP_503_SERVICE_UNAVAILABLE)
    if not request.user.stripe_customer_id:
        return _bad("There's no subscription on this account yet.")
    url = stripe_api.create_portal_session(customer_id=request.user.stripe_customer_id,
                                           return_url=f"{settings.SITE_URL}/parent")
    return Response({"url": url})


def _period_end(sub: dict):
    """Newer Stripe API versions keep the period on the subscription items."""
    ts = sub.get("current_period_end")
    if ts is None:
        items = (sub.get("items") or {}).get("data") or []
        ts = items[0].get("current_period_end") if items else None
    return datetime.fromtimestamp(ts, tz=dt_timezone.utc) if ts else None


def apply_subscription(user: User, sub: dict, deleted: bool = False):
    """Make the user's plan match a Stripe subscription object."""
    sub_status = "canceled" if deleted else sub.get("status", "")
    user.stripe_subscription_id = sub.get("id", "")
    user.subscription_status = sub_status
    user.current_period_end = _period_end(sub)
    user.plan = User.Plan.PREMIUM if sub_status in ACTIVE_STATUSES else User.Plan.FREE
    user.save(update_fields=["stripe_subscription_id", "subscription_status", "current_period_end", "plan"])


def _user_for(obj: dict) -> User | None:
    user = None
    ref = obj.get("client_reference_id")
    if ref and str(ref).isdigit():
        user = User.objects.filter(pk=int(ref)).first()
    if user is None and obj.get("customer"):
        user = User.objects.filter(stripe_customer_id=obj["customer"]).first()
    return user


@csrf_exempt
@require_POST
def webhook(request):
    """Stripe -> us. Verified with the webhook signing secret; safe to receive
    the same event twice (every handler just copies Stripe's current state)."""
    if not (stripe_api.enabled() and settings.STRIPE_WEBHOOK_SECRET):
        return HttpResponse(status=503)
    try:
        event = stripe_api.verify_webhook(request.body, request.META.get("HTTP_STRIPE_SIGNATURE", ""))
    except Exception:  # bad signature or not JSON
        return HttpResponse(status=400)

    kind = event.get("type", "")
    obj = (event.get("data") or {}).get("object") or {}
    if kind == "checkout.session.completed":
        user = _user_for(obj)
        if user is not None:
            if obj.get("customer") and not user.stripe_customer_id:
                user.stripe_customer_id = obj["customer"]
                user.save(update_fields=["stripe_customer_id"])
            if obj.get("subscription"):
                apply_subscription(user, stripe_api.retrieve_subscription(obj["subscription"]))
    elif kind in ("customer.subscription.created", "customer.subscription.updated",
                  "customer.subscription.deleted"):
        user = _user_for(obj)
        if user is not None:
            apply_subscription(user, obj, deleted=kind.endswith("deleted"))
        else:
            log.warning("Stripe %s for unknown customer %s", kind, obj.get("customer"))
    return JsonResponse({"received": True})
