"""Worksheets and submitted answers.

owner = the parent account (null for anonymous demo sheets).
child = who practised it (null for printed-only sheets made by a parent/teacher).
"""
import uuid

from django.conf import settings
from django.db import models

from .skills import get_skill
from .worksheets import GENERATOR_VERSION, build_problems, sheet_code


class Worksheet(models.Model):
    class Mode(models.TextChoices):
        PRACTICE = "practice", "Practice on screen"
        PRINT = "print", "Printable sheet"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                              on_delete=models.CASCADE, related_name="worksheets")
    child = models.ForeignKey("accounts.ChildProfile", null=True, blank=True,
                              on_delete=models.CASCADE, related_name="worksheets")
    skill_id = models.CharField(max_length=64)
    seed = models.PositiveIntegerField()
    num_problems = models.PositiveSmallIntegerField(default=12)   # size of the generated base sheet
    # "Retry the ones I missed": a subset of the base sheet (indices into it).
    # Null means the whole sheet.
    problem_indices = models.JSONField(null=True, blank=True)
    retry_of = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="retries")
    generator_version = models.PositiveSmallIntegerField(default=GENERATOR_VERSION)
    # Answer keys are only ever served for PRINT sheets, never for a sheet a
    # kid is practising on (otherwise the key would leak the answers).
    mode = models.CharField(max_length=10, choices=Mode.choices, default=Mode.PRACTICE)
    country = models.CharField(max_length=2, default="US")

    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.PositiveIntegerField(null=True, blank=True)
    score_correct = models.PositiveSmallIntegerField(null=True, blank=True)
    score_total = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["child", "submitted_at"])]

    def __str__(self):
        return self.code

    @property
    def skill(self):
        return get_skill(self.skill_id)

    @property
    def code(self) -> str:
        return sheet_code(self.skill_id, self.seed)

    @property
    def is_retry(self) -> bool:
        return self.problem_indices is not None

    def problems(self):
        base = build_problems(self.skill, self.seed, self.num_problems, self.generator_version)
        if self.problem_indices is None:
            return base
        return [base[i] for i in self.problem_indices]


class Answer(models.Model):
    worksheet = models.ForeignKey(Worksheet, on_delete=models.CASCADE, related_name="answers")
    index = models.PositiveSmallIntegerField()
    given = models.CharField(max_length=64, blank=True)
    expected = models.CharField(max_length=64)
    is_correct = models.BooleanField()
    skipped = models.BooleanField(default=False)
    feedback = models.CharField(max_length=32, blank=True)

    class Meta:
        ordering = ["index"]
        constraints = [models.UniqueConstraint(fields=["worksheet", "index"], name="unique_answer_per_slot")]

    def __str__(self):
        return f"{self.worksheet_id}#{self.index}: {self.given!r}"
