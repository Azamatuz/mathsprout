"""Daily clean-up: keep only what the app needs (run by a cron job).

    python manage.py purge_old_data

* Per-question answers older than ANSWER_RETENTION_DAYS are deleted. Scores,
  times and stats stay (they live on the worksheet row), so progress history
  is unchanged - only "what exactly did they type in problem 7" goes away.
  Answer rows are most of the database, so this keeps storage small.
* Practice sheets never submitted are deleted after UNFINISHED_RETENTION_DAYS.
* Printable sheets are deleted after PRINT_RETENTION_DAYS.
"""
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from practice.models import Answer, Worksheet


class Command(BaseCommand):
    help = "Delete old per-question answers and abandoned worksheets."

    def handle(self, *args, **options):
        now = timezone.now()
        answers, _ = Answer.objects.filter(
            worksheet__submitted_at__lt=now - timedelta(days=settings.ANSWER_RETENTION_DAYS)).delete()
        unfinished, _ = Worksheet.objects.filter(
            mode=Worksheet.Mode.PRACTICE, submitted_at__isnull=True,
            created_at__lt=now - timedelta(days=settings.UNFINISHED_RETENTION_DAYS)).delete()
        printed, _ = Worksheet.objects.filter(
            mode=Worksheet.Mode.PRINT,
            created_at__lt=now - timedelta(days=settings.PRINT_RETENTION_DAYS)).delete()
        self.stdout.write(f"Deleted {answers} old answer rows, {unfinished} unfinished and "
                          f"{printed} printable worksheet rows (including their answers).")
