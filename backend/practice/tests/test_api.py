"""API tests: catalog, the worksheet lifecycle (visitor demo sheets and saved
sheets), and that answers never leak before submit."""
import pytest

from practice import demo
from practice.models import Answer, Worksheet

pytestmark = pytest.mark.django_db

ANSWER_KEYS = {"answer", "answers", "expected", "answer_key"}
SKILL = "g2.add.2digit.regroup"


def create(c, **body):
    body.setdefault("skill_id", SKILL)
    return c.post("/api/worksheets", body, format="json")


def answers_for(ws_id, wrong=()):
    """Correct answers for a saved sheet or a demo token."""
    ws = demo.load(ws_id) or Worksheet.objects.get(pk=ws_id)
    return ["-1" if i in wrong else p.answer for i, p in enumerate(ws.problems())]


def all_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from all_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from all_keys(v)


# --- catalog ------------------------------------------------------------------

def test_skills_by_grade(client):
    (grade,) = client.get("/api/skills?grade=2&country=US").json()["grades"]
    ids = [s["id"] for st in grade["strands"] for s in st["skills"]]
    assert "g2.money.coins.us" in ids and "g2.money.coins.ca" not in ids


def test_skills_country_ca(client):
    (grade,) = client.get("/api/skills?grade=2&country=CA").json()["grades"]
    ids = [s["id"] for st in grade["strands"] for s in st["skills"]]
    assert "g2.money.coins.ca" in ids and "g2.money.coins.us" not in ids


def test_skills_all_grades(client):
    grades = client.get("/api/skills").json()["grades"]
    assert [g["grade"] for g in grades] == ["K", "1", "2", "3", "4", "5", "6", "7", "8"]
    assert all(g["available"] for g in grades)


def test_skills_bad_grade(client):
    assert client.get("/api/skills?grade=13").status_code == 400


# --- visitors: demo sheets are never stored -----------------------------------

def test_demo_sheet_is_not_stored(client):
    r = create(client)
    assert r.status_code == 201
    data = r.json()
    assert data["demo"] is True and len(data["problems"]) == 12
    assert not ANSWER_KEYS & set(all_keys(data)), "answers must not be sent before submit"
    assert Worksheet.objects.count() == 0


def test_demo_full_loop(client):
    data = create(client).json()
    assert client.post(f"/api/worksheets/{data['id']}/start").status_code == 200
    assert client.get(f"/api/worksheets/{data['id']}").json()["problems"] == data["problems"]
    r = client.post(f"/api/worksheets/{data['id']}/submit",
                    {"answers": answers_for(data["id"], wrong={0})}, format="json").json()
    assert r["score"] == {"correct": 11, "total": 12} and r["missed"] == 1
    assert r["results"][0]["expected"] and not r["results"][0]["correct"]
    assert Worksheet.objects.count() == 0 and Answer.objects.count() == 0


def test_demo_token_cannot_be_forged(client):
    data = create(client).json()
    tampered = data["id"][:-3] + ("aaa" if not data["id"].endswith("aaa") else "bbb")
    assert client.get(f"/api/worksheets/{tampered}").status_code == 404
    assert client.get("/api/worksheets/not-a-token").status_code == 404


def test_demo_retry(client):
    data = create(client).json()
    r = client.post(f"/api/worksheets/{data['id']}/retry", {"missed": [1, 4]}, format="json")
    assert r.status_code == 201
    retry = r.json()
    assert retry["is_retry"] and [p["prompt"] for p in retry["problems"]] == \
        [data["problems"][1]["prompt"], data["problems"][4]["prompt"]]
    assert client.post(f"/api/worksheets/{data['id']}/retry", {"missed": [99]}, format="json").status_code == 400


def test_demo_retry_keeps_the_old_generator_version(client):
    """A demo sheet made before a generator change retries the problems it showed."""
    token = demo.make_token(skill_id="g3.mul.facts", seed=123456, country="US", version=1)
    old = client.get(f"/api/worksheets/{token}").json()["problems"]
    retry = client.post(f"/api/worksheets/{token}/retry", {"missed": [0, 2]}, format="json").json()
    assert [p["prompt"] for p in retry["problems"]] == [old[0]["prompt"], old[2]["prompt"]]
    assert old[0]["prompt"] == "5 × 8 = ?"   # the version-1 sheet, not today's


def test_demo_print_has_no_answer_key(client):
    data = create(client, mode="print").json()
    assert client.get(f"/api/worksheets/{data['id']}/print").json()["answer_key"] is None
    assert client.get(f"/api/worksheets/{data['id']}/print?answer_key=1").status_code == 403


def test_visitor_print_counts_limited(client):
    assert create(client, mode="print", num_problems=20).status_code == 403
    assert create(client, mode="print", num_problems=12).status_code == 201


# --- validation ---------------------------------------------------------------

def test_create_validation(client):
    assert create(client, skill_id="nope").status_code == 400
    assert create(client, mode="hack").status_code == 400
    assert create(client, skill_id="g2.money.coins.ca", country="US").status_code == 400
    assert create(client, skill_id="g2.money.coins.ca", country="CA").status_code == 201
    assert len(create(client, num_problems=30).json()["problems"]) == 12   # practice is always 12


@pytest.mark.parametrize("body", [{}, {"answers": "85"}, {"answers": [""] * 11}, {"answers": [{"x": 1}] * 12}])
def test_submit_validation(client, body):
    data = create(client).json()
    assert client.post(f"/api/worksheets/{data['id']}/submit", body, format="json").status_code == 400


def test_unknown_worksheet_404(client):
    assert client.get("/api/worksheets/00000000-0000-0000-0000-000000000000").status_code == 404


# --- saved sheets (logged-in parent) -----------------------------------------

def test_saved_full_loop(parent_client, child):
    data = create(parent_client, child_id=child.id).json()
    assert data["demo"] is False
    assert not ANSWER_KEYS & set(all_keys(parent_client.get(f"/api/worksheets/{data['id']}").json()))
    parent_client.post(f"/api/worksheets/{data['id']}/start")
    r = parent_client.post(f"/api/worksheets/{data['id']}/submit",
                           {"answers": answers_for(data["id"], wrong={2})}, format="json")
    assert r.status_code == 200 and r.json()["score"] == {"correct": 11, "total": 12}
    ws = Worksheet.objects.get(pk=data["id"])
    assert ws.submitted_at and ws.answers.count() == 12
    after = parent_client.get(f"/api/worksheets/{data['id']}").json()
    assert after["submitted"] and after["details_expired"] is False and len(after["results"]) == 12


def test_saved_submit_only_once(parent_client):
    data = create(parent_client).json()
    url = f"/api/worksheets/{data['id']}/submit"
    assert parent_client.post(url, {"answers": [""] * 12}, format="json").status_code == 200
    assert parent_client.post(url, {"answers": [""] * 12}, format="json").status_code == 409


def test_nulls_count_as_skipped(parent_client):
    data = create(parent_client).json()
    r = parent_client.post(f"/api/worksheets/{data['id']}/submit", {"answers": [None] * 12}, format="json").json()
    assert r["score"]["correct"] == 0 and all(row["skipped"] for row in r["results"])


@pytest.mark.parametrize("paused,expected", [
    (0, 300), (60, 240), (299, 1), (300, 0), (10_000, 0),   # never below 0
    (-50, 300), ("60", 300), (True, 300), (None, 300),       # bad values count as no pause
])
def test_paused_time_is_not_counted(parent_client, child, paused, expected):
    from datetime import timedelta

    from django.utils import timezone

    from practice.models import Worksheet
    data = create(parent_client, child_id=child.id).json()
    parent_client.post(f"/api/worksheets/{data['id']}/start")
    Worksheet.objects.filter(pk=data["id"]).update(started_at=timezone.now() - timedelta(seconds=300))
    r = parent_client.post(f"/api/worksheets/{data['id']}/submit",
                           {"answers": answers_for(data["id"]), "paused_seconds": paused}, format="json")
    assert r.status_code == 200, r.content
    assert r.json()["duration_seconds"] in (expected, expected + 1)   # +1: the request itself takes time
    assert Worksheet.objects.get(pk=data["id"]).duration_seconds == r.json()["duration_seconds"]


def test_start_is_idempotent(parent_client):
    data = create(parent_client).json()
    first = parent_client.post(f"/api/worksheets/{data['id']}/start").json()["started_at"]
    assert parent_client.post(f"/api/worksheets/{data['id']}/start").json()["started_at"] == first


def test_results_after_details_expire(parent_client):
    data = create(parent_client).json()
    parent_client.post(f"/api/worksheets/{data['id']}/submit", {"answers": answers_for(data["id"])}, format="json")
    Answer.objects.all().delete()   # what purge_old_data does after 90 days
    r = parent_client.get(f"/api/worksheets/{data['id']}").json()
    assert r["details_expired"] is True and r["score"] == {"correct": 12, "total": 12}
