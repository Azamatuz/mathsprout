"""Practice API.

Rules:
* Problem answers never leave the server before a worksheet is submitted,
  except as the answer key of a "print" sheet - only for the account that made
  it, with the parent area unlocked, on a plan that includes answer keys.
* A worksheet made by a logged-in parent/teacher belongs to that account:
  nobody else can see it (404).
* Visitors' sample sheets are never stored (see demo.py).
* Plan limits (settings.PLAN_LIMITS) are enforced here, not just in the UI.
"""
import uuid
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response

from accounts.models import ChildProfile
from accounts.permissions import parent_unlocked
from accounts.plans import limits
from billing.pricing import checkout_currency

from . import bundles, demo
from .checking import evaluate
from .models import Answer, Worksheet
from .skills import COUNTRIES, GRADES, get_skill, skills_for
from .throttles import DemoThrottle, VisitorDailySamples, WorksheetThrottle
from .worksheets import new_seed

MAX_ANSWER_LENGTH = 64


def _bad(message, code=status.HTTP_400_BAD_REQUEST, error_code=None):
    body = {"error": message}
    if error_code:
        body["code"] = error_code
    return Response(body, status=code)


def _data(request) -> dict:
    return request.data if isinstance(request.data, dict) else {}


def _country(value) -> str | None:
    value = (value or "").upper()
    return value if value in COUNTRIES else None


def get_worksheet(request, pk: str, for_update=False) -> Worksheet:
    """A saved sheet the requester owns, or a visitor's demo sheet; else 404."""
    try:
        uid = uuid.UUID(str(pk))
    except ValueError:
        ws = demo.load(str(pk))
        if ws is None:
            raise Http404
        return ws
    qs = Worksheet.objects.select_for_update() if for_update else Worksheet.objects
    ws = qs.filter(pk=uid).first()
    if ws is None or (ws.owner_id is not None and ws.owner_id != request.user.pk):
        raise Http404
    return ws


@api_view(["GET"])
def skill_list(request):
    """GET /api/skills?grade=3&country=CA -> skills grouped by grade and strand."""
    grade = request.query_params.get("grade")
    if grade is not None and grade.upper() not in GRADES:
        return _bad("Unknown grade.")
    grade = grade.upper() if grade else None
    country = _country(request.query_params.get("country"))

    grades = []
    for g in GRADES if grade is None else [grade]:
        strands: dict[str, list] = {}
        for skill in skills_for(g, country):
            strands.setdefault(skill.strand, []).append(skill.public_dict())
        grades.append({
            "grade": g,
            "available": bool(strands),
            "strands": [{"strand": name, "skills": items} for name, items in strands.items()],
        })
    return Response({"grades": grades})


def _worksheet_payload(ws: Worksheet, problems) -> dict:
    child = ws.child if ws.child_id else None
    return {
        "id": getattr(ws, "public_id", None) or str(ws.id),
        "demo": getattr(ws, "is_demo", False),
        "code": ws.code,
        "mode": ws.mode,
        "skill": ws.skill.public_dict(),
        "child": {"id": child.id, "display_name": child.display_name, "avatar": child.avatar} if child else None,
        "is_retry": ws.is_retry,
        "num_problems": len(problems),
        "created_at": ws.created_at,
        "started_at": ws.started_at or (ws.created_at if getattr(ws, "is_demo", False) else None),
        "submitted": ws.submitted_at is not None,
        "problems": [p.public_dict(i) for i, p in enumerate(problems)],
    }


def _check(ws: Worksheet, problems, given: list[str]) -> list[dict]:
    """Check every answer. Plain dicts so demo sheets need no database rows."""
    rows = []
    for i, (p, g) in enumerate(zip(problems, given)):
        r = evaluate(g, p.answer, p.answer_type, require_simplest=ws.skill.require_simplest)
        rows.append({"index": i, "given": g.strip(), "correct": r.correct, "skipped": r.skipped,
                     "feedback": r.feedback})
    return rows


def _results_payload(ws: Worksheet, problems, checked: list[dict] | None, duration: int | None) -> dict:
    """checked=None means the per-question details were deleted (retention)."""
    by_index = {r["index"]: r for r in (checked or [])}
    results = []
    for i, p in enumerate(problems):
        r = by_index.get(i)
        results.append({
            **p.public_dict(i),
            "given": r["given"] if r else "",
            "correct": r["correct"] if r else None,
            "skipped": r["skipped"] if r else None,
            "expected": p.answer,
            "feedback": r["feedback"] if r else None,
        })
    correct = sum(1 for r in results if r["correct"])
    return {
        "score": {"correct": ws.score_correct if checked is None else correct,
                  "total": ws.score_total if checked is None else len(problems)},
        "duration_seconds": duration,
        "submitted_at": ws.submitted_at,
        "details_expired": checked is None,
        "missed": 0 if checked is None else sum(1 for r in results if not r["correct"]),
        "results": results,
    }


def _saved_results(ws: Worksheet, problems) -> dict:
    answers = list(ws.answers.all())
    checked = [{"index": a.index, "given": a.given, "correct": a.is_correct, "skipped": a.skipped,
                "feedback": a.feedback or None} for a in answers] or None
    return _results_payload(ws, problems, checked, ws.duration_seconds)


@api_view(["POST"])
@throttle_classes([DemoThrottle, WorksheetThrottle])
def worksheet_create(request):
    """POST /api/worksheets {skill_id, child_id?, mode?, num_problems?, country?}"""
    data = _data(request)
    skill = get_skill(str(data.get("skill_id", "")))
    if skill is None:
        return _bad("Unknown skill.")
    mode = data.get("mode", Worksheet.Mode.PRACTICE)
    if mode not in Worksheet.Mode.values:
        return _bad("Unknown mode.")

    user = request.user if request.user.is_authenticated else None
    plan = limits(request.user)
    child = None
    if data.get("child_id") is not None:
        if user is None:
            return _bad("Log in to practise as a child profile.", status.HTTP_403_FORBIDDEN)
        try:
            child = ChildProfile.objects.get(pk=int(data["child_id"]), parent=user)
        except (TypeError, ValueError, ChildProfile.DoesNotExist):
            return _bad("Unknown child.", status.HTTP_404_NOT_FOUND)

    default_country = user.country if user else skill.countries[0]
    country = _country(data.get("country")) or default_country
    if country not in skill.countries:
        return _bad("This skill is not available for that country.")

    num = settings.WORKSHEET_DEFAULT_PROBLEMS
    if mode == Worksheet.Mode.PRINT and data.get("num_problems") is not None:
        try:
            num = int(data["num_problems"])
        except (TypeError, ValueError):
            return _bad("num_problems must be a number.")
        if num not in settings.WORKSHEET_PRINT_PROBLEM_CHOICES:
            return _bad(f"num_problems must be one of {list(settings.WORKSHEET_PRINT_PROBLEM_CHOICES)}.")
        if num not in plan["print_counts"]:
            return _bad("Longer printable sheets are part of Premium (and free for teachers).",
                        status.HTTP_403_FORBIDDEN, "plan_limit")

    if user is None:   # visitor: nothing is stored
        if not VisitorDailySamples().allow_request(request, None):
            return _bad("That's today's free sample. Sign up free to practise every day.",
                        status.HTTP_403_FORBIDDEN, "sample_limit")
        token = demo.make_token(skill_id=skill.id, seed=new_seed(), country=country, mode=mode, num=num)
        ws = demo.load(token)
        return Response(_worksheet_payload(ws, ws.problems()), status=status.HTTP_201_CREATED)

    daily = plan["daily_worksheets"]
    if daily is not None:
        # Counted per account (the free plan has one child), practice and printables
        # alike, so the limit can't be dodged by printing or skipping the child profile.
        # Checked before a sheet starts, so a kid is never stopped mid-sheet.
        since = timezone.now() - timedelta(hours=24)
        done = Worksheet.objects.filter(owner=user, retry_of__isnull=True, created_at__gte=since).count()
        if done >= daily:
            return _bad("You finished today's free sheet. A new one is ready 24 hours after the last.",
                        status.HTTP_403_FORBIDDEN, "daily_limit")

    ws = Worksheet.objects.create(owner=user, child=child, skill_id=skill.id, seed=new_seed(),
                                  num_problems=num, mode=mode, country=country)
    return Response(_worksheet_payload(ws, ws.problems()), status=status.HTTP_201_CREATED)


@api_view(["GET"])
def worksheet_detail(request, pk):
    """GET /api/worksheets/{id} -> problems; plus results once submitted."""
    ws = get_worksheet(request, pk)
    problems = ws.problems()
    payload = _worksheet_payload(ws, problems)
    if ws.submitted_at:
        payload.update(_saved_results(ws, problems))
    return Response(payload)


@api_view(["POST"])
def worksheet_start(request, pk):
    """POST /api/worksheets/{id}/start -> starts the timer (only the first call counts)."""
    ws = get_worksheet(request, pk)
    if getattr(ws, "is_demo", False):
        return Response({"started_at": ws.created_at})
    if ws.started_at is None and ws.submitted_at is None:
        ws.started_at = timezone.now()
        ws.save(update_fields=["started_at"])
    return Response({"started_at": ws.started_at})


def _paused_seconds(request) -> int:
    """Seconds the kid had the timer paused, as the browser reports it.

    The browser can't be fully trusted, so this only ever makes the counted time
    shorter, never longer, and _practice_seconds caps it at the real time."""
    value = _data(request).get("paused_seconds", 0)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0
    return max(0, int(value))


def _practice_seconds(start, end, paused: int) -> int:
    """Time spent practising: start to submit, minus pauses (never below 0)."""
    wall = max(0, int((end - start).total_seconds()))
    return wall - min(paused, wall)


def _given(request):
    given = _data(request).get("answers")
    if not isinstance(given, list):
        return None, _bad("answers must be a list.")
    if any(a is not None and not isinstance(a, (str, int, float)) for a in given):
        return None, _bad("Each answer must be text.")
    return ["" if a is None else str(a)[:MAX_ANSWER_LENGTH] for a in given], None


@api_view(["POST"])
def worksheet_submit(request, pk):
    """POST /api/worksheets/{id}/submit {answers: ["85", "", ...], paused_seconds: 30} -> checked results.

    The time counted is practice time: start to submit minus the time paused."""
    given, error = _given(request)
    if error:
        return error

    ws = get_worksheet(request, pk)
    if getattr(ws, "is_demo", False):
        problems = ws.problems()
        if len(given) != len(problems):
            return _bad(f"Expected {len(problems)} answers.")
        checked = _check(ws, problems, given)
        ws.submitted_at = timezone.now()
        duration = _practice_seconds(ws.created_at, ws.submitted_at, _paused_seconds(request))
        return Response(_results_payload(ws, problems, checked, duration))

    with transaction.atomic():
        ws = get_worksheet(request, pk, for_update=True)
        if ws.submitted_at is not None:
            return _bad("This worksheet was already submitted.", status.HTTP_409_CONFLICT)
        problems = ws.problems()
        if len(given) != len(problems):
            return _bad(f"Expected {len(problems)} answers.")
        checked = _check(ws, problems, given)
        Answer.objects.bulk_create([
            Answer(worksheet=ws, index=r["index"], given=r["given"], expected=problems[r["index"]].answer,
                   is_correct=r["correct"], skipped=r["skipped"], feedback=r["feedback"] or "")
            for r in checked
        ])
        now = timezone.now()
        ws.submitted_at = now
        ws.duration_seconds = _practice_seconds(ws.started_at or ws.created_at, now, _paused_seconds(request))
        ws.score_correct = sum(r["correct"] for r in checked)
        ws.score_total = len(problems)
        ws.save(update_fields=["submitted_at", "duration_seconds", "score_correct", "score_total"])
    return Response(_results_payload(ws, problems, checked, ws.duration_seconds))


@api_view(["POST"])
@throttle_classes([DemoThrottle, WorksheetThrottle])
def worksheet_retry(request, pk):
    """POST /api/worksheets/{id}/retry -> a new sheet with only the missed problems.

    Saved sheets know which answers were wrong. Demo sheets aren't stored, so the
    browser sends {missed: [indices]} (it only affects the visitor's own practice).
    """
    ws = get_worksheet(request, pk)
    base = ws.problem_indices if ws.problem_indices is not None else list(range(ws.num_problems))

    if getattr(ws, "is_demo", False):
        missed = _data(request).get("missed")
        if (not isinstance(missed, list) or not missed
                or not all(isinstance(i, int) and 0 <= i < len(base) for i in missed)):
            return _bad("Send the missed problem numbers.")
        token = demo.make_token(skill_id=ws.skill_id, seed=ws.seed, country=ws.country,
                                num=ws.num_problems, indices=[base[i] for i in sorted(set(missed))],
                                version=ws.generator_version)   # same problems as the sheet they missed
        retry = demo.load(token)
        return Response(_worksheet_payload(retry, retry.problems()), status=status.HTTP_201_CREATED)

    if ws.submitted_at is None:
        return _bad("Check this worksheet first.")
    missed = list(ws.answers.filter(is_correct=False).values_list("index", flat=True))
    if not missed:
        return _bad("Nothing to retry - every answer was right!")
    retry = Worksheet.objects.create(
        owner=ws.owner, child=ws.child, skill_id=ws.skill_id, seed=ws.seed,
        num_problems=ws.num_problems, generator_version=ws.generator_version,
        problem_indices=[base[i] for i in sorted(missed)],
        retry_of=ws, mode=Worksheet.Mode.PRACTICE, country=ws.country,
    )
    return Response(_worksheet_payload(retry, retry.problems()), status=status.HTTP_201_CREATED)


@api_view(["GET"])
def worksheet_print(request, pk):
    """GET /api/worksheets/{id}/print?answer_key=1"""
    ws = get_worksheet(request, pk)
    problems = ws.problems()
    payload = _worksheet_payload(ws, problems)
    wants_key = request.query_params.get("answer_key") in ("1", "true", "yes")
    if wants_key:
        if ws.mode != Worksheet.Mode.PRINT:
            return _bad("Answer keys are only available for printable sheets.", status.HTTP_403_FORBIDDEN)
        if ws.owner_id is None or not parent_unlocked(request):
            return _bad("Answer keys are for parent and teacher accounts.", status.HTTP_403_FORBIDDEN)
        if not limits(request.user)["answer_keys"]:
            return _bad("Answer keys are part of Premium (and free for teachers).",
                        status.HTTP_403_FORBIDDEN, "plan_limit")
    payload["answer_key"] = [p.answer for p in problems] if wants_key else None
    return Response(payload)


# --- printable bundles (parent area / teachers) ---------------------------------

def _bundle_access(request):
    """Bundles are for grown-ups: a logged-in account with the parent area unlocked."""
    if not request.user.is_authenticated:
        return _bad("Log in to see printables.", status.HTTP_401_UNAUTHORIZED)
    if not parent_unlocked(request):
        return _bad("Enter the parent PIN first.", status.HTTP_403_FORBIDDEN, "parent_locked")
    return None


@api_view(["GET"])
def bundle_list(request):
    """GET /api/bundles -> [{id, grades, sheets, free, unlocked}] (titles are UI strings)."""
    denied = _bundle_access(request)
    if denied:
        return denied
    currency = checkout_currency(request.user)
    return Response({"bundles": [
        {"id": b.id, "grades": b.grades, "sheets": len(b.sheets), "free": b.free,
         "outcome_provinces": list(b.outcome_provinces), "unlocked": bundles.can_open(request.user, b),
         "price": bundles.price(b, currency)}
        for b in bundles.BUNDLES
    ]})


@api_view(["GET"])
def bundle_detail(request, bundle_id):
    """GET /api/bundles/{id}?answer_key=1 -> every sheet; the answer key only when asked."""
    denied = _bundle_access(request)
    if denied:
        return denied
    bundle = bundles.get_bundle(bundle_id)
    if bundle is None:
        raise Http404
    if not bundles.can_open(request.user, bundle):
        return _bad("This bundle is part of Premium (and free for teachers).",
                    status.HTTP_403_FORBIDDEN, "plan_limit")
    wants_key = request.query_params.get("answer_key") in ("1", "true", "yes")
    return Response({"id": bundle.id, "grades": bundle.grades, "free": bundle.free,
                     "outcome_provinces": list(bundle.outcome_provinces),
                     "sheets": bundles.sheets(bundle, answer_key=wants_key)})
