"""{% vite_css %}: link the stylesheet the public pages share with the Vue app.

Development (DEBUG): the page is opened through the Vite dev server (:5173), which
proxies /free-math-worksheets/ to Django, so we link the source file and Vite
serves it, with live reload of style changes on refresh.
Production: Vite's build writes dist/.vite/manifest.json with the hashed file name;
WhiteNoise serves dist/ at the site root.
"""
import json
import logging

from django import template
from django.conf import settings
from django.utils.html import format_html

register = template.Library()
log = logging.getLogger(__name__)

ENTRY = "src/styles/site-pages.css"
_built: dict = {}


def _built_css():
    path = settings.FRONTEND_DIST / ".vite" / "manifest.json"
    try:
        mtime = path.stat().st_mtime
        if _built.get("mtime") != mtime:
            _built.update(mtime=mtime, file=json.loads(path.read_text())[ENTRY]["file"])
        return _built["file"]
    except (OSError, KeyError, ValueError):
        log.warning("No built %s in %s: run `npm run build` in frontend/", ENTRY, path)
        return None


@register.simple_tag
def vite_css():
    href = f"/{ENTRY}" if settings.DEBUG else _built_css()
    if not href:
        return ""
    if not href.startswith("/"):
        href = "/" + href
    return format_html('<link rel="stylesheet" href="{}">', href)
