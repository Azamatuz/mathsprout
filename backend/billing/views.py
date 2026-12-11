"""Billing: Stripe Checkout, Customer Portal and webhooks (all under /api/billing/).

The plan is only ever changed by verified webhooks, never by the browser.
"""
import logging
from datetime import datetime, timezone as dt_timezone

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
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
from .models import StripeEvent

log = logging.getLogger(__name__)


def _bad(message, code=status.HTTP_400_BAD_REQUEST):
    return Response({"error": message}, status=code)


@api_view(["GET"])
def config(request):
    """What the pricing page needs, as numbers (the page formats them).

    Currency: the family's (locked, or by the account's country); for visitors the one
    for the country of their IP address (CAD for Canada, USD everywhere else).
    """
    currency = pricing.currency_for(request)
    user = request.user
    return Response({
        "enabled": stripe_api.enabled(),
        "currency": currency,
        "currency_locked": bool(user.is_authenticated and user.currency),
        "family_children": settings.PLAN_LIMITS["premium"]["children"],
        "free_daily": settings.PLAN_LIMITS["free"]["daily_worksheets"],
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
    """-> {url} of the Stripe Customer Portal (update the card; invoices)."""
    require_parent(request)
    if not stripe_api.enabled():
        return _bad("Payments aren't set up yet.", status.HTTP_503_SERVICE_UNAVAILABLE)
    if not request.user.stripe_customer_id:
        return _bad("There's no subscription on this account yet.")
    url = stripe_api.create_portal_session(customer_id=request.user.stripe_customer_id,
                                           return_url=f"{settings.SITE_URL}/parent")
    return Response({"url": url})


def _has_subscription(user) -> bool:
    return bool(user.stripe_subscription_id) and user.subscription_status in ACTIVE_STATUSES


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def cancel(request):
    """Stop renewing. Premium continues until the end of the paid period, and the
    customer is never charged again. Asking twice is harmless."""
    return _set_cancel(request, True)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def resume(request):
    """Undo a cancellation before the period ends: the subscription renews again."""
    return _set_cancel(request, False)


def _set_cancel(request, cancel_it: bool):
    require_parent(request)
    user = request.user
    if not stripe_api.enabled():
        return _bad("Payments aren't set up yet.", status.HTTP_503_SERVICE_UNAVAILABLE)
    if not _has_subscription(user):
        return _bad("There's no running subscription on this account.")
    if user.cancel_at_period_end == cancel_it:
        return Response(_cancel_state(user))           # already done
    try:
        sub = stripe_api.set_cancel_at_period_end(user.stripe_subscription_id, cancel_it)
    except Exception:
        log.exception("Stripe couldn't %s the subscription of user %s",
                      "cancel" if cancel_it else "resume", user.pk)
        return _bad("We couldn't reach our payment provider. Nothing was changed; please try again.",
                    status.HTTP_502_BAD_GATEWAY)
    apply_subscription(user, sub)
    return Response(_cancel_state(user))


def _cancel_state(user) -> dict:
    return {"plan": "premium" if user.plan == User.Plan.PREMIUM else "free",
            "cancel_at_period_end": user.cancel_at_period_end,
            "current_period_end": user.current_period_end}


def _iso(ts):
    return datetime.fromtimestamp(ts, tz=dt_timezone.utc).isoformat() if ts else None


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def summary(request):
    """The parent area's billing section: the subscription (amount, currency, how often,
    next payment or end date) and the payment history with receipt links. Read live
    from Stripe, so it always shows what Stripe charges."""
    require_parent(request)
    user = request.user
    out = {"subscription": None, "invoices": []}
    if not (stripe_api.enabled() and user.stripe_customer_id):
        return Response(out)
    try:
        if user.stripe_subscription_id and user.subscription_status not in ("", "canceled"):
            out["subscription"] = _subscription_summary(
                stripe_api.subscription_details(user.stripe_subscription_id))
        out["invoices"] = [
            {"id": inv.get("id"), "number": inv.get("number"), "date": _iso(inv.get("created")),
             "amount_cents": inv.get("total"), "currency": str(inv.get("currency") or "").upper(),
             "status": inv.get("status"), "url": inv.get("hosted_invoice_url"), "pdf": inv.get("invoice_pdf")}
            for inv in stripe_api.list_invoices(user.stripe_customer_id)
            if inv.get("status") in ("paid", "open")
        ]
    except Exception:
        log.exception("Couldn't load billing details for user %s", user.pk)
        return _bad("We couldn't load your billing details right now.", status.HTTP_502_BAD_GATEWAY)
    return Response(out)


def _subscription_summary(sub: dict) -> dict:
    item = ((sub.get("items") or {}).get("data") or [{}])[0]
    price = item.get("price") or {}
    amount = price.get("unit_amount")
    invoice = sub.get("latest_invoice")
    # The latest regular invoice shows what the family really pays (founding discount
    # included), before tax: Stripe adds tax by where they live.
    if isinstance(invoice, dict) and invoice.get("billing_reason") in ("subscription_create", "subscription_cycle"):
        amount = invoice.get("total_excluding_tax", amount)
    ending = _cancelling(sub)
    period_end = _period_end(sub)
    ends = sub.get("cancel_at") or (period_end.timestamp() if period_end else None)
    return {
        "status": sub.get("status"),
        "interval": (price.get("recurring") or {}).get("interval"),   # "month" | "year"
        "amount_cents": amount,
        "currency": str(sub.get("currency") or price.get("currency") or "").upper(),
        "cancel_at_period_end": ending,
        "next_payment": None if ending else (period_end.isoformat() if period_end else None),
        "ends_on": _iso(ends) if ending else None,
    }


def _cancelling(sub: dict) -> bool:
    """Cancelled but still running (newer Stripe versions may set cancel_at instead)."""
    return bool(sub.get("cancel_at_period_end") or sub.get("cancel_at")) and sub.get("status") != "canceled"


def _send_cancel_email(user):
    end = user.current_period_end
    until = f"{end:%B} {end.day}, {end.year}" if end else "the end of your billing period"
    name = settings.SITE_NAME
    try:
        send_mail(
            f"Your {name} Premium subscription is cancelled",
            f"Hello,\n\nWe've cancelled your {name} Premium subscription, as you asked. "
            f"It won't renew and you won't be charged again.\n\n"
            f"You can keep using Premium until {until}. After that your family moves to the free "
            f"plan; your children's profiles and worksheets stay.\n\n"
            f"Changed your mind? Before then, open the parent area and choose \"Keep my subscription\":\n"
            f"{settings.FRONTEND_URL}/parent\n\nThank you for practising with us.\n{name}",
            None, [user.email])
    except Exception:
        log.exception("Couldn't send the cancellation email to user %s", user.pk)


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
    # Cancelled (here or in Stripe's portal): only the call that flips the flag sends
    # the confirmation email, so repeated clicks and duplicate webhooks don't.
    ending = False if deleted else _cancelling(sub)
    flipped = User.objects.filter(pk=user.pk, cancel_at_period_end=not ending).update(cancel_at_period_end=ending)
    user.cancel_at_period_end = ending
    if flipped and ending:
        _send_cancel_email(user)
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
    """Stripe -> us, the source of truth for plans. Verified with the webhook signing
    secret. Each event is handled once (StripeEvent), and handlers copy Stripe's current
    state, so repeats and out-of-order events are safe."""
    if not (stripe_api.enabled() and settings.STRIPE_WEBHOOK_SECRET):
        return HttpResponse(status=503)
    try:
        event = stripe_api.verify_webhook(request.body, request.META.get("HTTP_STRIPE_SIGNATURE", ""))
    except Exception:  # bad signature or not JSON
        return HttpResponse(status=400)

    try:
        with transaction.atomic():
            # A repeat of an event we already handled: acknowledge it and do nothing.
            # If handling fails, the record is rolled back and Stripe sends it again.
            if event.get("id"):
                _, new = StripeEvent.objects.get_or_create(id=event["id"], defaults={"type": event.get("type", "")})
                if not new:
                    return JsonResponse({"received": True, "duplicate": True})
            _handle(event)
    except Exception:
        log.exception("Stripe event %s failed; Stripe will send it again", event.get("id"))
        return HttpResponse(status=500)
    return JsonResponse({"received": True})


def _handle(event: dict):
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
        if user is None:
            log.warning("Stripe %s for unknown customer %s", kind, obj.get("customer"))
        elif kind.endswith("deleted"):
            apply_subscription(user, obj, deleted=True)
        else:
            # Events can arrive out of order: copy Stripe's current state, not the event's.
            apply_subscription(user, stripe_api.retrieve_subscription(obj["id"]) if obj.get("id") else obj)
