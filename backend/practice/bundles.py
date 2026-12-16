"""Printable bundles: ready-made packs of worksheets with a separate answer key.

How families get them (and why):
  * The parent area's "My printables" library is the source of truth. A bundle lives
    there for as long as the family has access, and can be printed (or saved as PDF
    from the browser's print dialog) again at any time. Parents only: it sits behind
    the parent PIN, so a child practising on the same device can't open answer keys.
  * Bundles are not files. Like every sheet, each one is rebuilt from fixed
    (skill, seed, generator version), so a re-print is identical and there is nothing
    to store, leak through a public URL or lose.
  * One bundle is free for every account (the sample); the others come with Premium
    and are free for teachers, like every other printing feature.
  * Email is the receipt, not the delivery: when one-time sales are switched on, the
    parent (never a child) gets a plain-text receipt with a link back to this library
    (billing/receipts.py). The link is the ordinary, login-protected library page, not a
    file URL: there is nothing in the email that works without the parent's login,
    so a forwarded or leaked email gives nothing away. Parent page = source of truth,
    email = proof of purchase and a way back from another device.
  * Prices: settings.BUNDLE_PRICES (one-time, per currency) and BUNDLE_SALES_ENABLED.
    Off by default and there is no checkout for bundles yet: today they come with
    Premium (and free for teachers), one is free for everyone.

Titles and descriptions are UI text, so they live in frontend/src/strings.js
(bundles.<id>). Change a bundle's sheets only by adding a new bundle id: families
expect a bundle they printed before to print the same again.
"""
from __future__ import annotations

import zlib
from dataclasses import dataclass

from django.conf import settings

from accounts.plans import plan_key

from .skills import get_skill
from .worksheets import build_problems

PROBLEMS_PER_SHEET = 12


@dataclass(frozen=True)
class Bundle:
    id: str
    title: str                       # English title for receipts (the UI uses strings.js)
    grades: str                      # shown on the card, e.g. "3-4"
    sheets: tuple[str, ...]          # one skill id per sheet, in order
    free: bool = False               # the free sample every account gets
    generator_version: int = 2       # fixed, so the bundle never changes
    # Provinces whose official outcome code every sheet carries (see practice/curriculum.py).
    outcome_provinces: tuple[str, ...] = ()

    def seed(self, index: int) -> int:
        """A fixed six-digit seed per sheet."""
        return 100000 + zlib.crc32(f"bundle:{self.id}:{index}".encode()) % 900000


BUNDLES = (
    Bundle("times-tables", "Times Tables Pack", "3-4", free=True, sheets=(
        "g3.mul.facts", "g3.mul.facts", "g3.mul.facts", "g3.mul.facts",
        "g3.div.facts", "g3.div.facts",
    )),
    Bundle("fractions-decimals-percents", "Fractions, Decimals & Percents Pack", "4-7", sheets=(
        "g4.frac.equivalent", "g4.frac.addsub.like", "g5.frac.addsub.unlike", "g5.frac.times.whole",
        "g5.dec.addsub", "g5.dec.mul", "g6.frac.divide", "g6.percent.of", "g7.percent.change",
    )),
    # Grade 7 topics shared by the WNCP provinces (SK, MB, AB, the territories), one sheet
    # per Saskatchewan Mathematics 7 outcome we cover, in strand order: Number, Patterns
    # and Relations, Shape and Space, Statistics and Probability (codes in
    # practice/curriculum.py). The id keeps "sk-" because it's stored (sheet codes, prices).
    Bundle("sk-grade-7", "Grade 7 Pack", "7", generator_version=3, outcome_provinces=("SK",), sheets=(
        "g5.dec.addsub", "g5.dec.mul", "g7.frac.to.dec", "g6.percent.of",
        "g5.frac.addsub.unlike", "g7.int.addsub",
        "g7.linear.table",
        "g7.circles",
        "g7.stats.central",
    )),
)
_BY_ID = {b.id: b for b in BUNDLES}


def get_bundle(bundle_id: str) -> Bundle | None:
    return _BY_ID.get(bundle_id)


def can_open(user, bundle: Bundle) -> bool:
    """Free sample: any account. The rest: Premium families and teachers."""
    if not getattr(user, "is_authenticated", False):
        return False
    return bundle.free or plan_key(user) in ("premium", "teacher")


def price(bundle: Bundle, currency: str) -> dict | None:
    """One-time price, or None (sales off, or no price set for this currency)."""
    if not settings.BUNDLE_SALES_ENABLED:
        return None
    cents = settings.BUNDLE_PRICES.get(bundle.id, {}).get(currency)
    return {"cents": cents, "currency": currency} if cents else None


def sheets(bundle: Bundle, *, answer_key: bool) -> list[dict]:
    out = []
    for i, skill_id in enumerate(bundle.sheets):
        skill = get_skill(skill_id)
        seed = bundle.seed(i)
        problems = build_problems(skill, seed, PROBLEMS_PER_SHEET, bundle.generator_version)
        out.append({
            "number": i + 1,
            "skill": skill.public_dict(),
            "code": f"{bundle.id}-{i + 1}",
            "problems": [p.public_dict(j) for j, p in enumerate(problems)],
            "answer_key": [p.answer for p in problems] if answer_key else None,
        })
    return out
