"""Expressions, equations and exponents (grades 5-8)."""
from decimal import Decimal

from ..problem import Problem
from .fmt import DIVIDE, MINUS, TIMES, dec_text, expr, neg


def _signed(n: int) -> str:
    """' + 4' / ' − 4' for joining a term onto an expression."""
    return f" + {n}" if n >= 0 else f" {MINUS} {abs(n)}"


def _coef(a: int) -> str:
    """3 -> '3x', 1 -> 'x', -1 -> '−x', -4 -> '−4x'."""
    return "x" if a == 1 else f"{MINUS}x" if a == -1 else f"{neg(a)}x"


def order_of_operations(rng) -> Problem:
    """No exponents; results are whole numbers >= 0."""
    t = rng.randrange(7)
    a, b, c, d = (rng.randint(2, 9) for _ in range(4))
    if t == 0:
        a = rng.randint(1, 20)
        return expr(f"{a} + {b} {TIMES} {c}", str(a + b * c))
    if t == 1:
        c = rng.randint(1, a * b)
        return expr(f"{a} {TIMES} {b} {MINUS} {c}", str(a * b - c))
    if t == 2:
        return expr(f"({a} + {b}) {TIMES} {c}", str((a + b) * c))
    if t == 3:
        b, c = max(b, c) + 1, min(b, c)
        return expr(f"{a} {TIMES} ({b} {MINUS} {c})", str(a * (b - c)))
    if t == 4:
        k = rng.randint(2, 9)
        return expr(f"{b * k} {DIVIDE} {b} + {c}", str(k + c))
    if t == 5:
        k = rng.randint(1, 9)
        return expr(f"({a + c * k} {MINUS} {a}) {DIVIDE} {c}", str(k))
    d = rng.randint(1, a + b * c)
    return expr(f"{a} + {b} {TIMES} {c} {MINUS} {d}", str(a + b * c - d))


def evaluate_expression(rng) -> Problem:
    """'Find 3x + 4 when x = 5.'"""
    x = rng.randint(1, 10)
    a, b = rng.randint(2, 9), rng.randint(1, 20)
    forms = [(f"{a}x + {b}", a * x + b), (f"{a}(x + {b})", a * (x + b)), (f"{b} + {a}x", b + a * x)]
    if a * x >= b:
        forms.append((f"{a}x {MINUS} {b}", a * x - b))
    text, value = rng.choice(forms)
    return Problem(
        prompt=f"Find {text} when x = {x}.",
        answer=str(value),
        parts={"kind": "evaluate", "expr": text, "x": x},
    )


def powers(rng) -> Problem:
    base = rng.randint(2, 10)
    exp = rng.randint(0, {2: 10, 3: 6, 10: 6}.get(base, 4))
    return expr(f"{base}^{exp}", str(base ** exp))


def one_step_equation(rng) -> Problem:
    x = rng.randint(-12, 12)
    form = rng.randrange(4)
    if form == 0:
        a = rng.randint(1, 20)
        text, solution = f"x + {a} = {neg(x + a)}", x
    elif form == 1:
        a = rng.randint(1, 20)
        text, solution = f"x {MINUS} {a} = {neg(x - a)}", x
    elif form == 2:
        a = rng.choice([n for n in range(-12, 13) if abs(n) >= 2])
        text, solution = f"{_coef(a)} = {neg(a * x)}", x
    else:
        a = rng.randint(2, 12)
        text, solution = f"x {DIVIDE} {a} = {neg(x)}", a * x
    return Problem(prompt=text, answer=str(solution), parts={"kind": "equation"})


def two_step_equation(rng) -> Problem:
    """'3x + 4 = 19' with a whole-number solution."""
    x = rng.randint(-10, 10)
    a = rng.choice([n for n in range(-9, 10) if abs(n) >= 2])
    b = rng.choice([n for n in range(-20, 21) if n != 0])
    return Problem(prompt=f"{_coef(a)}{_signed(b)} = {neg(a * x + b)}", answer=str(x),
                   parts={"kind": "equation"})


def multi_step_equation(rng) -> Problem:
    """'3(x − 2) + 4 = 2x + 9': variables on both sides, whole-number solution."""
    x = rng.randint(-10, 10)
    a = rng.randint(2, 6)
    p = rng.choice([n for n in range(-9, 10) if n != 0])
    c = rng.randint(-10, 10)
    d = rng.choice([n for n in range(1, 10) if n != a])
    e = a * (x + p) + c - d * x
    left = f"{a}(x{_signed(p)})" + (_signed(c) if c else "")
    right = _coef(d) + (_signed(e) if e else "")
    return Problem(prompt=f"{left} = {right}", answer=str(x), parts={"kind": "equation"})


def exponent_rules(rng) -> Problem:
    """'2^3 × 2^4 = 2^?' — answer the exponent."""
    b = rng.randint(2, 9)
    mode = rng.randrange(3)
    if mode == 0:
        m, n = rng.randint(1, 9), rng.randint(1, 9)
        text, answer = f"{b}^{m} {TIMES} {b}^{n}", m + n
    elif mode == 1:
        m = rng.randint(3, 12)
        n = rng.randint(1, m - 1)
        text, answer = f"{b}^{m} {DIVIDE} {b}^{n}", m - n
    else:
        m, n = rng.randint(2, 5), rng.randint(2, 5)
        text, answer = f"({b}^{m})^{n}", m * n
    return Problem(prompt=f"{text} = {b}^?", answer=str(answer), parts={"kind": "exp_rule"})


def squares_and_roots(rng) -> Problem:
    n = rng.randint(1, 20)
    if rng.random() < 0.5:
        return expr(f"{n}^2", str(n * n))
    return Problem(prompt=f"√{n * n} = ?", answer=str(n), parts={"kind": "sqrt"})


def scientific_notation(rng) -> Problem:
    """Either '4.5 × 10^4 = ?' (write it out) or '45000 = 4.5 × 10^?'."""
    m = Decimal(rng.randint(11, 99)) / 10
    e = rng.choice([-4, -3, -2, -1, 2, 3, 4, 5, 6])
    standard = dec_text(m.scaleb(e))
    power = f"10^{neg(e)}"
    if rng.random() < 0.5:
        return Problem(prompt=f"{dec_text(m)} {TIMES} {power} = ?", answer=standard,
                       parts={"kind": "expr"}, answer_type="decimal")
    return Problem(prompt=f"{standard} = {dec_text(m)} {TIMES} 10^?", answer=str(e),
                   parts={"kind": "sci_exp"}, answer_type="integer")
