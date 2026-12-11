"""Settings for pytest: like dev, with a fast (insecure) password hasher."""
from .dev import *  # noqa: F401,F403
from .dev import PLAN_LIMITS, REST_FRAMEWORK, STRIPE_PRICES

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Generous limits so tests don't trip them; test_throttles.py tightens them.
REST_FRAMEWORK = {**REST_FRAMEWORK, "DEFAULT_THROTTLE_RATES": {
    "demo": "10000/hour", "worksheets": "10000/hour", "auth": "10000/hour"}}

# Most tests make several sheets; the limits have their own tests (test_plans.py).
PLAN_LIMITS = {**PLAN_LIMITS, "free": {**PLAN_LIMITS["free"], "daily_worksheets": 1}}
VISITOR_SAMPLES_PER_DAY = 0

# Billing on, with fake ids; the Stripe calls themselves are replaced in tests.
STRIPE_SECRET_KEY = "sk_test_dummy"
STRIPE_WEBHOOK_SECRET = "whsec_dummy"
STRIPE_PRICES = {
    "USD": {**STRIPE_PRICES["USD"], "month": "price_month_usd", "year": "price_year_usd"},
    "CAD": {**STRIPE_PRICES["CAD"], "month": "price_month_cad", "year": "price_year_cad"},
}
