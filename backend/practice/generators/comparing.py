"""Comparing whole numbers with <, >, =."""
from ..problem import Problem
from .common import compare_symbol


def compare_numbers(limit: int):
    def gen(rng) -> Problem:
        a = rng.randint(0, limit)
        b = a if rng.random() < 0.1 else rng.randint(0, limit)
        return Problem(
            prompt=f"{a} ○ {b}",          # "47 ○ 52"
            answer=compare_symbol(a, b),
            parts={"kind": "compare", "a": str(a), "b": str(b)},
        )
    return gen
