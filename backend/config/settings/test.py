"""Settings for pytest: like dev, with a fast (insecure) password hasher."""
from .dev import *  # noqa: F401,F403
from .dev import REST_FRAMEWORK

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Generous limits so tests don't trip them; test_throttles.py tightens them.
REST_FRAMEWORK = {**REST_FRAMEWORK, "DEFAULT_THROTTLE_RATES": {
    "demo": "10000/hour", "worksheets": "10000/hour", "auth": "10000/hour"}}

# Billing on, with fake ids; the Stripe calls themselves are replaced in tests.
STRIPE_SECRET_KEY = "sk_test_dummy"
STRIPE_WEBHOOK_SECRET = "whsec_dummy"
STRIPE_PRICE_MONTHLY = "price_month"
STRIPE_PRICE_YEARLY = "price_year"
