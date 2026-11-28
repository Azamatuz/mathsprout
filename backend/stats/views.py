"""GET /api/children/{id}/stats?range=7d|30d|all&tz=America/Toronto

Aggregation is done in Python over the child's submitted worksheets: the
numbers per child are small, and it keeps "which day was it?" correct in the
family's own time zone (passed by the browser as `tz`).
"""
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import ChildProfile
from accounts.plans import limits
from practice.models import Answer, Worksheet
from practice.skills import get_skill

RANGES = {"7d": 7, "30d": 30, "all": None}
CHART_DAYS = 14
RECENT = 10


def stars_for(correct: int, total: int) -> int:
    """Same rule as the results screen: all right 3, >= 80% 2, >= 50% 1."""
    if not total:
        return 0
    ratio = correct / total
    return 3 if ratio == 1 else 2 if ratio >= 0.8 else 1 if ratio >= 0.5 else 0


def _tz(name: str | None):
    if not name:
        return ZoneInfo("UTC")
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return None


def _day_start(day, tz):
    return datetime.combine(day, time.min, tzinfo=tz)


def _streak(days_with_work: set, today) -> int:
    """Days in a row with at least one worksheet, ending today (or yesterday,
    so the streak isn't shown as broken before today's practice)."""
    day = today if today in days_with_work else today - timedelta(days=1)
    count = 0
    while day in days_with_work:
        count += 1
        day -= timedelta(days=1)
    return count


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def child_stats(request, pk):
    child = get_object_or_404(ChildProfile, pk=pk, parent=request.user)
    range_key = request.query_params.get("range", "7d")
    if range_key not in RANGES:
        return Response({"error": "range must be 7d, 30d or all."}, status=status.HTTP_400_BAD_REQUEST)
    tz = _tz(request.query_params.get("tz"))
    if tz is None:
        return Response({"error": "Unknown time zone."}, status=status.HTTP_400_BAD_REQUEST)

    today = timezone.now().astimezone(tz).date()
    days = RANGES[range_key]
    # The free plan shows the last 7 days only (older data is kept, just not shown).
    plan_days = limits(request.user)["stats_days"]
    limited = plan_days is not None and (days is None or days > plan_days)
    if limited:
        days = plan_days
    chart_days = CHART_DAYS if plan_days is None else min(CHART_DAYS, plan_days)
    range_start = _day_start(today - timedelta(days=days - 1), tz) if days else None

    done = Worksheet.objects.filter(child=child, submitted_at__isnull=False)
    sheets = list(done.order_by("-submitted_at").values(
        "id", "skill_id", "score_correct", "score_total", "duration_seconds",
        "submitted_at", "problem_indices",
    ))
    for s in sheets:
        s["day"] = s["submitted_at"].astimezone(tz).date()
    in_range = [s for s in sheets if range_start is None or s["submitted_at"] >= range_start]

    # --- totals
    problems = sum(s["score_total"] for s in in_range)
    correct = sum(s["score_correct"] for s in in_range)
    seconds = sum(s["duration_seconds"] or 0 for s in in_range)
    skipped_q = Answer.objects.filter(worksheet__child=child, skipped=True)
    if range_start is not None:
        skipped_q = skipped_q.filter(worksheet__submitted_at__gte=range_start)
    totals = {
        "worksheets": len(in_range),
        "problems": problems,
        "correct": correct,
        "skipped": skipped_q.count(),
        "accuracy": round(100 * correct / problems) if problems else None,
        "minutes": round(seconds / 60),
    }

    # --- per skill (newest first)
    per_skill: dict[str, dict] = {}
    for s in in_range:
        row = per_skill.get(s["skill_id"])
        if row is None:
            skill = get_skill(s["skill_id"])
            row = per_skill[s["skill_id"]] = {
                "skill_id": s["skill_id"],
                "title": skill.title if skill else s["skill_id"],
                "grade": skill.grade if skill else None,
                "strand": skill.strand if skill else None,
                "worksheets": 0, "problems": 0, "correct": 0,
                "best_time_seconds": None, "best_stars": 0,
                "last_practiced": s["submitted_at"],
            }
        row["worksheets"] += 1
        row["problems"] += s["score_total"]
        row["correct"] += s["score_correct"]
        if s["problem_indices"] is None:   # best time / stars only count full sheets
            if s["duration_seconds"] is not None and (
                    row["best_time_seconds"] is None or s["duration_seconds"] < row["best_time_seconds"]):
                row["best_time_seconds"] = s["duration_seconds"]
            row["best_stars"] = max(row["best_stars"], stars_for(s["score_correct"], s["score_total"]))
    for row in per_skill.values():
        row["accuracy"] = round(100 * row["correct"] / row["problems"]) if row["problems"] else None

    # --- last 14 days for the bar chart (independent of range)
    by_day: dict = {}
    for s in sheets:
        d = by_day.setdefault(s["day"], {"worksheets": 0, "problems": 0, "correct": 0})
        d["worksheets"] += 1
        d["problems"] += s["score_total"]
        d["correct"] += s["score_correct"]
    daily = []
    for i in range(chart_days - 1, -1, -1):
        day = today - timedelta(days=i)
        daily.append({"date": day.isoformat(), **by_day.get(day, {"worksheets": 0, "problems": 0, "correct": 0})})

    recent = [{
        "id": str(s["id"]),
        "skill_id": s["skill_id"],
        "title": per_skill.get(s["skill_id"], {}).get("title") or s["skill_id"],
        "submitted_at": s["submitted_at"],
        "correct": s["score_correct"],
        "total": s["score_total"],
        "duration_seconds": s["duration_seconds"],
        "is_retry": s["problem_indices"] is not None,
    } for s in in_range[:RECENT]]

    return Response({
        "child": {"id": child.id, "display_name": child.display_name, "grade": child.grade,
                  "avatar": child.avatar, "color": child.color},
        "range": range_key,
        "limited": limited,          # true when the plan cut the range down
        "stats_days": plan_days,     # null = full history
        "totals": totals,
        "streak": _streak({s["day"] for s in sheets}, today),
        "per_skill": list(per_skill.values()),
        "daily": daily,
        "recent": recent,
    })
