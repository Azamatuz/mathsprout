"""Shared pytest fixtures: parents, children and logged-in API clients."""
import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

PASSWORD = "correct-horse-battery-9"


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()   # PIN lockout counters live in the cache
    yield
    cache.clear()


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def parent(db, django_user_model):
    return django_user_model.objects.create_user(email="parent@example.com", password=PASSWORD)


@pytest.fixture
def other_parent(db, django_user_model):
    return django_user_model.objects.create_user(email="other@example.com", password=PASSWORD)


@pytest.fixture
def child(parent):
    return parent.children.create(display_name="Sam", grade="2")


@pytest.fixture
def other_child(other_parent):
    return other_parent.children.create(display_name="Alex", grade="3")


def _login(user):
    c = APIClient()
    r = c.post("/api/auth/login", {"email": user.email, "password": PASSWORD}, format="json")
    assert r.status_code == 200, r.content
    return c


@pytest.fixture
def parent_client(parent):
    return _login(parent)


@pytest.fixture
def other_client(other_parent):
    return _login(other_parent)
