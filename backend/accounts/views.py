"""Parent auth, parent PIN, and child profiles (all under /api/)."""
import re

from django.conf import settings
from django.contrib.auth import authenticate, login, logout, password_validation
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from billing import stripe_api
from practice.throttles import AuthThrottle

from .geo import visitor_country
from .models import ChildProfile, User
from .permissions import PARENT_UNLOCKED, enforce_csrf, parent_unlocked, require_parent
from .plans import limits, plan_key

PIN_RE = re.compile(r"^\d{4}$")
NUMBER_RUN = re.compile(r"\d{3,}")


def _bad(message, fields=None, code=status.HTTP_400_BAD_REQUEST):
    body = {"error": message}
    if fields:
        body["fields"] = fields
    return Response(body, status=code)


def _data(request) -> dict:
    return request.data if isinstance(request.data, dict) else {}


def user_payload(request) -> dict:
    u = request.user
    if not u.is_authenticated:
        # the visitor's country (from the IP address), to preselect prices and worksheets
        # Canada first: only visitors detected in the US start on US worksheets.
        return {"authenticated": False, "country": "US" if visitor_country(request) == "US" else "CA"}
    return {
        "authenticated": True,
        "email": u.email,
        "role": u.role,
        "country": u.country,
        "plan": plan_key(u),               # "free" | "premium" | "teacher"
        "limits": limits(u),
        "currency": u.billing_currency,        # what this family pays in
        "currency_locked": bool(u.currency),   # subscribed once: can't change any more
        "subscription_status": u.subscription_status,
        "current_period_end": u.current_period_end,
        "cancel_at_period_end": u.cancel_at_period_end,
        "billing_enabled": stripe_api.enabled(),
        "has_pin": u.has_pin,
        "parent_unlocked": parent_unlocked(request),
    }


def _start_session(request, user):
    login(request, user)
    request.session[PARENT_UNLOCKED] = True   # the parent just typed their password


# --- auth ---------------------------------------------------------------------

@ensure_csrf_cookie
@api_view(["GET", "PATCH", "DELETE"])
def me(request):
    """GET: who is logged in (also sets the CSRF cookie). PATCH {country}: settings.
    DELETE {password}: delete the account and everything in it."""
    if request.method == "DELETE":
        return _delete_account(request)
    if request.method == "PATCH":
        if not request.user.is_authenticated:
            return _bad("Not logged in.", code=status.HTTP_403_FORBIDDEN)
        require_parent(request)
        country = str(_data(request).get("country", "")).upper()
        if country not in User.Country.values:
            return _bad("Unknown country.", {"country": "Choose US or CA."})
        request.user.country = country
        request.user.save(update_fields=["country"])
    return Response(user_payload(request))


def _delete_account(request):
    """Deletes the parent/teacher, their children and all worksheets (cascade).
    A running subscription is cancelled at Stripe first."""
    if not request.user.is_authenticated:
        return _bad("Not logged in.", code=status.HTTP_403_FORBIDDEN)
    require_parent(request)
    user = request.user
    if not user.check_password(str(_data(request).get("password", ""))):
        return _bad("Wrong password.", {"password": "Wrong password."})
    if user.stripe_subscription_id and user.subscription_status not in ("", "canceled"):
        try:
            stripe_api.cancel_subscription(user.stripe_subscription_id)
        except Exception:
            return _bad("We couldn't cancel your subscription. Please try again, or cancel it first "
                        "under 'Manage subscription'.", code=status.HTTP_502_BAD_GATEWAY)
    logout(request)
    user.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@throttle_classes([AuthThrottle])
def signup(request):
    """{email, password, country, role: "parent"|"teacher", consent: true} -> creates the account and logs in.

    Parents confirm they are the parent/guardian. Teachers confirm they won't
    enter information about students (teacher accounts only print)."""
    enforce_csrf(request)
    data = _data(request)
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    country = str(data.get("country", "CA")).upper()
    role = str(data.get("role", User.Role.PARENT))
    errors = {}
    if role not in User.Role.values:
        errors["role"] = "Choose parent or teacher."
    try:
        validate_email(email)
    except ValidationError:
        errors["email"] = "Enter a valid email address."
    if "email" not in errors and User.objects.filter(email__iexact=email).exists():
        errors["email"] = "An account with this email already exists. Try logging in."
    if country not in User.Country.values:
        errors["country"] = "Choose US or CA."
    if data.get("consent") is not True:
        errors["consent"] = ("Please confirm you won't enter information about students."
                             if role == User.Role.TEACHER else "Please confirm you are the parent or guardian.")
    try:
        password_validation.validate_password(password, user=User(email=email))
    except ValidationError as e:
        errors["password"] = " ".join(e.messages)
    if errors:
        return _bad("Please fix the highlighted fields.", errors)

    user = User.objects.create_user(email=email, password=password, country=country, role=role,
                                    guardian_consent_at=timezone.now() if role == User.Role.PARENT else None)
    _start_session(request, user)
    return Response(user_payload(request), status=status.HTTP_201_CREATED)


@api_view(["POST"])
@throttle_classes([AuthThrottle])
def login_view(request):
    enforce_csrf(request)
    data = _data(request)
    email = str(data.get("email", "")).strip().lower()
    user = authenticate(request, username=email, password=str(data.get("password", "")))
    if user is None:
        return _bad("Wrong email or password.", code=status.HTTP_400_BAD_REQUEST)
    _start_session(request, user)
    return Response(user_payload(request))


@api_view(["POST"])
def logout_view(request):
    logout(request)
    return Response({"authenticated": False})


@api_view(["POST"])
@throttle_classes([AuthThrottle])
def password_reset(request):
    """{email} -> emails a reset link. Always answers 200 so it can't be used
    to find out which emails have accounts."""
    enforce_csrf(request)
    email = str(_data(request).get("email", "")).strip().lower()
    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if user is not None and user.has_usable_password():
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        link = f"{settings.FRONTEND_URL}/reset/{uid}/{token}"
        send_mail(
            f"Reset your {settings.SITE_NAME} password",
            f"Hi,\n\nTo choose a new password, open this link:\n{link}\n\n"
            "If you didn't ask for this, you can ignore this email.\n",
            None,
            [user.email],
        )
    return Response({"ok": True})


@api_view(["POST"])
@throttle_classes([AuthThrottle])
def password_reset_confirm(request):
    """{uid, token, password} -> sets the new password."""
    enforce_csrf(request)
    data = _data(request)
    try:
        pk = force_str(urlsafe_base64_decode(str(data.get("uid", ""))))
        user = User.objects.get(pk=pk)
    except (ValueError, TypeError, OverflowError, User.DoesNotExist):
        user = None
    if user is None or not default_token_generator.check_token(user, str(data.get("token", ""))):
        return _bad("This reset link is invalid or has expired. Ask for a new one.")
    password = str(data.get("password", ""))
    try:
        password_validation.validate_password(password, user=user)
    except ValidationError as e:
        return _bad("Please choose a stronger password.", {"password": " ".join(e.messages)})
    user.set_password(password)
    user.save(update_fields=["password"])
    return Response({"ok": True})


# --- parent PIN ---------------------------------------------------------------

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def lock(request):
    """Lock the parent area (called when a kid starts practicing)."""
    request.session[PARENT_UNLOCKED] = False
    return Response(user_payload(request))


@api_view(["POST", "DELETE"])
@permission_classes([IsAuthenticated])
def pin(request):
    """POST {pin, password}: set or change the PIN. DELETE {password}: remove it.
    The account password is required so a kid can't change the PIN."""
    require_parent(request)
    data = _data(request)
    if not request.user.check_password(str(data.get("password", ""))):
        return _bad("Wrong password.", {"password": "Wrong password."})
    if request.method == "DELETE":
        request.user.set_pin(None)
    else:
        new_pin = str(data.get("pin", ""))
        if not PIN_RE.match(new_pin):
            return _bad("The PIN must be 4 digits.", {"pin": "The PIN must be 4 digits."})
        request.user.set_pin(new_pin)
    request.user.save(update_fields=["parent_pin"])
    request.session[PARENT_UNLOCKED] = True
    return Response(user_payload(request))


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def pin_verify(request):
    """{pin} -> unlocks the parent area. Limited to a few tries per few minutes."""
    key = f"pin-fail:{request.user.pk}"
    fails = cache.get(key, 0)
    if fails >= settings.PIN_MAX_ATTEMPTS:
        return _bad("Too many tries. Please wait a few minutes.", code=status.HTTP_429_TOO_MANY_REQUESTS)
    if not request.user.has_pin:
        request.session[PARENT_UNLOCKED] = True
        return Response(user_payload(request))
    if not request.user.check_pin(str(_data(request).get("pin", ""))):
        cache.set(key, fails + 1, settings.PIN_LOCKOUT_SECONDS)
        return _bad("Wrong PIN.")
    cache.delete(key)
    request.session[PARENT_UNLOCKED] = True
    return Response(user_payload(request))


# --- child profiles -----------------------------------------------------------

class ChildSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChildProfile
        fields = ["id", "display_name", "grade", "avatar", "color", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_display_name(self, value):
        """Nickname only. We never ask for last names; this also stops emails and
        phone numbers from being typed in by mistake."""
        value = " ".join(value.split())
        if not value:
            raise serializers.ValidationError("Please enter a nickname.")
        if "@" in value or NUMBER_RUN.search(value):
            raise serializers.ValidationError("Please use a nickname only - no emails or phone numbers.")
        if len(value.split()) > 2:
            raise serializers.ValidationError("Please use a first name or nickname only - no last names.")
        return value

    def validate_avatar(self, value):
        if value not in ChildProfile.AVATARS:
            raise serializers.ValidationError("Pick one of the avatars.")
        return value

    def validate_color(self, value):
        if value not in ChildProfile.COLORS:
            raise serializers.ValidationError("Pick one of the colours.")
        return value


def _serializer_error(ser):
    fields = {k: " ".join(str(m) for m in v) for k, v in ser.errors.items()}
    return _bad("Please fix the highlighted fields.", fields)


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def children(request):
    """GET: the parent's children (also allowed while locked, for "Who's practicing?").
    POST: add a child (parent area only)."""
    if request.method == "GET":
        return Response(ChildSerializer(request.user.children.all(), many=True).data)
    require_parent(request)
    if request.user.is_teacher:
        return _bad("Teacher accounts don't have child profiles - we never store student information.")
    allowed = limits(request.user)["children"]
    if request.user.children.count() >= allowed:
        return Response({"error": f"Your plan allows {allowed} child profile{'s' if allowed != 1 else ''}.",
                         "code": "plan_limit"}, status=status.HTTP_403_FORBIDDEN)
    ser = ChildSerializer(data=_data(request))
    if not ser.is_valid():
        return _serializer_error(ser)
    ser.save(parent=request.user)
    return Response(ser.data, status=status.HTTP_201_CREATED)


@api_view(["PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
def child_detail(request, pk):
    """Edit or delete a child. Deleting removes all of the child's worksheets too."""
    require_parent(request)
    child = get_object_or_404(ChildProfile, pk=pk, parent=request.user)
    if request.method == "DELETE":
        child.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    ser = ChildSerializer(child, data=_data(request), partial=True)
    if not ser.is_valid():
        return _serializer_error(ser)
    ser.save()
    return Response(ser.data)
