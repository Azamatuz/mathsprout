"""Rate limits and the daily data clean-up."""
from datetime import timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from practice.models import Answer, Worksheet
from practice.throttles import AuthThrottle, DemoThrottle, WorksheetThrottle

pytestmark = pytest.mark.django_db


@pytest.fixture
def tight(monkeypatch):
    rates = {"demo": "3/hour", "worksheets": "3/hour", "auth": "3/hour"}
    for cls in (DemoThrottle, WorksheetThrottle, AuthThrottle):
        monkeypatch.setattr(cls, "THROTTLE_RATES", rates)


def test_visitor_demo_sheets_are_rate_limited(client, tight):
    for _ in range(3):
        assert client.post("/api/worksheets", {"skill_id": "g3.mul.facts"}, format="json").status_code == 201
    assert client.post("/api/worksheets", {"skill_id": "g3.mul.facts"}, format="json").status_code == 429


def test_accounts_are_rate_limited_per_account(parent_client, other_client, tight):
    for _ in range(3):
        parent_client.post("/api/worksheets", {"skill_id": "g3.mul.facts"}, format="json")
    assert parent_client.post("/api/worksheets", {"skill_id": "g3.mul.facts"}, format="json").status_code == 429
    assert other_client.post("/api/worksheets", {"skill_id": "g3.mul.facts"}, format="json").status_code == 201


def test_login_is_rate_limited(client, parent, tight):
    for _ in range(3):
        client.post("/api/auth/login", {"email": parent.email, "password": "wrong"}, format="json")
    assert client.post("/api/auth/login", {"email": parent.email, "password": "wrong"}, format="json").status_code == 429


def _sheet(parent, days_ago, submitted=True, mode="practice"):
    when = timezone.now() - timedelta(days=days_ago)
    ws = Worksheet.objects.create(owner=parent, skill_id="g3.mul.facts", seed=1, mode=mode,
                                  submitted_at=when if submitted else None, score_correct=10, score_total=12)
    Worksheet.objects.filter(pk=ws.pk).update(created_at=when)
    if submitted:
        Answer.objects.create(worksheet=ws, index=0, given="1", expected="1", is_correct=True)
    return ws


def test_purge_old_data(parent, settings):
    recent = _sheet(parent, 5)
    old = _sheet(parent, settings.ANSWER_RETENTION_DAYS + 1)
    abandoned = _sheet(parent, settings.UNFINISHED_RETENTION_DAYS + 1, submitted=False)
    fresh_unfinished = _sheet(parent, 1, submitted=False)
    old_print = _sheet(parent, settings.PRINT_RETENTION_DAYS + 1, submitted=False, mode="print")

    call_command("purge_old_data")

    assert recent.answers.count() == 1
    old.refresh_from_db()                         # the sheet (score, time) stays for stats
    assert old.answers.count() == 0 and old.score_correct == 10
    assert not Worksheet.objects.filter(pk__in=[abandoned.pk, old_print.pk]).exists()
    assert Worksheet.objects.filter(pk=fresh_unfinished.pk).exists()
