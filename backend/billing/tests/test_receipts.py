"""Bundle receipt email: parent only, no child data, no tracking, link needs a login."""
import re
from datetime import datetime, timezone

import pytest
from django.core import mail
from django.core.management import call_command

from accounts.models import ChildProfile
from billing.receipts import bundle_receipt, money
from practice.bundles import get_bundle

pytestmark = pytest.mark.django_db


def test_money():
    assert money(1499, "CAD") == "CA$14.99" and money(999, "USD") == "US$9.99"


def test_receipt_content(parent, settings):
    ChildProfile.objects.create(parent=parent, display_name="Robin", grade="7")
    msg = bundle_receipt(parent, get_bundle("sk-grade-7"), cents=1499, currency="CAD",
                         when=datetime(2026, 12, 15, tzinfo=timezone.utc))
    body = msg.body
    assert msg.to == [parent.email] and msg.reply_to == [settings.SUPPORT_EMAIL]
    assert msg.subject == "Your Prairie Sums receipt: Saskatchewan Grade 7 Pack"
    assert "CA$14.99 (one time)" in body and "December 15, 2026" in body and "9 worksheets" in body
    # no child data, no HTML (so no tracking pixel), one link: the login-protected library
    assert "Robin" not in body and "Grade 7" not in body.replace("Saskatchewan Grade 7 Pack", "")
    assert msg.content_subtype == "plain" and "<" not in body
    assert re.findall(r"https?://\S+", body) == [f"{settings.FRONTEND_URL}/printables"]


def test_preview_command_never_sends(parent, capsys):
    call_command("preview_bundle_receipt", parent.email, "sk-grade-7")
    out = capsys.readouterr().out
    assert "Subject: Your Prairie Sums receipt" in out and "preview only: not sent" in out
    assert mail.outbox == []
