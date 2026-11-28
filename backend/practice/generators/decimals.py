"""Decimals (grades 4-5): compare, add/subtract, multiply."""
from decimal import Decimal

from ..problem import Problem
from .common import compare_symbol
from .fmt import TIMES, MINUS, dec_text, expr


def compare_decimals(rng) -> Problem:
    """Hundredths, including the classic traps 0.45 vs 0.5 and 0.5 vs 0.50."""
    a = Decimal(rng.randint(1, 999)) / 100          # 0.01 .. 9.99
    r = rng.random()
    if r < 0.15:
        a = Decimal(rng.randint(1, 99)) / 10        # same value, written differently:
        b = a                                       # 0.5 vs 0.50 (stays within hundredths)
    elif r < 0.55:
        b = Decimal(int(a * 10) + rng.choice([0, 1])) / 10   # nearby tenths
    else:
        b = a + Decimal(rng.choice([n for n in range(-9, 10) if n])) / 100
    if b <= 0:
        b = a + Decimal("0.1")
    a_text, b_text = dec_text(a), dec_text(b)
    if a == b and len(a_text.partition(".")[2]) < 2:   # e.g. 0.5 vs 0.50
        b_text = a_text + ("0" if "." in a_text else ".0")
    if rng.random() < 0.5:
        a, b, a_text, b_text = b, a, b_text, a_text
    return Problem(
        prompt=f"{a_text} ○ {b_text}",
        answer=compare_symbol(a, b),
        parts={"kind": "compare", "a": a_text, "b": b_text},
    )


def addsub_decimals(rng) -> Problem:
    a = Decimal(rng.randint(100, 9999)) / 100       # 1.00 .. 99.99
    b = Decimal(rng.randint(10, 999)) / rng.choice([10, 100])
    if rng.random() < 0.5:
        return expr(f"{dec_text(a)} + {dec_text(b)}", dec_text(a + b))
    if b > a:
        a, b = b, a
    return expr(f"{dec_text(a)} {MINUS} {dec_text(b)}", dec_text(a - b))


def mul_decimals(rng) -> Problem:
    a = Decimal(rng.randint(11, 99)) / 10           # 1.1 .. 9.9
    b = Decimal(rng.randint(2, 9)) / 10 if rng.random() < 0.5 else Decimal(rng.randint(2, 12))
    if rng.random() < 0.5:
        a, b = b, a
    return expr(f"{dec_text(a)} {TIMES} {dec_text(b)}", dec_text(a * b))
