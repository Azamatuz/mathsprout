"""Geometry and coordinate problems (grade 8)."""
from fractions import Fraction

from ..problem import Problem
from .fmt import frac_text, neg

TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (9, 40, 41)]


def pythagorean(rng) -> Problem:
    """Find the missing side of a right triangle with whole-number sides.
    `parts` never contains the missing side (it would give the answer away)."""
    a, b, c = rng.choice(TRIPLES)
    k = rng.randint(1, max(1, 60 // c))
    a, b, c = a * k, b * k, c * k
    if rng.random() < 0.5:
        a, b = b, a
    missing = rng.choice(["a", "b", "c"])
    if missing == "c":
        prompt = f"A right triangle has legs {a} and {b}. How long is the hypotenuse?"
        answer = c
    else:
        known, answer = (b, a) if missing == "a" else (a, b)
        prompt = f"A right triangle has a leg of {known} and a hypotenuse of {c}. How long is the other leg?"
    sides = {"a": a, "b": b, "c": c}
    sides[missing] = None
    return Problem(prompt=prompt, answer=str(answer), parts={"kind": "triangle", **sides})


def slope(rng) -> Problem:
    while True:
        x1, y1, x2, y2 = (rng.randint(-9, 9) for _ in range(4))
        if x1 != x2:
            break
    m = Fraction(y2 - y1, x2 - x1)
    return Problem(
        prompt=f"What is the slope of the line through ({neg(x1)}, {neg(y1)}) and ({neg(x2)}, {neg(y2)})?",
        answer=frac_text(m),
        parts={"kind": "slope", "p1": [x1, y1], "p2": [x2, y2]},
    )
