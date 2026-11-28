"""Counting: count objects, which number is bigger, skip counting."""
from ..problem import Problem

EMOJI = ["\U0001F34E", "⭐", "\U0001F41F", "\U0001F338", "\U0001F697", "\U0001F388", "\U0001F41E", "\U0001F36A"]
#        apple          star      fish          blossom       car           balloon       ladybug       cookie


def count_objects(rng) -> Problem:
    n = rng.randint(1, 20)
    emoji = rng.choice(EMOJI)
    return Problem(
        prompt=f"How many? {emoji * n}",
        answer=str(n),
        parts={"kind": "count", "emoji": emoji, "count": n},
    )


def which_is_bigger(rng) -> Problem:
    a, b = rng.sample(range(0, 11), 2)
    return Problem(
        prompt=f"Which is bigger: {a} or {b}?",
        answer=str(max(a, b)),
        parts={"kind": "choose", "options": [a, b]},
    )


def skip_count(rng) -> Problem:
    """Five numbers counting by 2, 5 or 10 with one blank: '5, 10, 15, ?, 25'."""
    step = rng.choice([2, 5, 10])
    max_start = {2: 40, 5: 15, 10: 15}[step]          # in steps; keeps numbers below 200
    start = step * rng.randint(0, max_start)
    items = [start + step * i for i in range(5)]
    blank = rng.randint(1, 4)
    shown = [None if i == blank else v for i, v in enumerate(items)]
    text = ", ".join("?" if v is None else str(v) for v in shown)
    return Problem(prompt=text, answer=str(items[blank]), parts={"kind": "sequence", "items": shown})
