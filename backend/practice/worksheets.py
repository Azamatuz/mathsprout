"""Turning (skill, seed) into the list of problems on a worksheet.

Problems are never stored: they are regenerated from skill_id + seed, so the
same sheet can be printed again. Bump GENERATOR_VERSION whenever any generator
would produce different problems for the same seed.
"""
from __future__ import annotations

import random
import secrets

from .problem import Problem
from .skills import Skill

GENERATOR_VERSION = 1
MAX_RETRIES = 50   # attempts per slot to find a problem not already on the sheet


def new_seed() -> int:
    """Six-digit seed: short enough to print in the footer as the sheet code."""
    return 100000 + secrets.randbelow(900000)


def build_problems(skill: Skill, seed: int, count: int) -> list[Problem]:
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
