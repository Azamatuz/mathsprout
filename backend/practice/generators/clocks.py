"""Telling time on an analog clock (the UI draws the clock from `parts`)."""
from ..problem import Problem


def time_to_5_minutes(rng) -> Problem:
    hour = rng.randint(1, 12)
    minute = rng.randrange(0, 60, 5)
    return Problem(
        prompt="What time does the clock show?",
        answer=f"{hour}:{minute:02d}",
        parts={"kind": "clock", "hour": hour, "minute": minute},
    )
