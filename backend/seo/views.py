"""Public pages search engines can read, plus a few site-level files.

/free-math-worksheets/                       all grades
/free-math-worksheets/grade-3/               one grade, skills by strand
/free-math-worksheets/grade-3/<skill-slug>/  one skill: sample problems + "print free"
/sitemap.xml, /robots.txt, /api/health
Everything else that isn't the API or admin is the Vue app (spa_index).

Plain Django templates (no JavaScript needed), because single-page apps are
hard for search engines to read and these pages are the main way new
families and teachers will find the site.
"""
import html
import os
import re
from functools import lru_cache

from django.conf import settings
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils.text import slugify

from practice.skills import COUNTRIES, GRADES, SKILLS
from practice.worksheets import build_problems

GRADE_SLUGS = {g: ("kindergarten" if g == "K" else f"grade-{g}") for g in GRADES}
SLUG_GRADES = {v: k for k, v in GRADE_SLUGS.items()}
GRADE_NAMES = {g: ("Kindergarten" if g == "K" else f"Grade {g}") for g in GRADES}
# Problem kinds whose prompt reads well as plain text (others are drawings).
TEXT_KINDS = {"arith", "missing", "compare", "sequence", "round", "expr", "divrem", "frac_missing",
              "evaluate", "equation", "exp_rule", "sqrt", "sci_exp", "ratio", "percent",
              "percent_change", "gcf", "lcm", "slope", "choose"}
SAMPLE_SEED = 2026
SAMPLE_COUNT = 6


def skill_slug(skill) -> str:
    slug = slugify(skill.title)
    if tuple(skill.countries) != COUNTRIES:
        slug += "-canada" if "CA" in skill.countries else "-us"
    return slug


SKILL_BY_SLUG = {(GRADE_SLUGS[s.grade], skill_slug(s)): s for s in SKILLS}
assert len(SKILL_BY_SLUG) == len(SKILLS), "two skills in one grade share a URL"


def skill_path(skill) -> str:
    return f"/free-math-worksheets/{GRADE_SLUGS[skill.grade]}/{skill_slug(skill)}/"


def _prompt_html(text: str) -> str:
    """Escape, then show exponents as superscripts: 2^5 -> 2<sup>5</sup>."""
    return re.sub(r"\^([−-]?\d+|\?)", r"<sup>\1</sup>", html.escape(text))


@lru_cache(maxsize=None)
def _samples(skill_id: str) -> list[str]:
    skill = next(s for s in SKILLS if s.id == skill_id)
    problems = build_problems(skill, SAMPLE_SEED, SAMPLE_COUNT)
    if not all(p.parts and p.parts.get("kind") in TEXT_KINDS for p in problems):
        return []
    return [_prompt_html(p.prompt) for p in problems]


def _grades():
    out = []
    for g in GRADES:
        strands: dict[str, list] = {}
        for s in SKILLS:
            if s.grade == g:
                strands.setdefault(s.strand, []).append({"title": s.title, "url": skill_path(s),
                                                         "description": s.description})
        out.append({"grade": g, "name": GRADE_NAMES[g], "url": f"/free-math-worksheets/{GRADE_SLUGS[g]}/",
                    "strands": strands})
    return out


def _ctx(**extra):
    return {"site_name": settings.SITE_NAME, "site_url": settings.SITE_URL, **extra}


def library(request):
    return render(request, "seo/library.html", _ctx(grades=_grades(), canonical="/free-math-worksheets/"))


def grade_page(request, grade_slug):
    grade = SLUG_GRADES.get(grade_slug)
    if grade is None:
        raise Http404
    info = next(g for g in _grades() if g["grade"] == grade)
    return render(request, "seo/grade.html", _ctx(info=info, canonical=info["url"]))


def skill_page(request, grade_slug, skill_slug_):
    skill = SKILL_BY_SLUG.get((grade_slug, skill_slug_))
    if skill is None:
        raise Http404
    related = [{"title": s.title, "url": skill_path(s)} for s in SKILLS
               if s.grade == skill.grade and s.id != skill.id][:8]
    return render(request, "seo/skill.html", _ctx(
        skill=skill, grade_name=GRADE_NAMES[skill.grade], grade_url=f"/free-math-worksheets/{grade_slug}/",
        samples=_samples(skill.id), related=related, canonical=skill_path(skill),
        print_url=f"/print?grade={skill.grade}&skill={skill.id}",
        practice_url=f"/practice/{skill.grade}",
    ))


def sitemap(request):
    paths = ["/", "/pricing", "/teachers", "/free-math-worksheets/"]
    paths += [f"/free-math-worksheets/{GRADE_SLUGS[g]}/" for g in GRADES]
    paths += [skill_path(s) for s in SKILLS]
    body = "".join(f"<url><loc>{html.escape(settings.SITE_URL + p)}</loc></url>" for p in paths)
    xml = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>'
    return HttpResponse(xml, content_type="application/xml")


def robots(request):
    lines = ["User-agent: *", "Disallow: /api/", "Disallow: /admin/", "Disallow: /parent",
             "Disallow: /who", "Disallow: /pin", "Disallow: /worksheet/", "Disallow: /print/",
             f"Sitemap: {settings.SITE_URL}/sitemap.xml"]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain")


def _version() -> str:
    """The git commit this server was built from. Render sets RENDER_GIT_COMMIT on
    every deploy; GIT_COMMIT works elsewhere. "dev" when neither is set."""
    commit = os.environ.get("RENDER_GIT_COMMIT") or os.environ.get("GIT_COMMIT") or ""
    return commit[:12] or "dev"


def health(request):
    return JsonResponse({"ok": True, "version": _version()})


def version(request):
    """Which commit is live: compare with `git log` to prove a deploy went out."""
    return JsonResponse({"version": _version()})


def spa_index(request, path=""):
    """The built Vue app for every other URL (production; Vite serves it in dev)."""
    index = settings.FRONTEND_DIST / "index.html"
    if not index.exists():
        return HttpResponse("Frontend not built. Run `npm run build` in frontend/ "
                            "(or use the Vite dev server on port 5173).", status=404, content_type="text/plain")
    return HttpResponse(index.read_bytes(), content_type="text/html")
