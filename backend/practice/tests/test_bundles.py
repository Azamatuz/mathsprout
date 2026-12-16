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
    assert not listed["sk-grade-7"]["unlocked"]
    assert parent_client.get("/api/bundles/times-tables").status_code == 200
    r = parent_client.get("/api/bundles/sk-grade-7")
    assert r.status_code == 403 and r.json()["code"] == "plan_limit"
    assert parent_client.get("/api/bundles/sk-grade-7?answer_key=1").status_code == 403


def test_premium_and_teachers_get_every_bundle(parent_client, parent):
    premium(parent)
    for b in bundles.BUNDLES:
        assert parent_client.get(f"/api/bundles/{b.id}").status_code == 200
    teacher = APIClient()
    teacher.post("/api/auth/signup", {"email": "t@school.example", "password": PASSWORD, "country": "CA",
                                      "role": "teacher", "consent": True}, format="json")
    assert teacher.get("/api/bundles/sk-grade-7?answer_key=1").status_code == 200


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


def test_grade_7_pack_labels_every_sheet_with_a_saskatchewan_outcome(parent_client, parent):
    premium(parent)
    data = parent_client.get("/api/bundles/sk-grade-7").json()
    assert data["outcome_provinces"] == ["SK"]
    labels = [s["skill"]["outcomes"].get("SK") for s in data["sheets"]]
    assert all(labels), "every sheet of the Grade 7 pack has a Saskatchewan outcome code"
    assert {lab["strand"] for lab in labels} == {"Number", "Patterns and Relations",
                                                  "Shape and Space", "Statistics and Probability"}
    listed = {b["id"]: b for b in parent_client.get("/api/bundles").json()["bundles"]}
    assert listed["sk-grade-7"]["outcome_provinces"] == ["SK"]
    assert listed["times-tables"]["outcome_provinces"] == []
    assert "sk_aligned" not in listed["sk-grade-7"]


def test_grade_7_pack_keeps_its_id_and_has_a_province_neutral_title():
    from practice import bundles
    b = bundles.get_bundle("sk-grade-7")
    assert b is not None and b.title == "Grade 7 Pack"


def test_one_time_prices_are_hidden_until_sales_are_switched_on(parent_client, settings):
    listed = {b["id"]: b for b in parent_client.get("/api/bundles").json()["bundles"]}
    assert all(b["price"] is None for b in listed.values())
    settings.BUNDLE_SALES_ENABLED = True
    listed = {b["id"]: b for b in parent_client.get("/api/bundles").json()["bundles"]}
    assert listed["sk-grade-7"]["price"] is None            # the test parent is in the US: no USD price
    parent_client.patch("/api/auth/me", {"country": "CA"}, format="json")
    listed = {b["id"]: b for b in parent_client.get("/api/bundles").json()["bundles"]}
    assert listed["sk-grade-7"]["price"] == {"cents": 1499, "currency": "CAD"}
    assert listed["times-tables"]["price"] is None           # the free sample isn't sold
