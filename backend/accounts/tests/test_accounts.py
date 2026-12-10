"""Signup/login, the parent PIN lock, password reset and child profiles."""
import re

import pytest
from django.core import mail
from rest_framework.test import APIClient

from accounts.models import ChildProfile, User
from conftest import PASSWORD

pytestmark = pytest.mark.django_db

SIGNUP = {"email": "New@Example.com", "password": PASSWORD, "country": "CA", "consent": True}


# --- signup / login -----------------------------------------------------------

def test_signup_logs_in_and_lowercases_email(client):
    r = client.post("/api/auth/signup", SIGNUP, format="json")
    assert r.status_code == 201, r.content
    assert r.json()["email"] == "new@example.com"
    user = User.objects.get()
    assert user.country == "CA" and user.guardian_consent_at is not None
    assert client.get("/api/auth/me").json()["authenticated"] is True


def test_signup_without_country_is_canada(client):
    data = {k: v for k, v in SIGNUP.items() if k != "country"}
    assert client.post("/api/auth/signup", data, format="json").status_code == 201
    assert User.objects.get().country == "CA"


@pytest.mark.parametrize("change,field", [
    ({"consent": False}, "consent"),
    ({"consent": "yes"}, "consent"),
    ({"email": "not-an-email"}, "email"),
    ({"password": "12345678"}, "password"),
    ({"password": "short"}, "password"),
    ({"country": "FR"}, "country"),
])
def test_signup_validation(client, change, field):
    r = client.post("/api/auth/signup", {**SIGNUP, **change}, format="json")
    assert r.status_code == 400
    assert field in r.json()["fields"]
    assert not User.objects.exists()


def test_signup_duplicate_email_any_case(client, parent):
    r = client.post("/api/auth/signup", {**SIGNUP, "email": "PARENT@example.com"}, format="json")
    assert r.status_code == 400 and "email" in r.json()["fields"]


def test_login_logout(client, parent):
    bad = client.post("/api/auth/login", {"email": parent.email, "password": "nope"}, format="json")
    assert bad.status_code == 400
    ok = client.post("/api/auth/login", {"email": "PARENT@EXAMPLE.COM", "password": PASSWORD}, format="json")
    assert ok.status_code == 200 and ok.json()["parent_unlocked"] is True
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").json()["authenticated"] is False


def test_me_sets_csrf_cookie(client):
    r = client.get("/api/auth/me")
    assert "csrftoken" in r.cookies


def test_login_requires_csrf_token(parent):
    strict = APIClient(enforce_csrf_checks=True)
    r = strict.post("/api/auth/login", {"email": parent.email, "password": PASSWORD}, format="json")
    assert r.status_code == 403
    strict.get("/api/auth/me")
    token = strict.cookies["csrftoken"].value
    r = strict.post("/api/auth/login", {"email": parent.email, "password": PASSWORD},
                    format="json", HTTP_X_CSRFTOKEN=token)
    assert r.status_code == 200


def test_change_country(parent_client, parent):
    assert parent_client.patch("/api/auth/me", {"country": "CA"}, format="json").json()["country"] == "CA"
    assert parent_client.patch("/api/auth/me", {"country": "XX"}, format="json").status_code == 400


# --- password reset -----------------------------------------------------------

def test_password_reset_flow(client, parent):
    assert client.post("/api/auth/password-reset", {"email": "nobody@example.com"}, format="json").status_code == 200
    assert len(mail.outbox) == 0          # same answer, no email, for unknown addresses
    client.post("/api/auth/password-reset", {"email": parent.email}, format="json")
    assert len(mail.outbox) == 1
    uid, token = re.search(r"/reset/([^/]+)/(\S+)", mail.outbox[0].body).groups()

    weak = client.post("/api/auth/password-reset/confirm", {"uid": uid, "token": token, "password": "123"}, format="json")
    assert weak.status_code == 400
    new = "another-strong-pass-42"
    r = client.post("/api/auth/password-reset/confirm", {"uid": uid, "token": token, "password": new}, format="json")
    assert r.status_code == 200
    parent.refresh_from_db()
    assert parent.check_password(new)
    again = client.post("/api/auth/password-reset/confirm", {"uid": uid, "token": token, "password": "x-" + new}, format="json")
    assert again.status_code == 400        # tokens are single-use


def test_password_reset_bad_token(client, parent):
    r = client.post("/api/auth/password-reset/confirm", {"uid": "zz", "token": "nope", "password": "abc-def-ghi-1"}, format="json")
    assert r.status_code == 400


# --- parent PIN ---------------------------------------------------------------

def _set_pin(c, pin="2468"):
    return c.post("/api/auth/pin", {"pin": pin, "password": PASSWORD}, format="json")


def test_set_pin_needs_password_and_4_digits(parent_client, parent):
    assert parent_client.post("/api/auth/pin", {"pin": "1234", "password": "wrong"}, format="json").status_code == 400
    assert _set_pin(parent_client, "12a4").status_code == 400
    assert _set_pin(parent_client, "12345").status_code == 400
    r = _set_pin(parent_client)
    assert r.status_code == 200 and r.json()["has_pin"] is True
    parent.refresh_from_db()
    assert parent.parent_pin != "2468" and parent.check_pin("2468")   # stored hashed


def test_lock_blocks_parent_endpoints_until_pin(parent_client, child):
    _set_pin(parent_client)
    assert parent_client.post("/api/auth/lock").json()["parent_unlocked"] is False
    # still allowed while locked: listing children (for "Who's practicing?") and practising
    assert parent_client.get("/api/children").status_code == 200
    assert parent_client.post("/api/worksheets", {"skill_id": "g2.add.3digit", "child_id": child.id}, format="json").status_code == 201
    # parent-only
    locked = [
        parent_client.post("/api/children", {"display_name": "X", "grade": "1"}, format="json"),
        parent_client.patch(f"/api/children/{child.id}", {"grade": "3"}, format="json"),
        parent_client.delete(f"/api/children/{child.id}"),
        parent_client.patch("/api/auth/me", {"country": "CA"}, format="json"),
        parent_client.post("/api/auth/pin", {"pin": "0000", "password": PASSWORD}, format="json"),
    ]
    assert all(r.status_code == 403 for r in locked)
    assert locked[0].json()["detail"] == "parent_locked"

    assert parent_client.post("/api/auth/pin/verify", {"pin": "1111"}, format="json").status_code == 400
    r = parent_client.post("/api/auth/pin/verify", {"pin": "2468"}, format="json")
    assert r.status_code == 200 and r.json()["parent_unlocked"] is True
    assert parent_client.patch(f"/api/children/{child.id}", {"grade": "3"}, format="json").status_code == 200


def test_lock_without_pin_is_a_no_op(parent_client):
    assert parent_client.post("/api/auth/lock").json()["parent_unlocked"] is True


def test_pin_tries_are_limited(parent_client, settings):
    _set_pin(parent_client)
    parent_client.post("/api/auth/lock")
    for _ in range(settings.PIN_MAX_ATTEMPTS):
        assert parent_client.post("/api/auth/pin/verify", {"pin": "0000"}, format="json").status_code == 400
    r = parent_client.post("/api/auth/pin/verify", {"pin": "2468"}, format="json")
    assert r.status_code == 429      # even the right PIN waits out the lockout


def test_remove_pin(parent_client, parent):
    _set_pin(parent_client)
    r = parent_client.delete("/api/auth/pin", {"password": PASSWORD}, format="json")
    assert r.status_code == 200 and r.json()["has_pin"] is False


def test_login_unlocks(parent_client, parent):
    _set_pin(parent_client)
    parent_client.post("/api/auth/lock")
    again = APIClient()
    r = again.post("/api/auth/login", {"email": parent.email, "password": PASSWORD}, format="json")
    assert r.json()["parent_unlocked"] is True


# --- child profiles -----------------------------------------------------------

def test_child_crud(parent_client, parent):
    parent.plan = "premium"
    parent.save()
    r = parent_client.post("/api/children", {"display_name": "  Mia ", "grade": "K", "avatar": "🐼", "color": "grape"}, format="json")
    assert r.status_code == 201, r.content
    cid = r.json()["id"]
    assert r.json()["display_name"] == "Mia"
    assert [c["display_name"] for c in parent_client.get("/api/children").json()] == ["Mia"]
    r = parent_client.patch(f"/api/children/{cid}", {"grade": "1"}, format="json")
    assert r.json()["grade"] == "1"
    assert parent_client.delete(f"/api/children/{cid}").status_code == 204
    assert parent_client.get("/api/children").json() == []


@pytest.mark.parametrize("body", [
    {"display_name": "", "grade": "1"},
    {"display_name": "x" * 31, "grade": "1"},
    {"display_name": "Kim", "grade": "9"},
    {"display_name": "Kim", "grade": "1", "avatar": "💣"},
    {"display_name": "Kim", "grade": "1", "color": "black"},
])
def test_child_validation(parent_client, body):
    assert parent_client.post("/api/children", body, format="json").status_code == 400


@pytest.mark.parametrize("plan,allowed", [("free", 1), ("premium", 5)])
def test_child_limit(parent_client, parent, plan, allowed):
    parent.plan = plan
    parent.save()
    for i in range(allowed):
        assert parent_client.post("/api/children", {"display_name": f"Kid{chr(65 + i)}", "grade": "1"},
                                  format="json").status_code == 201
    r = parent_client.post("/api/children", {"display_name": "Onemore", "grade": "1"}, format="json")
    assert r.status_code == 403 and r.json()["code"] == "plan_limit"


def test_children_are_private(other_client, child):
    """A parent can never see or change another parent's child."""
    assert other_client.get("/api/children").json() == []
    assert other_client.patch(f"/api/children/{child.id}", {"grade": "5"}, format="json").status_code == 404
    assert other_client.delete(f"/api/children/{child.id}").status_code == 404
    assert other_client.get(f"/api/children/{child.id}/stats").status_code == 404
    assert ChildProfile.objects.filter(pk=child.pk, grade="2").exists()


def test_children_need_login(client):
    assert client.get("/api/children").status_code == 403


def test_deleting_child_deletes_worksheets(parent_client, child):
    parent_client.post("/api/worksheets", {"skill_id": "g2.add.3digit", "child_id": child.id}, format="json")
    assert child.worksheets.count() == 1
    parent_client.delete(f"/api/children/{child.id}")
    from practice.models import Worksheet
    assert not Worksheet.objects.exists()
