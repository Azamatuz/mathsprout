"""Receipt email for a printable bundle bought on its own. TEST-READY ONLY: nothing calls
this from a payment yet (no bundle checkout exists), and the preview command prints it
instead of sending it (python manage.py preview_bundle_receipt).

Rules this email keeps, and the tests check:
  * It goes to the parent's account email only. Children have no email address with us.
  * No child data: no nickname, grade, scores or answers. Only the bundle, the amount,
    the date and the link.
  * Plain text: no HTML, so no tracking pixel and no images. No marketing.
  * The link is the parent's ordinary "My printables" page, which needs their login.
    No file URL and no token in the link, so a forwarded email gives nothing away.
"""
from __future__ import annotations

from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone

from practice.bundles import Bundle

SYMBOL = {"CAD": "CA$", "USD": "US$"}


def money(cents: int, currency: str) -> str:
    return f"{SYMBOL.get(currency, currency + ' ')}{cents // 100}.{cents % 100:02d}"


def library_url() -> str:
    return f"{settings.FRONTEND_URL}/printables"


def bundle_receipt(user, bundle: Bundle, *, cents: int, currency: str, when=None) -> EmailMessage:
    name = settings.SITE_NAME
    when = when or timezone.now()
    body = (
        f"Hello,\n\n"
        f"Thank you for your purchase. Here is your receipt.\n\n"
        f"  {bundle.title}\n"
        f"  {len(bundle.sheets)} worksheets + a separate answer key\n"
        f"  Paid: {money(cents, currency)} (one time)\n"
        f"  Date: {when:%B} {when.day}, {when.year}\n\n"
        f"Your bundle is in \"My printables\", in the parent area. Print it as often as you\n"
        f"like, or save it as a PDF from the print dialog. Log in to open it:\n"
        f"{library_url()}\n\n"
        f"Questions or a refund? Reply to this email.\n\n"
        f"{name}\n"
    )
    return EmailMessage(subject=f"Your {name} receipt: {bundle.title}", body=body, to=[user.email],
                        reply_to=[settings.SUPPORT_EMAIL])
