"""Public pages, sitemap, robots.txt, health check and the SPA fallback."""
import pytest
from django.test import Client

from practice.skills import SKILLS
from seo.views import skill_path

pytestmark = pytest.mark.django_db


@pytest.fixture
def web():
    return Client()


def test_library_and_grade_pages(web):
    r = web.get("/free-math-worksheets/")
    assert r.status_code == 200 and b"Grade 8 math worksheets" in r.content
    r = web.get("/free-math-worksheets/kindergarten/")
    assert r.status_code == 200 and b"Count the pictures" in r.content
    assert web.get("/free-math-worksheets/grade-12/").status_code == 404


@pytest.mark.parametrize("skill", SKILLS, ids=lambda s: s.id)
def test_every_skill_has_a_page(web, skill):
    r = web.get(skill_path(skill))
    assert r.status_code == 200
    html = r.content.decode()
    assert skill.title in html and f"skill={skill.id}" in html
    assert 'rel="canonical"' in html


def test_skill_page_samples_and_no_answers(web):
    html = web.get("/free-math-worksheets/grade-6/powers-of-whole-numbers/").content.decode()
    assert "<sup>" in html          # 2^5 shown as a superscript
    assert "= ?" in html


def test_unknown_skill(web):
    assert web.get("/free-math-worksheets/grade-3/no-such-skill/").status_code == 404


def test_sitemap_and_robots(web, settings):
    xml = web.get("/sitemap.xml").content.decode()
    assert xml.count("<url>") == 4 + 9 + len(SKILLS)
    assert f"{settings.SITE_URL}/free-math-worksheets/" in xml
    robots = web.get("/robots.txt").content.decode()
    assert "Disallow: /api/" in robots and "Sitemap:" in robots


def test_health(web):
    assert web.get("/api/health").json() == {"ok": True, "version": "dev"}


def test_version_shows_the_deployed_commit(web, monkeypatch):
    monkeypatch.setenv("RENDER_GIT_COMMIT", "978f34d0123456789abcdef")
    assert web.get("/api/version").json() == {"version": "978f34d01234"}
    assert web.get("/api/health").json()["version"] == "978f34d01234"


def test_spa_fallback(web, settings, tmp_path):
    settings.FRONTEND_DIST = tmp_path
    assert web.get("/who").status_code == 404                      # not built
    (tmp_path / "index.html").write_text("<div id=app></div>")
    r = web.get("/parent/children/3")
    assert r.status_code == 200 and b"id=app" in r.content
    assert web.get("/api/nope").status_code == 404                 # API paths never fall through


def test_pages_use_the_app_stylesheet_from_vite_in_dev(web, settings):
    settings.DEBUG = True
    html = web.get("/free-math-worksheets/").content.decode()
    assert '<link rel="stylesheet" href="/src/styles/site-pages.css">' in html
    assert 'class="site-header"' in html and 'class="site-footer"' in html


def test_pages_use_the_built_stylesheet_in_production(web, settings, tmp_path):
    settings.DEBUG = False
    settings.FRONTEND_DIST = tmp_path
    (tmp_path / ".vite").mkdir()
    (tmp_path / ".vite" / "manifest.json").write_text(
        '{"src/styles/site-pages.css": {"file": "assets/site-pages-abc123.css"}}')
    html = web.get("/free-math-worksheets/grade-3/").content.decode()
    assert '<link rel="stylesheet" href="/assets/site-pages-abc123.css">' in html


def test_pages_still_render_without_a_build(web, settings, tmp_path):
    settings.DEBUG = False
    settings.FRONTEND_DIST = tmp_path
    r = web.get("/free-math-worksheets/")
    assert r.status_code == 200 and b'rel="stylesheet"' not in r.content


def test_public_pages_carry_the_new_name_and_logo(web):
    """Renamed from MathSprout (another app already had the name): new name (Prairie Sums), canola-flower logo and favicon."""
    html = web.get("/free-math-worksheets/").content.decode()
    assert "Prairie Sums" in html and 'href="/favicon.svg"' in html and 'src="/logo.svg"' in html
    assert "sprout" not in html.lower() and "🌱" not in html


def test_password_reset_email_uses_the_brand(client):
    from django.core import mail
    from accounts.models import User
    User.objects.create_user("p@example.com", "long-enough-pass")
    client.post("/api/auth/password-reset", {"email": "p@example.com"}, content_type="application/json")
    assert mail.outbox and mail.outbox[0].subject == "Reset your Prairie Sums password"


def test_app_manifest_is_served_with_its_own_type(settings):
    """The install shortcut needs the manifest served as application/manifest+json."""
    from whitenoise.media_types import MediaTypes
    types = MediaTypes(extra_types=settings.WHITENOISE_MIMETYPES)
    assert types.get_type("manifest.webmanifest") == "application/manifest+json"


def test_public_pages_link_the_app_manifest(client):
    html = client.get("/free-math-worksheets/").content.decode()
    assert 'rel="manifest" href="/manifest.webmanifest"' in html
    assert 'rel="apple-touch-icon" href="/apple-touch-icon.png"' in html
