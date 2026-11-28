"""Ratios, percents, GCF and LCM (grades 6-7)."""
from math import gcd, lcm

from ..problem import Problem

PERCENTS = [5, 10, 15, 20, 25, 30, 40, 50, 60, 75, 80, 90]


def ratio_missing(rng) -> Problem:
    """'3 : 4 = 9 : ?' (the blank can be in any of the four places)."""
    a, b, k = rng.randint(1, 12), rng.randint(1, 12), rng.randint(2, 9)
    terms = [a, b, a * k, b * k]
    blank = rng.randrange(4)
    shown = [None if i == blank else t for i, t in enumerate(terms)]
    t = ["?" if v is None else str(v) for v in shown]
    return Problem(prompt=f"{t[0]} : {t[1]} = {t[2]} : {t[3]}", answer=str(terms[blank]),
                   parts={"kind": "ratio", "terms": shown})


def percent_of(rng) -> Problem:
    """'25% of 80 = ?' with a whole-number answer."""
    p = rng.choice(PERCENTS)
    step = 100 // gcd(p, 100)
    n = step * rng.randint(1, max(1, 400 // step))
    return Problem(prompt=f"{p}% of {n} = ?", answer=str(n * p // 100),
                   parts={"kind": "percent", "p": p, "n": n})


def percent_change(rng) -> Problem:
    """'Increase 80 by 25%.' with a whole-number answer."""
    p = rng.choice([5, 10, 15, 20, 25, 30, 40, 50, 75])
    up = rng.random() < 0.5
    step = 100 // gcd(p, 100)
    n = step * rng.randint(max(1, 20 // step), max(1, 500 // step))
    result = n * (100 + p if up else 100 - p) // 100
    return Problem(prompt=f"{'Increase' if up else 'Decrease'} {n} by {p}%.", answer=str(result),
                   parts={"kind": "percent_change", "n": n, "p": p, "up": up})


def gcf_lcm(rng) -> Problem:
    if rng.random() < 0.5:
        g = rng.randint(2, 12)
        m, n = rng.sample(range(1, 9), 2)
        a, b = g * m, g * n
        return Problem(prompt=f"GCF of {a} and {b} = ?", answer=str(gcd(a, b)),
                       parts={"kind": "gcf", "a": a, "b": b})
    a, b = rng.sample(range(2, 16), 2)
    return Problem(prompt=f"LCM of {a} and {b} = ?", answer=str(lcm(a, b)),
                   parts={"kind": "lcm", "a": a, "b": b})
