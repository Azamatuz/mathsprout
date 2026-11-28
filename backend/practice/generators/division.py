"""Division: facts (grade 3), with remainders (4), 2-digit divisors (5)."""
from ..problem import Problem
from .common import arith


def div_facts(rng):
    divisor = rng.randint(1, 10)
    quotient = rng.randint(0, 10)
    return arith(divisor * quotient, "/", divisor, quotient)


def div_with_remainder(rng):
    """Grade 4: '47 ÷ 5 = ?' answered as '9 R 2' (remainder is never 0)."""
    d = rng.randint(2, 9)
    q = rng.randint(10, 120)
    r = rng.randint(1, d - 1)
    a = d * q + r
    return Problem(prompt=f"{a} \u00f7 {d} = ?", answer=f"{q} R {r}",
                   parts={"kind": "divrem", "a": a, "b": d})


def div_2digit_divisor(rng):
    """Grade 5: 3- and 4-digit numbers divided by a 2-digit number, even."""
    d = rng.randint(11, 49)
    q = rng.randint(12, 99)
    return arith(d * q, "/", d, q)
