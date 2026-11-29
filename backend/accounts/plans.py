"""What a user's plan allows. The numbers live in settings.PLAN_LIMITS."""
from django.conf import settings

# Stripe subscription statuses that keep Premium on. "past_due" keeps access
# while Stripe retries the card, so a failed renewal doesn't lock a family out.
ACTIVE_STATUSES = {"active", "trialing", "past_due"}


def plan_key(user) -> str:
    """'teacher', 'premium' or 'free' (visitors count as 'free')."""
    if not getattr(user, "is_authenticated", False):
        return "free"
    if user.is_teacher:
        return "teacher"
    return "premium" if user.plan == user.Plan.PREMIUM else "free"


def limits(user) -> dict:
    return settings.PLAN_LIMITS[plan_key(user)]
