"""Local development settings (SQLite, DEBUG on)."""
from .base import *  # noqa: F401,F403
from .base import BASE_DIR, REST_FRAMEWORK

DEBUG = True
SECRET_KEY = "dev-only-insecure-key-change-me"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
CSRF_TRUSTED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# Browsable API is handy while developing.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
}

# Password-reset emails are printed in the runserver terminal.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
