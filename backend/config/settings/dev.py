"""Local development settings (SQLite, DEBUG on)."""
from .base import *  # noqa: F401,F403
from .base import BASE_DIR, REST_FRAMEWORK

DEBUG = True
SECRET_KEY = "dev-only-insecure-key-change-me"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
# 5173 is the usual Vite port; 5180 lets a second copy run next to the first one
CSRF_TRUSTED_ORIGINS = [f"http://{host}:{port}" for host in ("localhost", "127.0.0.1")
                        for port in (5173, 5174, 5180)]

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
