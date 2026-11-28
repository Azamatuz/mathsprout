"""The parent area lock.

When a parent sets a PIN, choosing a child on "Who's practicing?" locks the
parent area for this browser session. Parent-only endpoints then answer 403
with error "parent_locked" until the PIN is entered again.
"""
from django.middleware.csrf import CsrfViewMiddleware
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission

PARENT_UNLOCKED = "parent_unlocked"   # session key
LOCKED_MESSAGE = "parent_locked"


def parent_unlocked(request) -> bool:
    user = request.user
    if not user.is_authenticated:
        return False
    return not user.has_pin or bool(request.session.get(PARENT_UNLOCKED, False))


class IsParentUnlocked(BasePermission):
    message = LOCKED_MESSAGE

    def has_permission(self, request, view):
        return parent_unlocked(request)


def require_parent(request):
    """For function views that are only partly parent-only."""
    if not parent_unlocked(request):
        raise PermissionDenied(LOCKED_MESSAGE)


class _CSRFCheck(CsrfViewMiddleware):
    def _reject(self, request, reason):
        return reason


def enforce_csrf(request):
    """DRF only checks CSRF for logged-in users; also check it on login/signup
    so another site can't log a browser into an attacker's account."""
    django_request = getattr(request, "_request", request)
    check = _CSRFCheck(lambda req: None)
    check.process_request(django_request)
    reason = check.process_view(django_request, None, (), {})
    if reason:
        raise PermissionDenied(f"CSRF failed: {reason}")
