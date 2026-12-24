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

# --- Prairie Sums settings ----------------------------------------------------------
# Problem counts a worksheet may have. Practice sheets are always 12;
# printable sheets may use the larger counts (premium-only from phase 3).
WORKSHEET_DEFAULT_PROBLEMS = 12
WORKSHEET_PRINT_PROBLEM_CHOICES = (12, 20, 30)

# What each plan may do: the backend enforces limits only from here (accounts/plans.py).
# Teachers get every printing feature free (their printouts carry our name and web
# address) but no child profiles: we never store anything about their students.
# Free plan: worksheets per family per rolling 24 hours (practice + printables; retries
# of missed problems are free). Change it on Render without touching code:
#   FREE_WORKSHEETS_PER_DAY=2        (0 = no limit)
FREE_WORKSHEETS_PER_DAY = int(os.environ.get("FREE_WORKSHEETS_PER_DAY", "1")) or None
# Visitors (not signed up): sample sheets per IP address per rolling 24 hours (0 = no
# limit). A few, not 1: schools and mobile networks put many people behind one address.
VISITOR_SAMPLES_PER_DAY = int(os.environ.get("VISITOR_SAMPLES_PER_DAY", "3"))

# Printable bundles sold one at a time (practice/bundles.py). Test-ready only: there is no
# bundle checkout yet, and sales stay off until BUNDLE_SALES_ENABLED=1. Cents, per currency;
# a bundle with no price for a family's currency isn't for sale to them. US prices are not
# set on purpose (not decided yet). Bundles not listed come with Premium only.
BUNDLE_SALES_ENABLED = os.environ.get("BUNDLE_SALES_ENABLED", "") == "1"
BUNDLE_PRICES = {
    "fractions-decimals-percents": {"CAD": 999},
    "sk-grade-7": {"CAD": 1499},
}

PLAN_LIMITS = {
    "free": {"children": 1, "daily_worksheets": FREE_WORKSHEETS_PER_DAY, "stats_days": 7,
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
SITE_NAME = "Prairie Sums"   # the brand: change it here (backend) and BRAND in frontend/src/strings.js
SITE_URL = os.environ.get("SITE_URL", "http://localhost:5173").rstrip("/")
FRONTEND_URL = SITE_URL
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "Prairie Sums <no-reply@prairiesums.example>")  # TODO: real domain
# Where parents' replies go (receipts say "reply to this email"). TODO: a real mailbox.
SUPPORT_EMAIL = os.environ.get("SUPPORT_EMAIL", "support@prairiesums.example")

# WhiteNoise doesn't know the app manifest's type; with nosniff on, browsers need the
# right one to offer "Install" / "Add to Home Screen".
WHITENOISE_MIMETYPES = {".webmanifest": "application/manifest+json"}

# Built Vue app, served by Django/WhiteNoise in production.
FRONTEND_DIST = Path(os.environ.get("FRONTEND_DIST", BASE_DIR.parent / "frontend" / "dist"))

# Stripe (test keys in development). Billing is switched off when unset.
STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "")
STRIPE_AUTOMATIC_TAX = os.environ.get("STRIPE_AUTOMATIC_TAX", "") == "1"
# Premium is one subscription per family (up to PLAN_LIMITS["premium"]["children"] kids).
# Four Stripe prices: monthly and yearly, in USD and CAD. Billing switches on only when
# all four are set, so a family is never moved to the other currency. The amounts here
# must match the Stripe prices; every price text on the site is computed from them.
CURRENCIES = ("USD", "CAD")
STRIPE_PRICES = {
    "USD": {"month": os.environ.get("STRIPE_PRICE_MONTHLY_USD", ""),
            "year": os.environ.get("STRIPE_PRICE_YEARLY_USD", ""),
            "month_cents": 399, "year_cents": 3199},
    "CAD": {"month": os.environ.get("STRIPE_PRICE_MONTHLY_CAD", ""),
            "year": os.environ.get("STRIPE_PRICE_YEARLY_CAD", ""),
            "month_cents": 499, "year_cents": 3999},
}
# Founding-family offer: a Stripe promotion code (forever coupon, 100 redemptions,
# yearly product only). Empty = no offer. The yearly price it gives, per currency:
STRIPE_FOUNDING_PROMO_ID = os.environ.get("STRIPE_FOUNDING_PROMO_ID", "")
FOUNDING_YEAR_CENTS = {"USD": 2299, "CAD": 2999}
FOUNDING_CACHE_SECONDS = 300   # how long we trust the "spots left" count from Stripe
# Visitor's country from their IP address: the header the CDN in front of the site adds
# (Cloudflare, free plan: CF-IPCountry), as Django names it. Canada sees CAD, everyone
# else USD. Without the header we fall back to the browser's language region.
GEOIP_COUNTRY_HEADER = os.environ.get("GEOIP_COUNTRY_HEADER", "HTTP_CF_IPCOUNTRY")
