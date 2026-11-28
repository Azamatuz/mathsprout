"""Addition (and the mixed add/subtract within 1000 skill)."""
from ..problem import Problem
from .common import arith


def add_within(limit: int, min_sum: int = 1):
    """a + b with the sum between min_sum and limit."""
    def gen(rng) -> Problem:
        total = rng.randint(min_sum, limit)
        a = rng.randint(0, total)
        return arith(a, "+", total - a, total)
    return gen


def missing_addend(rng) -> Problem:
    """'7 + ? = 12' within 20."""
    total = rng.randint(5, 20)
    a = rng.randint(0, total)
    return Problem(
        prompt=f"{a} + ? = {total}",
        answer=str(total - a),
        parts={"kind": "missing", "a": a, "op": "+", "total": total},
    )


def add_tens(rng) -> Problem:
    """'30 + 40': two multiples of ten, sum at most 100."""
    a = rng.randint(1, 9)
    b = rng.randint(1, 10 - a)
    return arith(10 * a, "+", 10 * b, 10 * (a + b))


def add_2digit(regroup: bool):
    """2-digit + 2-digit, sum < 100, with or without carrying from the ones."""
    def gen(rng) -> Problem:
        while True:
            a, b = rng.randint(10, 89), rng.randint(10, 89)
            carries = a % 10 + b % 10 >= 10
            if a + b <= 99 and carries == regroup:
                return arith(a, "+", b, a + b)
    return gen


def add_3digit(rng) -> Problem:
    """3-digit + 3-digit, sum < 1000 (regrouping allowed)."""
    a = rng.randint(100, 899)
    b = rng.randint(100, 999 - a)
    return arith(a, "+", b, a + b)


def add_sub_within_1000(rng) -> Problem:
    """Either a + b <= 1000 or a - b >= 0, with a 3-digit first number."""
    if rng.random() < 0.5:
        a = rng.randint(100, 900)
        b = rng.randint(10, 1000 - a)
        return arith(a, "+", b, a + b)
    a = rng.randint(100, 999)
    b = rng.randint(10, a)
    return arith(a, "-", b, a - b)


def addsub_multidigit(rng) -> Problem:
    """Grade 4: 4- and 5-digit addition or subtraction (regrouping allowed)."""
    if rng.random() < 0.5:
        a, b = rng.randint(1000, 99999), rng.randint(1000, 99999)
        return arith(a, "+", b, a + b)
    a = rng.randint(2000, 99999)
    b = rng.randint(1000, a)
    return arith(a, "-", b, a - b)
