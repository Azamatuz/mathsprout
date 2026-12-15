"""Table-driven accept/reject tests for every answer type."""
import pytest

from practice.checking import evaluate, format_money

# (answer_type, expected canonical answer, typed answer)
ACCEPT = [
    # int
    ("int", "7", "7"), ("int", "7", "007"), ("int", "7", " 7 "), ("int", "7", "+7"),
    ("int", "1234", "1,234"), ("int", "1234", "1 234"), ("int", "1234", "1 234"),
    ("int", "0", "0"), ("int", "0", "000"), ("int", "1000000", "1,000,000"),
    # integer (negatives)
    ("integer", "-5", "-5"), ("integer", "-5", "−5"), ("integer", "-5", "– 5"),
    ("integer", "12", "12"),
    # decimal
    ("decimal", "0.5", "0.5"), ("decimal", "0.5", "0.50"), ("decimal", "0.5", ".5"),
    ("decimal", "0.5", "0,5"), ("decimal", "3.5", "3,5"), ("decimal", "3", "3"),
    ("decimal", "3", "3.0"), ("decimal", "-1.25", "−1.25"), ("decimal", "1250", "1,250"),
    ("decimal", "1234.5", "1,234.5"), ("decimal", "1234.5", "1 234,5"),
    # fraction
    ("fraction", "1/2", "1/2"), ("fraction", "1/2", "2/4"), ("fraction", "1/2", " 1 / 2 "),
    ("fraction", "2", "4/2"), ("fraction", "2", "2"), ("fraction", "-3/4", "-3/4"),
    ("fraction", "-3/4", "3/-4"), ("fraction", "7/8", "7/8"), ("fraction", "5/3", "10/6"),
    # mixed
    ("mixed", "3/2", "1 1/2"), ("mixed", "3/2", "3/2"), ("mixed", "3/2", "1.5"),
    ("mixed", "3/2", "6/4"), ("mixed", "-11/4", "-2 3/4"), ("mixed", "2", "2"),
    # remainder
    ("remainder", "12 R 3", "12 R 3"), ("remainder", "12 R 3", "12r3"),
    ("remainder", "12 R 3", "12 r 3"), ("remainder", "12 R 3", "12R3"),
    ("remainder", "12 R 0", "12"), ("remainder", "12 R 0", "12 r 0"),
    # equation
    ("equation", "5", "5"), ("equation", "5", "x=5"), ("equation", "5", "x = 5"),
    ("equation", "5", "X = 5"), ("equation", "5", "5 = x"), ("equation", "x = 5", "5"),
    ("equation", "-3", "y = -3"), ("equation", "1/2", "x = 2/4"), ("equation", "1/2", "0.5"),
    # expression_value
    ("expression_value", "19", "19"), ("expression_value", "1/4", "0.25"),
    # comparison
    ("comparison", "<", "<"), ("comparison", ">", ">"), ("comparison", "=", "="),
    ("comparison", "=", "=="), ("comparison", "<", " < "), ("comparison", "<", "＜"),
    # time
    ("time", "3:25", "3:25"), ("time", "3:25", "03:25"), ("time", "3:25", "3h25"),
    ("time", "3:25", "3:25 pm"), ("time", "3:25", "15:25"), ("time", "12:00", "12:00"),
    ("time", "12:00", "0:00"), ("time", "9:05", "9:05"),
    # money
    ("money", "$1.25", "$1.25"), ("money", "$1.25", "1.25"), ("money", "$1.25", "125¢"),
    ("money", "$1.25", "125 cents"), ("money", "$1.25", "125c"), ("money", "$1.25", "1,25 $"),
    ("money", "$1.20", "1.2"), ("money", "85¢", "85¢"), ("money", "85¢", "85"),
    ("money", "85¢", "0.85"), ("money", "85¢", "$.85"), ("money", "85¢", "85 cents"),
    ("money", "$2.00", "2"), ("money", "$2.00", "$2"), ("money", "$2.00", "200¢"),
    ("money", "$2.00", "2.00"), ("money", "5¢", "5"), ("money", "1¢", "1 cent"),
    # what the cash-register input sends
    ("money", "$0.85", "0.85"), ("money", "$0.05", "0.05"), ("money", "$1.25", "1.25"),
    ("money", "$12.50", "12.50"), ("money", "$0.85", "85"), ("money", "$2.00", "2.00"),
]

ACCEPT += [
    ("integer", "-5", "- 5"), ("mixed", "13/12", "1 1/12"), ("mixed", "11/12", "11 / 12"),
    ("expression_value", "-10.6", "−10.6"), ("equation", "-24", "x = −24"),
]

REJECT = [
    # a space inside a number is not ignored (only thousands groups like "1 234")
    ("mixed", "11/12", "1 1/12"), ("fraction", "11/12", "1 1/12"), ("int", "12", "1 2"),
    ("decimal", "35", "3 5"), ("expression_value", "11/12", "1 1/12"),
    ("int", "7", "8"), ("int", "7", "7.0"), ("int", "7", "seven"), ("int", "7", "7a"),
    ("int", "7", "--7"), ("int", "1234", "12,34"), ("int", "12", "1 2 3"),
    ("integer", "-5", "5"), ("integer", "5", "-5"),
    ("decimal", "0.5", "5"), ("decimal", "0.5", "0.05"), ("decimal", "0.5", "1/2"),
    ("decimal", "0.5", "0..5"), ("decimal", "3.5", "3,5,0"),
    ("fraction", "1/2", "1/3"), ("fraction", "1/2", "1/0"), ("fraction", "1/2", "0.5"),
    ("fraction", "1/2", "1//2"), ("fraction", "1/2", "/2"),
    ("mixed", "3/2", "1 1/3"), ("mixed", "3/2", "11/2"), ("mixed", "3/2", "1 1/0"),
    ("remainder", "12 R 3", "12"), ("remainder", "12 R 3", "12 R 4"), ("remainder", "12 R 3", "13 R 3"),
    ("remainder", "12 R 3", "12.3"),
    ("equation", "5", "x=6"), ("equation", "5", "x=5=x"), ("equation", "5", "xx=5"),
    ("comparison", "<", ">"), ("comparison", "<", "="), ("comparison", "<", "less"),
    ("comparison", "<", "<<"),
    ("time", "3:25", "3:20"), ("time", "3:25", "4:25"), ("time", "3:25", "325"),
    ("time", "3:25", "3:5"), ("time", "3:25", "3:65"), ("time", "3:25", "25:25"),
    ("money", "$1.25", "1.20"), ("money", "$1.25", "125"), ("money", "$1.25", "12.5¢"),
    ("money", "$1.25", "$$1.25"), ("money", "85¢", "$85"), ("money", "85¢", "8500"),
    ("money", "85¢", "85 dollars"), ("money", "$2.00", "20"), ("money", "$2.00", "$"),
]


@pytest.mark.parametrize("answer_type,expected,given", ACCEPT)
def test_accepts(answer_type, expected, given):
    result = evaluate(given, expected, answer_type)
    assert result.correct, f"{given!r} should be accepted for {expected!r} ({answer_type})"
    assert not result.skipped


@pytest.mark.parametrize("answer_type,expected,given", REJECT)
def test_rejects(answer_type, expected, given):
    result = evaluate(given, expected, answer_type)
    assert not result.correct, f"{given!r} should be rejected for {expected!r} ({answer_type})"
    assert not result.skipped


@pytest.mark.parametrize("given", ["", "   ", None, " "])
@pytest.mark.parametrize("answer_type,expected", [("int", "7"), ("money", "85¢"), ("time", "3:25")])
def test_empty_is_skipped_and_incorrect(given, answer_type, expected):
    result = evaluate(given, expected, answer_type)
    assert result.skipped and not result.correct


def test_fraction_require_simplest():
    assert evaluate("1/2", "1/2", "fraction", require_simplest=True).correct
    r = evaluate("2/4", "1/2", "fraction", require_simplest=True)
    assert not r.correct and r.feedback == "not_simplified"
    # A wrong value gets no "simplify" hint.
    assert evaluate("2/6", "1/2", "fraction", require_simplest=True).feedback is None


def test_unknown_answer_type():
    with pytest.raises(ValueError):
        evaluate("1", "1", "nope")


@pytest.mark.parametrize("cents,text", [(0, "$0.00"), (5, "$0.05"), (99, "$0.99"), (100, "$1.00"),
                                        (104, "$1.04"), (260, "$2.60"), (1234, "$12.34")])
def test_format_money(cents, text):
    assert format_money(cents) == text


@pytest.mark.parametrize("given,expected,ok", [
    ("12.56", "12.56", True), ("12.56 cm", "12.56", True), ("12,56 cm", "12.56", True),
    ("120°", "120", True), ("120 degrees", "120", True), ("120 deg", "120", True),
    ("13.5", "13.5", True), ("13 1/2", "13.5", True), ("27/2", "13.5", True),
    ("12.5", "12.56", False), ("12.56 m", "12.56", False), ("120 cm2", "120", False),
])
def test_measure_answers_allow_units_and_fractions(given, expected, ok):
    """Circles and data sets: kids may type the unit, or a median of 13.5 as 13 1/2."""
    assert evaluate(given, expected, "measure").correct is ok
