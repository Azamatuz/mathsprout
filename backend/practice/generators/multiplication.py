"""Multiplication facts and multiplying by multiples of ten."""
from .common import arith
from . import versioning


def mul_facts(rng):
    """Times tables 0-10. Mostly 2-10 facts; about 1 problem in 12 uses 0 or 1."""
    if versioning.version() < 2:   # sheets made before v2 keep their problems
        a, b = rng.randint(0, 10), rng.randint(0, 10)
        return arith(a, "*", b, a * b)
    if rng.random() < 1 / 12:
        a, b = rng.choice((0, 1)), rng.randint(0, 10)
    else:
        a, b = rng.randint(2, 10), rng.randint(2, 10)
    if rng.random() < 0.5:
        a, b = b, a
    return arith(a, "*", b, a * b)


def mul_tens(rng):
    """'6 × 40' (either order)."""
    a = rng.randint(2, 9)
    b = 10 * rng.randint(1, 9)
    if rng.random() < 0.5:
        a, b = b, a
    return arith(a, "*", b, a * b)


def mul_digits(a_range: tuple[int, int], b_range: tuple[int, int]):
    """a × b with each factor drawn from its range, e.g. 2-digit × 1-digit."""
    def gen(rng):
        a, b = rng.randint(*a_range), rng.randint(*b_range)
        return arith(a, "*", b, a * b)
    return gen
