"""Grade 7 topics added for the Saskatchewan Mathematics 7 outcomes the catalog
didn't cover yet (codes verified on curriculum.gov.sk.ca, Dec 2026; the mapping lives
in practice/curriculum.py):

  fraction_to_decimal  N7.3   fractions (and mixed numbers) as decimals
  linear_table         P7.1   patterns and tables of values -> linear relations
  circle               SS7.1  radius, diameter, circumference (π ≈ 3.14), central angles
  central_tendency     SP7.1  mean, median, mode and range

Every prompt is plain printable text; the answers are exact (no rounding needed).
"""
from collections import Counter
from decimal import Decimal
from fractions import Fraction

from ..problem import Problem
from .fmt import MINUS, dec_text

PI = Decimal("3.14")
# Denominators whose fractions end (terminate) as decimals.
TERMINATING = (2, 4, 5, 8, 10, 20, 25)


def fraction_to_decimal(rng) -> Problem:
    """'Write 3/8 as a decimal.' / 'Write 2 3/4 as a decimal.' (never a whole number)."""
    d = rng.choice(TERMINATING)
    n = rng.choice([k for k in range(1, d) if Fraction(k, d).denominator == d] or [1])
    whole = rng.randint(1, 5) if rng.random() < 0.3 else 0
    shown = f"{whole} {n}/{d}" if whole else f"{n}/{d}"
    value = whole + Decimal(n) / Decimal(d)
    return Problem(prompt=f"Write {shown} as a decimal.", answer=dec_text(value),
                   parts={"kind": "frac_to_dec", "whole": whole, "n": n, "d": d})


def linear_table(rng) -> Problem:
    """A table of values from y = ax + b; find y for the next x or for a far x."""
    a = rng.randint(2, 9)
    b = rng.randint(-5, 12)
    xs = [1, 2, 3]
    rows = [(x, a * x + b) for x in xs]
    ask = 4 if rng.random() < 0.4 else rng.randint(6, 12)
    shown = "; ".join(f"x = {x} → y = {_n(y)}" for x, y in rows)
    return Problem(prompt=f"{shown}. What is y when x = {ask}?", answer=str(a * ask + b),
                   parts={"kind": "linear_table", "rows": [list(r) for r in rows], "x": ask})


def circle(rng) -> Problem:
    """Radius <-> diameter, circumference with π ≈ 3.14, or a missing central angle."""
    # Mostly circumference and central angles; radius <-> diameter is the warm-up.
    kind = rng.choice(["r_to_d", "d_to_r", "circ_d", "circ_d", "circ_r", "circ_r", "angle", "angle"])
    if kind == "r_to_d":
        r = rng.randint(2, 40)
        return Problem(prompt=f"A circle has a radius of {r} cm. What is its diameter (in cm)?",
                       answer=str(2 * r), parts={"kind": "circle", "ask": kind, "r": r})
    if kind == "d_to_r":
        d = rng.randint(1, 40) * 2
        return Problem(prompt=f"A circle has a diameter of {d} cm. What is its radius (in cm)?",
                       answer=str(d // 2), parts={"kind": "circle", "ask": kind, "d": d})
    if kind == "circ_d":
        d = rng.randint(1, 20)
        return Problem(prompt=f"A circle has a diameter of {d} cm. Use π ≈ 3.14. "
                              f"What is its circumference (in cm)?",
                       answer=dec_text(PI * d), parts={"kind": "circle", "ask": kind, "d": d})
    if kind == "circ_r":
        r = rng.randint(1, 15)
        return Problem(prompt=f"A circle has a radius of {r} cm. Use π ≈ 3.14. "
                              f"What is its circumference (in cm)?",
                       answer=dec_text(2 * PI * r), parts={"kind": "circle", "ask": kind, "r": r})
    # The central angles of a circle add up to 360°.
    count = rng.choice([2, 3])
    angles = [rng.randint(3, 15) * 10 for _ in range(count)]
    while sum(angles) >= 340:
        angles = [rng.randint(3, 15) * 10 for _ in range(count)]
    listed = " and ".join(f"{a}°" for a in angles) if count == 2 else f"{angles[0]}°, {angles[1]}° and {angles[2]}°"
    return Problem(prompt=f"A circle is cut into {count + 1} central angles. "
                          f"{'Two' if count == 2 else 'Three'} of them are {listed}. "
                          f"How many degrees is the last one?",
                   answer=str(360 - sum(angles)), parts={"kind": "circle", "ask": kind, "angles": angles})


def central_tendency(rng) -> Problem:
    """Mean, median, mode or range of 5-7 whole numbers (answers are exact)."""
    measure = rng.choice(["mean", "median", "mode", "range"])
    size = rng.randint(5, 7)
    while True:
        data = [rng.randint(1, 20) for _ in range(size)]
        if measure == "mean" and sum(data) % size:
            continue
        if measure == "mode":
            top = Counter(data).most_common()
            if top[0][1] < 2 or (len(top) > 1 and top[1][1] == top[0][1]):
                continue                            # exactly one mode
        if measure == "range" and max(data) == min(data):
            continue
        break
    answer = {
        "mean": lambda: Decimal(sum(data)) / size,
        "median": lambda: _median(data),
        "mode": lambda: Decimal(Counter(data).most_common(1)[0][0]),
        "range": lambda: Decimal(max(data) - min(data)),
    }[measure]()
    shown = ", ".join(map(str, data))
    return Problem(prompt=f"Find the {measure} of {shown}.", answer=dec_text(answer),
                   parts={"kind": "stats", "measure": measure, "data": data})


def _median(data) -> Decimal:
    s = sorted(data)
    mid = len(s) // 2
    return Decimal(s[mid]) if len(s) % 2 else (Decimal(s[mid - 1]) + Decimal(s[mid])) / 2


def _n(v: int) -> str:
    return f"{MINUS}{-v}" if v < 0 else str(v)
