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

from . import pricing, stripe_api

log = logging.getLogger(__name__)


def _bad(message, code=status.HTTP_400_BAD_REQUEST):
    return Response({"error": message}, status=code)


@api_view(["GET"])
def config(request):
    """What the pricing page needs, as numbers (the page formats them).

    Currency: the family's (locked or by country), or for visitors ?currency=USD|CAD,
    else their browser's Accept-Language region.
    """
    currency = pricing.currency_for(request)
    user = request.user
    return Response({
        "enabled": stripe_api.enabled(),
        "currency": currency,
        "currency_locked": bool(user.is_authenticated and user.currency),
        "family_children": settings.PLAN_LIMITS["premium"]["children"],
        "prices": pricing.price_numbers(currency),
        "founding": pricing.founding_offer(currency),   # null when over or not set up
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
    # One currency per family, for good: the locked one, else the country's.
    price = stripe_api.price_id(pricing.checkout_currency(user), interval)
    # Founding families: the yearly plan comes with the promotion code already applied.
    promo = ""
    if interval == "year" and pricing.founding_spots_left() > 0:
        promo = settings.STRIPE_FOUNDING_PROMO_ID
    session = dict(price_id=price, user_id=user.pk,
                   success_url=f"{settings.SITE_URL}/parent?billing=success",
                   cancel_url=f"{settings.SITE_URL}/pricing")
    try:
        if not user.stripe_customer_id:
            user.stripe_customer_id = stripe_api.create_customer(user.email, user.pk)
            user.save(update_fields=["stripe_customer_id"])
        session["customer_id"] = user.stripe_customer_id
        try:
            url = stripe_api.create_checkout_session(**session, promotion_code=promo)
        except Exception:
            if not promo:
                raise
            # The last spot may have just gone: re-count, and sell at the normal price.
            log.warning("Founding code refused for user %s; checking out without it", user.pk)
            pricing.forget_founding_count()
            url = stripe_api.create_checkout_session(**session)
    except Exception:  # e.g. Stripe down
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
    """Make the user's plan match a Stripe subscription object, and lock the family's
    currency the first time it subscribes (Stripe customers can't switch currency)."""
    sub_status = "canceled" if deleted else sub.get("status", "")
    user.stripe_subscription_id = sub.get("id", "")
    user.subscription_status = sub_status
    user.current_period_end = _period_end(sub)
    user.plan = User.Plan.PREMIUM if sub_status in ACTIVE_STATUSES else User.Plan.FREE
    currency = str(sub.get("currency") or "").upper()
    if currency in settings.CURRENCIES and not user.currency:
        user.currency = currency
    elif currency and currency != user.currency:
        log.warning("Subscription %s is in %s but user %s is locked to %s",
                    sub.get("id"), currency, user.pk, user.currency)
    user.save(update_fields=["stripe_subscription_id", "subscription_status", "current_period_end",
                             "plan", "currency"])
    if not deleted and user.plan == User.Plan.PREMIUM:
        pricing.forget_founding_count()   # a spot may have been used: re-count soon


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
