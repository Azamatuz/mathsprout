"""Worksheets tied to a parent/child: privacy, answer keys and retry-missed."""
import pytest

from practice.models import Worksheet

pytestmark = pytest.mark.django_db

SKILL = "g3.mul.facts"


def make(c, **body):
    body.setdefault("skill_id", SKILL)
    r = c.post("/api/worksheets", body, format="json")
    assert r.status_code == 201, r.content
    return r.json()


def answers_for(ws_id, wrong=()):
    ws = Worksheet.objects.get(pk=ws_id)
    return ["999" if i in wrong else p.answer for i, p in enumerate(ws.problems())]


def submit(c, ws_id, answers):
    return c.post(f"/api/worksheets/{ws_id}/submit", {"answers": answers}, format="json")


def test_sheet_records_parent_and_child(parent_client, parent, child):
    data = make(parent_client, child_id=child.id)
    ws = Worksheet.objects.get(pk=data["id"])
    assert ws.owner == parent and ws.child == child
    assert data["child"] == {"id": child.id, "display_name": "Sam", "avatar": child.avatar}


def test_cannot_practise_as_someone_elses_child(parent_client, other_child):
    r = parent_client.post("/api/worksheets", {"skill_id": SKILL, "child_id": other_child.id}, format="json")
    assert r.status_code == 404
    assert parent_client.post("/api/worksheets", {"skill_id": SKILL, "child_id": "abc"}, format="json").status_code == 404


def test_anonymous_cannot_use_child_id(client, child):
    assert client.post("/api/worksheets", {"skill_id": SKILL, "child_id": child.id}, format="json").status_code == 403


def test_country_defaults_to_parent_setting(parent_client, parent):
    parent.country = "CA"
    parent.save()
    data = make(parent_client, skill_id="g2.money.coins.ca")
    assert Worksheet.objects.get(pk=data["id"]).country == "CA"


@pytest.mark.parametrize("path,method", [
    ("", "get"), ("/start", "post"), ("/print", "get"), ("/retry", "post"),
])
def test_owned_sheets_are_private(parent_client, other_client, client, child, path, method):
    data = make(parent_client, child_id=child.id)
    url = f"/api/worksheets/{data['id']}{path}"
    assert getattr(other_client, method)(url).status_code == 404
    assert getattr(client, method)(url).status_code == 404


def test_owned_sheet_submit_is_private(parent_client, other_client, child):
    data = make(parent_client, child_id=child.id)
    assert submit(other_client, data["id"], [""] * 12).status_code == 404
    assert submit(parent_client, data["id"], [""] * 12).status_code == 200


def test_answer_key_only_for_owner_with_parent_unlocked(parent_client, parent, child):
    parent.plan = "premium"
    parent.save()
    data = make(parent_client, mode="print")
    assert parent_client.get(f"/api/worksheets/{data['id']}/print?answer_key=1").status_code == 200
    parent_client.post("/api/auth/pin", {"pin": "1357", "password": "correct-horse-battery-9"}, format="json")
    parent_client.post("/api/auth/lock")
    assert parent_client.get(f"/api/worksheets/{data['id']}/print?answer_key=1").status_code == 403
    assert parent_client.get(f"/api/worksheets/{data['id']}/print").status_code == 200   # without key is fine


def test_retry_missed(parent_client, child):
    data = make(parent_client, child_id=child.id)
    results = submit(parent_client, data["id"], answers_for(data["id"], wrong={1, 4, 9})).json()
    assert results["missed"] == 3

    r = parent_client.post(f"/api/worksheets/{data['id']}/retry")
    assert r.status_code == 201
    retry = r.json()
    assert retry["is_retry"] and retry["num_problems"] == 3 and len(retry["problems"]) == 3
    assert [p["index"] for p in retry["problems"]] == [0, 1, 2]
    original = Worksheet.objects.get(pk=data["id"]).problems()
    assert [p["prompt"] for p in retry["problems"]] == [original[i].prompt for i in (1, 4, 9)]
    assert all("answer" not in p and "expected" not in p for p in retry["problems"])

    ws = Worksheet.objects.get(pk=retry["id"])
    assert ws.child == child and str(ws.retry_of_id) == data["id"]
    assert submit(parent_client, retry["id"], [""] * 12).status_code == 400   # wrong length
    second = submit(parent_client, retry["id"], answers_for(retry["id"], wrong={2})).json()
    assert second["score"] == {"correct": 2, "total": 3}

    # retrying the retry narrows to the base sheet's problem 9
    again = parent_client.post(f"/api/worksheets/{retry['id']}/retry").json()
    assert Worksheet.objects.get(pk=again["id"]).problem_indices == [9]
    assert again["problems"][0]["prompt"] == original[9].prompt


def test_retry_needs_submission_and_mistakes(parent_client):
    data = make(parent_client)
    assert parent_client.post(f"/api/worksheets/{data['id']}/retry").status_code == 400
    submit(parent_client, data["id"], answers_for(data["id"]))
    assert parent_client.post(f"/api/worksheets/{data['id']}/retry").status_code == 400
