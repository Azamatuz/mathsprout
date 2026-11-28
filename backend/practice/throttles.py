"""Rate limits (rates in settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]).

They protect the free service from bots and scripts; real kids and teachers
never come close to them.
"""
from rest_framework.throttling import AnonRateThrottle, SimpleRateThrottle, UserRateThrottle


class DemoThrottle(AnonRateThrottle):
    """Visitors' sample worksheets, per IP (logged-in users are not counted)."""
    scope = "demo"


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
