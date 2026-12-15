"""Free / Premium / Teacher limits, teacher accounts, privacy guards, deletion."""
import pytest
from rest_framework.test import APIClient

from accounts.models import User
from conftest import PASSWORD
from practice.models import Worksheet

pytestmark = pytest.mark.django_db


def make(c, **body):
    body.setdefault("skill_id", "g3.mul.facts")
    return c.post("/api/worksheets", body, format="json")


@pytest.fixture
def teacher_client(client):
    r = client.post("/api/auth/signup", {"email": "t@school.example", "password": PASSWORD, "country": "CA",
                                         "role": "teacher", "consent": True}, format="json")
    assert r.status_code == 201, r.content
    return client


# --- me payload ----------------------------------------------------------------

def test_me_reports_plan_and_limits(parent_client):
    me = parent_client.get("/api/auth/me").json()
    assert me["role"] == "parent" and me["plan"] == "free"
    assert me["limits"] == {"children": 1, "daily_worksheets": 1, "stats_days": 7,
                            "answer_keys": False, "print_counts": [12]}
    assert me["billing_enabled"] is True


# --- teachers ------------------------------------------------------------------

def test_teacher_signup(teacher_client):
    me = teacher_client.get("/api/auth/me").json()
    assert me["role"] == "teacher" and me["plan"] == "teacher"
    assert me["limits"]["answer_keys"] is True and me["limits"]["children"] == 0
    assert User.objects.get().guardian_consent_at is None


def test_teacher_signup_needs_no_student_data_promise(client):
    r = client.post("/api/auth/signup", {"email": "t@school.example", "password": PASSWORD,
                                         "role": "teacher", "consent": False}, format="json")
    assert r.status_code == 400 and "students" in r.json()["fields"]["consent"]


def test_teachers_cannot_store_student_profiles(teacher_client):
    r = teacher_client.post("/api/children", {"display_name": "Sam", "grade": "3"}, format="json")
    assert r.status_code == 400
    assert teacher_client.get("/api/children").json() == []


def test_teacher_gets_free_print_features(teacher_client):
    data = make(teacher_client, mode="print", num_problems=30).json()
    r = teacher_client.get(f"/api/worksheets/{data['id']}/print?answer_key=1")
    assert r.status_code == 200 and len(r.json()["answer_key"]) == 30


def test_teacher_cannot_subscribe(teacher_client, monkeypatch):
    assert teacher_client.post("/api/billing/checkout", {"interval": "month"}, format="json").status_code == 400


def test_bad_role(client):
    r = client.post("/api/auth/signup", {"email": "x@example.com", "password": PASSWORD, "role": "admin",
                                         "consent": True}, format="json")
    assert r.status_code == 400 and "role" in r.json()["fields"]


# --- free vs premium parents ------------------------------------------------------

def test_free_parent_print_limits(parent_client):
    assert make(parent_client, mode="print", num_problems=20).json()["code"] == "plan_limit"
    data = make(parent_client, mode="print").json()
    r = parent_client.get(f"/api/worksheets/{data['id']}/print?answer_key=1")
    assert r.status_code == 403 and r.json()["code"] == "plan_limit"
    assert parent_client.get(f"/api/worksheets/{data['id']}/print").status_code == 200


def test_premium_parent_print(parent_client, parent):
    parent.plan = "premium"
    parent.save()
    data = make(parent_client, mode="print", num_problems=20).json()
    assert len(parent_client.get(f"/api/worksheets/{data['id']}/print?answer_key=1").json()["answer_key"]) == 20


def test_free_daily_limit_one_sheet(parent_client, child):
    assert make(parent_client, child_id=child.id).status_code == 201
    r = make(parent_client, child_id=child.id)
    assert r.status_code == 403 and r.json()["code"] == "daily_limit"
    assert "24 hours" in r.json()["error"]      # no upsell in the API text
    # no way around it: printables and sheets without a child count too
    assert make(parent_client, mode="print").status_code == 403
    assert make(parent_client).status_code == 403


def test_free_limit_comes_from_settings(parent_client, settings):
    settings.PLAN_LIMITS = {**settings.PLAN_LIMITS, "free": {**settings.PLAN_LIMITS["free"], "daily_worksheets": 2}}
    assert make(parent_client).status_code == 201
    assert make(parent_client, mode="print").status_code == 201
    assert make(parent_client).status_code == 403


def test_teachers_have_no_daily_limit(teacher_client):
    for _ in range(4):
        assert make(teacher_client, mode="print").status_code == 201


def test_visitor_samples_are_capped_per_day(client, settings):
    settings.VISITOR_SAMPLES_PER_DAY = 1
    first = make(client).json()
    r = make(client)
    assert r.status_code == 403 and r.json()["code"] == "sample_limit"
    # retrying the missed problems of today's sample still works
    assert client.post(f"/api/worksheets/{first['id']}/retry", {"missed": [0]}, format="json").status_code == 201


def test_visitor_cap_zero_means_no_cap(client, settings):
    settings.VISITOR_SAMPLES_PER_DAY = 0
    for _ in range(3):
        assert make(client).status_code == 201


def test_retries_do_not_count_towards_daily_limit(parent_client, child):
    first = make(parent_client, child_id=child.id).json()
    parent_client.post(f"/api/worksheets/{first['id']}/submit", {"answers": [""] * 12}, format="json")
    assert make(parent_client, child_id=child.id).status_code == 403   # today's sheet is used
    assert parent_client.post(f"/api/worksheets/{first['id']}/retry").status_code == 201


def test_old_sheets_free_up_the_daily_limit(parent_client, child):
    make(parent_client, child_id=child.id)
    from datetime import timedelta
    from django.utils import timezone
    Worksheet.objects.update(created_at=timezone.now() - timedelta(hours=25))
    assert make(parent_client, child_id=child.id).status_code == 201


def test_premium_has_no_daily_limit(parent_client, parent, child):
    parent.plan = "premium"
    parent.save()
    for _ in range(8):
        assert make(parent_client, child_id=child.id).status_code == 201


# --- nicknames only -------------------------------------------------------------

@pytest.mark.parametrize("name", ["sam@example.com", "Sam 5551234", "Sam Lee Smith"])
def test_nickname_guard(parent_client, name):
    r = parent_client.post("/api/children", {"display_name": name, "grade": "2"}, format="json")
    assert r.status_code == 400 and "display_name" in r.json()["fields"]


@pytest.mark.parametrize("name", ["Sam", "Mary Kate", "  Zoë  "])
def test_nickname_ok(parent_client, name):
    assert parent_client.post("/api/children", {"display_name": name, "grade": "2"}, format="json").status_code == 201


# --- account deletion -----------------------------------------------------------

def test_delete_account_removes_everything(parent_client, parent, child):
    make(parent_client, child_id=child.id)
    assert parent_client.delete("/api/auth/me", {"password": "nope"}, format="json").status_code == 400
    assert parent_client.delete("/api/auth/me", {"password": PASSWORD}, format="json").status_code == 204
    assert not User.objects.exists() and not Worksheet.objects.exists()
    assert parent_client.get("/api/auth/me").json()["authenticated"] is False


def test_delete_account_cancels_subscription(parent_client, parent, monkeypatch):
    cancelled = []
    monkeypatch.setattr("billing.stripe_api.cancel_subscription", cancelled.append)
    parent.plan, parent.stripe_subscription_id, parent.subscription_status = "premium", "sub_1", "active"
    parent.save()
    assert parent_client.delete("/api/auth/me", {"password": PASSWORD}, format="json").status_code == 204
    assert cancelled == ["sub_1"]


def test_delete_account_keeps_data_if_stripe_fails(parent_client, parent, monkeypatch):
    def boom(_):
        raise RuntimeError("stripe down")
    monkeypatch.setattr("billing.stripe_api.cancel_subscription", boom)
    parent.stripe_subscription_id, parent.subscription_status = "sub_1", "active"
    parent.save()
    assert parent_client.delete("/api/auth/me", {"password": PASSWORD}, format="json").status_code == 502
    assert User.objects.filter(pk=parent.pk).exists()


def test_delete_needs_parent_unlocked(parent_client):
    parent_client.post("/api/auth/pin", {"pin": "1357", "password": PASSWORD}, format="json")
    parent_client.post("/api/auth/lock")
    assert parent_client.delete("/api/auth/me", {"password": PASSWORD}, format="json").status_code == 403


def test_anonymous_delete(client):
    assert APIClient().delete("/api/auth/me", {"password": "x"}, format="json").status_code == 403


def test_free_limit_zero_means_no_limit(parent_client, settings):
    settings.PLAN_LIMITS = {**settings.PLAN_LIMITS, "free": {**settings.PLAN_LIMITS["free"], "daily_worksheets": None}}
    for _ in range(3):
        assert make(parent_client).status_code == 201


def test_visitor_cap_never_caps_the_hosts_own_proxy(settings):
    """If NUM_PROXIES is wrong, every visitor shows up as the proxy's private address:
    capping that would cap the whole site, so private addresses aren't capped."""
    settings.VISITOR_SAMPLES_PER_DAY = 1
    proxy = APIClient(REMOTE_ADDR="10.0.0.5")
    for _ in range(3):
        assert make(proxy).status_code == 201
