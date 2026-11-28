"""Fractions: compare (grade 3), equivalent and add/subtract (4-5), multiply (5), divide (6)."""
from fractions import Fraction
from math import gcd

from ..problem import Problem
from .common import compare_symbol
from .fmt import DIVIDE, MINUS, TIMES, frac_text, mixed_text

DENOMINATORS = [2, 3, 4, 6, 8]


def compare_fractions_same_part(rng) -> Problem:
    if rng.random() < 0.5:
        # Same denominator: 3/8 ○ 5/8
        d = rng.choice(DENOMINATORS[1:])
        n1, n2 = rng.randint(1, d - 1), rng.randint(1, d - 1)
        d1 = d2 = d
    else:
        # Same numerator: 2/3 ○ 2/5
        n1 = n2 = rng.randint(1, 3)
        choices = [d for d in DENOMINATORS if d > n1]
        d1, d2 = rng.choice(choices), rng.choice(choices)
    a, b = f"{n1}/{d1}", f"{n2}/{d2}"
    return Problem(
        prompt=f"{a} ○ {b}",
        answer=compare_symbol(Fraction(n1, d1), Fraction(n2, d2)),
        parts={"kind": "compare", "a": a, "b": b},
    )


# --- grades 4-6 -------------------------------------------------------------


def _lowest(rng, dens) -> tuple[int, int]:
    """A proper fraction n/d in lowest terms with d from `dens`."""
    d = rng.choice(dens)
    n = rng.choice([n for n in range(1, d) if gcd(n, d) == 1])
    return n, d


def equivalent_missing(rng) -> Problem:
    """Grade 4: '3/4 = ?/12' - find the missing numerator."""
    n, d = _lowest(rng, [2, 3, 4, 5, 6, 8, 10])
    k = rng.randint(2, 6)
    return Problem(prompt=f"{n}/{d} = ?/{d * k}", answer=str(n * k),
                   parts={"kind": "frac_missing", "n": n, "d": d, "D": d * k})


def addsub_like(rng) -> Problem:
    """Grade 4: same denominators. Answers in simplest form; equivalent answers count."""
    d = rng.choice([3, 4, 5, 6, 8, 10, 12])
    if rng.random() < 0.5:
        a, b = rng.randint(1, d - 1), rng.randint(1, d - 1)
        return Problem(prompt=f"{a}/{d} + {b}/{d} = ?", answer=mixed_text(Fraction(a + b, d)),
                       parts={"kind": "expr"})
    a = rng.randint(2, d - 1)
    b = rng.randint(1, a - 1)
    return Problem(prompt=f"{a}/{d} {MINUS} {b}/{d} = ?", answer=mixed_text(Fraction(a - b, d)),
                   parts={"kind": "expr"})


def addsub_unlike(rng) -> Problem:
    """Grade 5: different denominators."""
    dens = [2, 3, 4, 5, 6, 8, 10, 12]
    while True:
        (n1, d1), (n2, d2) = _lowest(rng, dens), _lowest(rng, dens)
        if d1 != d2:
            break
    a, b = Fraction(n1, d1), Fraction(n2, d2)
    if rng.random() < 0.5:
        return Problem(prompt=f"{frac_text(a)} + {frac_text(b)} = ?", answer=mixed_text(a + b),
                       parts={"kind": "expr"})
    if a < b:
        a, b = b, a
    return Problem(prompt=f"{frac_text(a)} {MINUS} {frac_text(b)} = ?", answer=mixed_text(a - b),
                   parts={"kind": "expr"})


def frac_times_whole(rng) -> Problem:
    """Grade 5: '3/4 × 8 = ?' (either order)."""
    n, d = _lowest(rng, [2, 3, 4, 5, 6, 8, 10, 12])
    w = rng.randint(2, 12)
    text = f"{n}/{d} {TIMES} {w}" if rng.random() < 0.5 else f"{w} {TIMES} {n}/{d}"
    return Problem(prompt=f"{text} = ?", answer=mixed_text(Fraction(n * w, d)), parts={"kind": "expr"})


def frac_divide(rng) -> Problem:
    """Grade 6: fraction ÷ fraction, fraction ÷ whole, or whole ÷ fraction."""
    dens = [2, 3, 4, 5, 6, 8, 10]
    a = Fraction(*_lowest(rng, dens))
    mode = rng.randrange(3)
    if mode == 0:
        b = Fraction(*_lowest(rng, dens))
        text, value = f"{frac_text(a)} {DIVIDE} {frac_text(b)}", a / b
    elif mode == 1:
        w = rng.randint(2, 9)
        text, value = f"{frac_text(a)} {DIVIDE} {w}", a / w
    else:
        w = rng.randint(2, 9)
        text, value = f"{w} {DIVIDE} {frac_text(a)}", w / a
    return Problem(prompt=f"{text} = ?", answer=mixed_text(value), parts={"kind": "expr"})
