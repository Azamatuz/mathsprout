"""Printable bundles: who can open them, answer keys apart, and they never change."""
import re

import pytest
from rest_framework.test import APIClient

from conftest import PASSWORD
from practice import bundles

pytestmark = pytest.mark.django_db


def premium(user):
    user.plan = "premium"
    user.save()


def test_visitors_cannot_see_bundles(client):
    assert client.get("/api/bundles").status_code == 401
    assert client.get("/api/bundles/times-tables").status_code == 401


def test_free_family_gets_the_sample_only(parent_client):
    listed = {b["id"]: b for b in parent_client.get("/api/bundles").json()["bundles"]}
    assert listed["times-tables"]["free"] and listed["times-tables"]["unlocked"]
    assert not listed["grade-7"]["unlocked"]
    assert parent_client.get("/api/bundles/times-tables").status_code == 200
    r = parent_client.get("/api/bundles/grade-7")
    assert r.status_code == 403 and r.json()["code"] == "plan_limit"
    assert parent_client.get("/api/bundles/grade-7?answer_key=1").status_code == 403


def test_premium_and_teachers_get_every_bundle(parent_client, parent):
    premium(parent)
    for b in bundles.BUNDLES:
        assert parent_client.get(f"/api/bundles/{b.id}").status_code == 200
    teacher = APIClient()
    teacher.post("/api/auth/signup", {"email": "t@school.example", "password": PASSWORD, "country": "CA",
                                      "role": "teacher", "consent": True}, format="json")
    assert teacher.get("/api/bundles/grade-7?answer_key=1").status_code == 200


def test_answer_key_only_when_asked(parent_client):
    sheets = parent_client.get("/api/bundles/times-tables").json()["sheets"]
    assert len(sheets) == 6 and all(s["answer_key"] is None for s in sheets)
    assert all("answer" not in p for s in sheets for p in s["problems"])
    keyed = parent_client.get("/api/bundles/times-tables?answer_key=1").json()["sheets"]
    assert all(len(s["answer_key"]) == 12 for s in keyed)


def test_locked_parent_area_hides_bundles(parent_client):
    """A child practising on the parent's device (PIN set, area locked) can't open answer keys."""
    parent_client.post("/api/auth/pin", {"pin": "2468", "password": PASSWORD}, format="json")
    parent_client.post("/api/auth/lock")
    r = parent_client.get("/api/bundles/times-tables?answer_key=1")
    assert r.status_code == 403 and r.json()["code"] == "parent_locked"


def test_bundles_print_the_same_every_time(parent_client):
    a = parent_client.get("/api/bundles/times-tables?answer_key=1").json()
    b = parent_client.get("/api/bundles/times-tables?answer_key=1").json()
    assert a == b
    seeds = [bundles.get_bundle("times-tables").seed(i) for i in range(6)]
    assert len(set(seeds)) == 6 and all(100000 <= s < 1000000 for s in seeds)


def test_unknown_bundle_404(parent_client):
    assert parent_client.get("/api/bundles/nope").status_code == 404


def test_bundles_use_real_skills_and_no_0x1x_flood():
    for b in bundles.BUNDLES:
        assert all(bundles.get_skill(s) for s in b.sheets), b.id
    keyed = bundles.sheets(bundles.get_bundle("times-tables"), answer_key=True)[:4]
    facts = [p["prompt"] for s in keyed for p in s["problems"]]
    pairs = [re.match(r"(\d+) × (\d+)", f).groups() for f in facts]
    easy = sum(1 for a, b in pairs if {"0", "1"} & {a, b})
    assert easy <= len(facts) // 4, facts
