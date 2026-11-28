"""Place value: rounding."""
from ..problem import Problem


def round_10_100(rng) -> Problem:
    """Round a 3-digit number to the nearest 10 or 100 (5 rounds up)."""
    place = rng.choice([10, 100])
    n = rng.randint(100, 999)
    answer = (n + place // 2) // place * place
    return Problem(
        prompt=f"Round {n} to the nearest {place}.",
        answer=str(answer),
        parts={"kind": "round", "n": n, "place": place},
    )
