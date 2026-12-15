"""Local development only: a demo parent with two kids and two weeks of history.

    python manage.py seed_demo                    # create (or reset) the demo account
    python manage.py seed_demo --password <pw>    # with a password of your choice

Without --password a new random password is made each time and printed, so no
password is ever stored in the repository.
"""
import random
import secrets
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import User
from practice.checking import evaluate
from practice.models import Answer, Worksheet
from practice.skills import get_skill
from practice.worksheets import build_problems

DEMO_EMAIL = "demo@prairiesums.test"
DEMO_PIN = "1234"

KIDS = [
    ("Maya", "2", "🦊", "coral", ["g2.add.2digit.regroup", "g2.sub.2digit.regroup", "g2.time.5min", "g2.money.coins.us"]),
    ("Leo", "5", "🐼", "sky", ["g5.frac.addsub.unlike", "g5.dec.mul", "g5.order.ops", "g5.mul.3x2"]),
]


class Command(BaseCommand):
    help = "Create a demo parent account with practice history (DEBUG only)."

    def add_arguments(self, parser):
        parser.add_argument("--password", default="", help="Password for the demo parent (default: random).")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo is for local development only.")
        rng = random.Random(42)
        User.objects.filter(email=DEMO_EMAIL).delete()
        password = options["password"] or secrets.token_urlsafe(9)
        parent = User.objects.create_user(DEMO_EMAIL, password, guardian_consent_at=timezone.now())
        parent.set_pin(DEMO_PIN)
        parent.save()

        now = timezone.now()
        for name, grade, avatar, color, skills in KIDS:
            child = parent.children.create(display_name=name, grade=grade, avatar=avatar, color=color)
            skill_level = {s: rng.uniform(0.6, 0.95) for s in skills}   # gets better over time
            for days_ago in range(13, -1, -1):
                if rng.random() < 0.25:
                    continue   # a day off
                for _ in range(rng.randint(1, 3)):
                    skill_id = rng.choice(skills)
                    skill_level[skill_id] = min(0.99, skill_level[skill_id] + 0.01)
                    when = now - timedelta(days=days_ago, hours=rng.randint(0, 5))
                    self._sheet(parent, child, skill_id, when, skill_level[skill_id], rng)
        self.stdout.write(self.style.SUCCESS(
            f"Demo account ready: {DEMO_EMAIL} / {password} (parent PIN {DEMO_PIN})"))

    def _sheet(self, parent, child, skill_id, when, level, rng):
        skill = get_skill(skill_id)
        seed = rng.randint(100000, 999999)
        ws = Worksheet.objects.create(owner=parent, child=child, skill_id=skill_id, seed=seed,
                                      country=parent.country)
        problems = build_problems(skill, seed, 12)
        correct = 0
        for i, p in enumerate(problems):
            given = p.answer if rng.random() < level else ("" if rng.random() < 0.3 else "0")
            r = evaluate(given, p.answer, p.answer_type)
            correct += r.correct
            Answer.objects.create(worksheet=ws, index=i, given=given, expected=p.answer,
                                  is_correct=r.correct, skipped=r.skipped)
        duration = rng.randint(150, 600)
        Worksheet.objects.filter(pk=ws.pk).update(
            created_at=when - timedelta(seconds=duration), started_at=when - timedelta(seconds=duration),
            submitted_at=when, duration_seconds=duration, score_correct=correct, score_total=12)
