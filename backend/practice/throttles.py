"""Rate limits (rates in settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]).

They protect the free service from bots and scripts; real kids and teachers
never come close to them.
"""
import ipaddress

from django.conf import settings
from rest_framework.throttling import AnonRateThrottle, SimpleRateThrottle, UserRateThrottle


class DemoThrottle(AnonRateThrottle):
    """Visitors' sample worksheets, per IP (logged-in users are not counted)."""
    scope = "demo"


class VisitorDailySamples(SimpleRateThrottle):
    """Visitors' sample sheets per IP per rolling 24 hours (settings.VISITOR_SAMPLES_PER_DAY).

    Not a bot guard but the free-plan line: a visitor can try the app, and signing up
    (free) is the way to practise every day. Checked by worksheet_create itself so the
    answer is a friendly 403 with code "sample_limit", not a bare 429."""
    scope = "visitor_daily"

    def get_rate(self):
        n = settings.VISITOR_SAMPLES_PER_DAY
        return f"{n}/day" if n > 0 else None

    def allow_request(self, request, view):
        if self.rate is None:
            return True
        return super().allow_request(request, view)

    def get_cache_key(self, request, view):
        ident = self.get_ident(request)
        if _is_internal(ident):
            # The address is the host's own proxy, not the visitor (NUM_PROXIES set wrong):
            # capping it would cap every visitor at once, so don't cap at all.
            return None
        return self.cache_format % {"scope": self.scope, "ident": ident}


def _is_internal(ident: str) -> bool:
    try:
        ip = ipaddress.ip_address(ident.split(",")[0].strip())
    except ValueError:
        return False
    return ip.is_private and not ip.is_loopback


class WorksheetThrottle(UserRateThrottle):
    """Worksheets made by a logged-in account (per account)."""
    scope = "worksheets"

    def allow_request(self, request, view):
        if not request.user.is_authenticated:
            return True   # visitors are covered by DemoThrottle
        return super().allow_request(request, view)


class AuthThrottle(SimpleRateThrottle):
    """Signup / login / password reset, per IP, logged in or not."""
    scope = "auth"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}
