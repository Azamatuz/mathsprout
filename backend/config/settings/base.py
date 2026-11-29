"""Settings shared by every environment. dev.py / prod.py override what they need."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "accounts",
    "practice",
    "stats",
    "billing",
    "seo",
]

# Parents sign in with their email; kids never have accounts.
AUTH_USER_MODEL = "accounts.User"

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    # Session auth (cookie + CSRF) for the SPA on the same domain. Anonymous
    # requests (demo mode in phase 1) are not CSRF-checked by DRF.
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    # Abuse protection (see practice/throttles.py). Counts live in the cache.
    "DEFAULT_THROTTLE_RATES": {
        "demo": "60/hour",        # visitors' sample worksheets, per IP
        "worksheets": "600/hour",  # logged-in parents/teachers, per account
        "auth": "30/hour",         # signup / login / password reset, per IP
    },
    # Proxies in front of Django (Render = 1, Cloudflare + Render = 2) so the
    # client IP used for rate limits is the real one.
    "NUM_PROXIES": int(os.environ.get("NUM_PROXIES", "0")) or None,
}

# --- MathSprout settings -------------------------------------------------------
# Problem counts a worksheet may have. Practice sheets are always 12;
# printable sheets may use the larger counts (premium-only from phase 3).
WORKSHEET_DEFAULT_PROBLEMS = 12
WORKSHEET_PRINT_PROBLEM_CHOICES = (12, 20, 30)

# What each plan may do. Teachers get every printing feature free (their
# printouts carry our name and web address) but no child profiles: we never
# store anything about their students.
PLANS = {
    "free": {"children": 1, "daily_worksheets": 5, "stats_days": 7,
             "answer_keys": False, "print_counts": [12]},
    "premium": {"children": 5, "daily_worksheets": None, "stats_days": None,
                "answer_keys": True, "print_counts": [12, 20, 30]},
    "teacher": {"children": 0, "daily_worksheets": None, "stats_days": None,
                "answer_keys": True, "print_counts": [12, 20, 30]},
}

# Data retention (python manage.py purge_old_data, run daily).
ANSWER_RETENTION_DAYS = 90      # per-question answers; scores and stats stay
UNFINISHED_RETENTION_DAYS = 7   # practice sheets never submitted
PRINT_RETENTION_DAYS = 30       # printable sheets (answer key reprints)
DEMO_TOKEN_MAX_AGE = 2 * 24 * 3600  # visitors' sample sheets are never stored

# Wrong parent-PIN tries allowed before a short lockout.
PIN_MAX_ATTEMPTS = 5
PIN_LOCKOUT_SECONDS = 300

# Public address of the site (password-reset links, sitemap, printed footers).
SITE_NAME = "MathSprout"
SITE_URL = os.environ.get("SITE_URL", "http://localhost:5173").rstrip("/")
FRONTEND_URL = SITE_URL
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "MathSprout <no-reply@mathsprout.example>")

# Built Vue app, served by Django/WhiteNoise in production.
FRONTEND_DIST = Path(os.environ.get("FRONTEND_DIST", BASE_DIR.parent / "frontend" / "dist"))

# Stripe (test keys in development). Billing is switched off when unset.
STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "")
STRIPE_AUTOMATIC_TAX = os.environ.get("STRIPE_AUTOMATIC_TAX", "") == "1"
# One set of Stripe prices per country. US (USD) is required for billing to be on.
# Canada (CAD) is optional: without its price ids Canadians are offered USD.
# The labels are what the pricing page shows; the real amounts live on the Stripe prices.
PRICES = {
    "US": {
        "currency": "USD",
        "month": os.environ.get("STRIPE_PRICE_MONTHLY", ""),
        "year": os.environ.get("STRIPE_PRICE_YEARLY", ""),
        "label_month": os.environ.get("PRICE_LABEL_MONTHLY", "$5.99 / month"),
        "label_year": os.environ.get("PRICE_LABEL_YEARLY", "$39 / year"),
    },
    "CA": {
        "currency": "CAD",
        "month": os.environ.get("STRIPE_PRICE_MONTHLY_CAD", ""),
        "year": os.environ.get("STRIPE_PRICE_YEARLY_CAD", ""),
        "label_month": os.environ.get("PRICE_LABEL_MONTHLY_CAD", "$7.99 / month"),
        "label_year": os.environ.get("PRICE_LABEL_YEARLY_CAD", "$49 / year"),
    },
}
