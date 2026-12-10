"""Turning (skill, seed) into the list of problems on a worksheet.

Problems are never stored: they are regenerated from skill_id + seed, so the
same sheet can be printed again. Whenever a generator would produce different
problems for the same seed, bump generators/versioning.CURRENT and keep the old
behaviour for older versions (see that module), so saved sheets don't change.
"""
from __future__ import annotations

import random
import secrets

from .generators import versioning
from .problem import Problem
from .skills import Skill

GENERATOR_VERSION = versioning.CURRENT
MAX_RETRIES = 50   # attempts per slot to find a problem not already on the sheet


def new_seed() -> int:
    """Six-digit seed: short enough to print in the footer as the sheet code."""
    return 100000 + secrets.randbelow(900000)


def build_problems(skill: Skill, seed: int, count: int, version: int = GENERATOR_VERSION) -> list[Problem]:
    """The sheet for (skill, seed), built the way generator `version` built it."""
    token = versioning.building(version or 1)
    try:
        return _build(skill, seed, count)
    finally:
        versioning.done(token)


def _build(skill: Skill, seed: int, count: int) -> list[Problem]:
    rng = random.Random(f"{skill.id}:{seed}")
    problems: list[Problem] = []
    seen: set[str] = set()
    for _ in range(count):
        for _attempt in range(MAX_RETRIES):
            p = skill.generate(rng)
            if p.dedupe_key() not in seen:
                break
        # If the skill has fewer distinct problems than slots, a duplicate is
        # accepted after MAX_RETRIES (only possible on long print sheets).
        seen.add(p.dedupe_key())
        p.answer_type = p.answer_type or skill.answer_type
        p.layout = p.layout or skill.layout
        problems.append(p)
    return problems


def sheet_code(skill_id: str, seed: int) -> str:
    return f"{skill_id}-{seed}"
