"""Subtraction. Results are never negative in these grades."""
from .common import arith


def sub_within(limit: int, min_first: int = 1):
    def gen(rng):
        a = rng.randint(min_first, limit)
        b = rng.randint(0, a)
        return arith(a, "-", b, a - b)
    return gen


def sub_2digit(regroup: bool):
    """2-digit - 2-digit, with or without borrowing from the tens."""
    def gen(rng):
        while True:
            a = rng.randint(20, 99)
            b = rng.randint(10, a - 1)
            borrows = a % 10 < b % 10
            if borrows == regroup:
                return arith(a, "-", b, a - b)
    return gen
