"""Helpers shared by the generator modules."""
from ..problem import Problem

# ASCII op codes live in `parts`; the printable prompt uses proper symbols.
SYMBOL = {"+": "+", "-": "−", "*": "×", "/": "÷"}


def arith(a: int, op: str, b: int, answer: int | str) -> Problem:
    """`a op b = ?` - drawn horizontally or as stacked columns depending on layout."""
    return Problem(
        prompt=f"{a} {SYMBOL[op]} {b} = ?",
        answer=str(answer),
        parts={"kind": "arith", "a": a, "op": op, "b": b},
    )


def compare_symbol(a, b) -> str:
    return "<" if a < b else ">" if a > b else "="
