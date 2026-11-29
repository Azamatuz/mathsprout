"""Prices, currency choice and the founding-family offer.

Premium is one subscription per family. Amounts live in settings.STRIPE_PRICES (cents)
and every number the pricing page shows is computed here, so nothing is typed twice.
"""
import logging

from django.conf import settings
from django.core.cache import cache

from accounts.models import currency_for_country

from . import stripe_api

log = logging.getLogger(__name__)

FOUNDING_CACHE_KEY = "billing:founding-offer"


def currency_from_accept_language(header: str) -> str:
    """CAD when the browser's preferred region is Canada (en-CA, fr-CA, ...), else USD.

    Looks at the language tags in order of preference and uses the first one that
    names a region.
    """
    tags = []
    for i, part in enumerate((header or "").split(",")):
        lang, _, params = part.strip().partition(";")
        q = 1.0
        if params.strip().startswith("q="):
            try:
                q = float(params.strip()[2:])
            except ValueError:
                q = 0.0
        tags.append((-q, i, lang.strip()))
    for _, _, lang in sorted(tags):
        bits = lang.replace("_", "-").split("-")
        if len(bits) >= 2 and len(bits[1]) == 2:   # "en-CA"; skips scripts like "zh-Hant"
            return "CAD" if bits[1].upper() == "CA" else "USD"
    return "USD"


def currency_for(request) -> str:
    """The currency to show and charge.

    * Logged in: the family's locked currency, or the one for its country.
    * Visitor: ?currency=USD|CAD (the toggle), else the Accept-Language region.
    """
    user = request.user
    if user.is_authenticated:
        return user.billing_currency
    asked = str(request.query_params.get("currency", "")).upper()
    if asked in settings.CURRENCIES:
        return asked
    return currency_from_accept_language(request.META.get("HTTP_ACCEPT_LANGUAGE", ""))


def checkout_currency(user) -> str:
    """Never mixes currencies: a family that subscribed once keeps that currency."""
    return user.currency or currency_for_country(user.country)


def price_numbers(currency: str) -> dict:
    """Amounts in cents plus the yearly savings, for the pricing page."""
    p = settings.STRIPE_PRICES[currency]
    month, year = p["month_cents"], p["year_cents"]
    return {
        "month_cents": month,
        "year_cents": year,
        "year_per_month_cents": round(year / 12),
        "save_percent": round((1 - year / (month * 12)) * 100),
    }


def founding_spots_left() -> int:
    """How many founding-family spots remain (0 = offer over or not set up).

    Asks Stripe at most every FOUNDING_CACHE_SECONDS, so busy pricing pages don't
    turn into Stripe API calls.
    """
    promo_id = settings.STRIPE_FOUNDING_PROMO_ID
    if not (promo_id and stripe_api.enabled()):
        return 0
    left = cache.get(FOUNDING_CACHE_KEY)
    if left is None:
        try:
            promo = stripe_api.promotion_code_status(promo_id)
        except Exception:
            log.exception("Couldn't read the founding promotion code from Stripe")
            cache.set(FOUNDING_CACHE_KEY, 0, 60)   # hide the banner, try again soon
            return 0
        left = 0
        if promo.get("active"):
            limit = promo.get("max_redemptions")
            used = promo.get("times_redeemed") or 0
            left = max(limit - used, 0) if limit else 0
        cache.set(FOUNDING_CACHE_KEY, left, settings.FOUNDING_CACHE_SECONDS)
    return left


def forget_founding_count() -> None:
    cache.delete(FOUNDING_CACHE_KEY)


def founding_offer(currency: str) -> dict | None:
    left = founding_spots_left()
    if left <= 0:
        return None
    return {"spots_left": left, "year_cents": settings.FOUNDING_YEAR_CENTS[currency]}
