"""GET /api/children/{id}/stats"""
from datetime import datetime, timedelta, timezone as dt_timezone

import pytest

from practice.models import Answer, Worksheet
from stats.views import stars_for

pytestmark = pytest.mark.django_db

NOW = datetime(2026, 11, 28, 15, 0, tzinfo=dt_timezone.utc)


@pytest.fixture(autouse=True)
def frozen_now(monkeypatch):
    monkeypatch.setattr("django.utils.timezone.now", lambda: NOW)


@pytest.fixture(autouse=True)
def premium(parent):
    """Most tests look at full history; test_free_plan_sees_7_days covers the free plan."""
    parent.plan = "premium"
    parent.save()


def sheet(child, skill_id, correct, total=12, days_ago=0, seconds=120, retry=False, skipped=0):
    ws = Worksheet.objects.create(
        owner=child.parent, child=child, skill_id=skill_id, seed=1, num_problems=12,
        problem_indices=list(range(total)) if retry else None,
        submitted_at=NOW - timedelta(days=days_ago), duration_seconds=seconds,
        score_correct=correct, score_total=total,
    )
    for i in range(skipped):
        Answer.objects.create(worksheet=ws, index=i, given="", expected="1", is_correct=False, skipped=True)
    return ws


def get(c, child, **params):
    q = "&".join(f"{k}={v}" for k, v in params.items())
    r = c.get(f"/api/children/{child.id}/stats?{q}")
    assert r.status_code == 200, r.content
    return r.json()


def test_empty(parent_client, child):
    data = get(parent_client, child)
    assert data["totals"] == {"worksheets": 0, "problems": 0, "correct": 0, "skipped": 0,
                              "accuracy": None, "minutes": 0}
    assert data["streak"] == 0 and data["per_skill"] == [] and data["recent"] == []
    assert len(data["daily"]) == 14 and data["daily"][-1]["date"] == "2026-11-28"


def test_totals_and_range(parent_client, child):
    sheet(child, "g2.add.3digit", 12, seconds=90, skipped=0)
    sheet(child, "g2.add.3digit", 9, days_ago=2, seconds=150, skipped=2)
    sheet(child, "g2.time.5min", 6, days_ago=20, seconds=600)
    Worksheet.objects.create(owner=child.parent, child=child, skill_id="g2.add.3digit", seed=2)  # not submitted

    week = get(parent_client, child, range="7d")
    assert week["totals"] == {"worksheets": 2, "problems": 24, "correct": 21, "skipped": 2,
                              "accuracy": 88, "minutes": 4}
    month = get(parent_client, child, range="30d")
    assert month["totals"]["worksheets"] == 3 and month["totals"]["minutes"] == 14
    assert get(parent_client, child, range="all")["totals"]["worksheets"] == 3


def test_per_skill(parent_client, child):
    sheet(child, "g2.add.3digit", 10, seconds=200, days_ago=1)
    sheet(child, "g2.add.3digit", 12, seconds=150)
    sheet(child, "g2.add.3digit", 3, total=3, seconds=20, retry=True)   # retries don't count for best time/stars
    sheet(child, "g2.time.5min", 5, days_ago=3)
    rows = {r["skill_id"]: r for r in get(parent_client, child)["per_skill"]}
    add = rows["g2.add.3digit"]
    assert add["worksheets"] == 3 and add["problems"] == 27 and add["correct"] == 25
    assert add["accuracy"] == 93 and add["best_time_seconds"] == 150 and add["best_stars"] == 3
    assert add["title"] == "Add 3-digit numbers" and add["grade"] == "2"
    assert rows["g2.time.5min"]["best_stars"] == 0
    assert list(rows) == ["g2.add.3digit", "g2.time.5min"]     # most recent first


def test_daily_series_and_recent(parent_client, child):
    sheet(child, "g2.add.3digit", 12)
    sheet(child, "g2.add.3digit", 6, days_ago=1)
    sheet(child, "g2.add.3digit", 6, days_ago=1)
    sheet(child, "g2.add.3digit", 6, days_ago=40)       # outside the chart
    data = get(parent_client, child, range="all")
    by_date = {d["date"]: d for d in data["daily"]}
    assert by_date["2026-11-28"]["worksheets"] == 1
    assert by_date["2026-11-27"] == {"date": "2026-11-27", "worksheets": 2, "problems": 24, "correct": 12}
    assert sum(d["worksheets"] for d in data["daily"]) == 3
    assert [r["correct"] for r in data["recent"]] == [12, 6, 6, 6]


@pytest.mark.parametrize("days,expected", [
    ([0, 1, 2], 3),        # today and the two days before
    ([1, 2], 2),           # nothing yet today: streak still counts up to yesterday
    ([0, 2, 3], 1),        # gap yesterday
    ([2, 3], 0),           # gap yesterday and today
    ([], 0),
])
def test_streak(parent_client, child, days, expected):
    for d in days:
        sheet(child, "g2.add.3digit", 10, days_ago=d)
    assert get(parent_client, child)["streak"] == expected


def test_days_follow_the_family_time_zone(parent_client, child):
    # 02:00 UTC on Nov 28 is still Nov 27 in Toronto.
    Worksheet.objects.create(owner=child.parent, child=child, skill_id="g2.add.3digit", seed=1,
                             submitted_at=datetime(2026, 11, 28, 2, 0, tzinfo=dt_timezone.utc),
                             duration_seconds=60, score_correct=12, score_total=12)
    utc = {d["date"]: d["worksheets"] for d in get(parent_client, child)["daily"]}
    toronto = {d["date"]: d["worksheets"] for d in get(parent_client, child, tz="America/Toronto")["daily"]}
    assert utc["2026-11-28"] == 1 and toronto["2026-11-27"] == 1


def test_bad_params(parent_client, child):
    assert parent_client.get(f"/api/children/{child.id}/stats?range=1y").status_code == 400
    assert parent_client.get(f"/api/children/{child.id}/stats?tz=Mars/Base").status_code == 400


def test_other_parents_cannot_read_stats(other_client, client, child):
    assert other_client.get(f"/api/children/{child.id}/stats").status_code == 404
    assert client.get(f"/api/children/{child.id}/stats").status_code == 403


def test_stats_allowed_while_locked(parent_client, child):
    parent_client.post("/api/auth/pin", {"pin": "1357", "password": "correct-horse-battery-9"}, format="json")
    parent_client.post("/api/auth/lock")
    assert parent_client.get(f"/api/children/{child.id}/stats").status_code == 200


@pytest.mark.parametrize("c,t,stars", [(12, 12, 3), (10, 12, 2), (6, 12, 1), (5, 12, 0), (0, 0, 0)])
def test_stars_for(c, t, stars):
    assert stars_for(c, t) == stars


def test_free_plan_sees_7_days(parent_client, parent, child):
    parent.plan = "free"
    parent.save()
    sheet(child, "g2.add.3digit", 12, days_ago=1)
    sheet(child, "g2.add.3digit", 12, days_ago=20)
    data = get(parent_client, child, range="all")
    assert data["limited"] is True and data["stats_days"] == 7
    assert data["totals"]["worksheets"] == 1 and len(data["daily"]) == 7
    assert child.worksheets.count() == 2     # older data is kept, just not shown
