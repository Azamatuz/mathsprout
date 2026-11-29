"""Which country a visitor is in, for the right prices and worksheets before they sign up.

1. The IP-country header that a CDN in front of the site adds to every request
   (settings.GEOIP_COUNTRY_HEADER; Cloudflare's free plan sends CF-IPCountry).
   No visitor data goes to a lookup service: the CDN already sees the request.
2. Without that header (local development, no CDN): the region in the browser's
   preferred language (en-CA, fr-CA -> Canada).
3. Otherwise "".

Only used for visitors and as a default: a parent's account has its own country,
and checkout always uses the account, never this guess. So a faked header can only
change which prices a visitor is shown.
"""
from django.conf import settings

UNKNOWN = {"", "XX", "T1"}   # Cloudflare: XX = no country, T1 = Tor


def country_from_accept_language(header: str) -> str:
    """"en-CA,en;q=0.8" -> "CA". The first preferred language that names a region."""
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
        if len(bits) >= 2 and len(bits[1]) == 2 and bits[1].isalpha():   # skips "zh-Hant", "es-419"
            return bits[1].upper()
    return ""


def visitor_country(request) -> str:
    """ISO country code like "CA", "US", "GB", or "" when unknown."""
    header = settings.GEOIP_COUNTRY_HEADER
    from_ip = str(request.META.get(header, "") if header else "").strip().upper()
    if len(from_ip) == 2 and from_ip not in UNKNOWN:
        return from_ip
    return country_from_accept_language(request.META.get("HTTP_ACCEPT_LANGUAGE", ""))
