"""The lesson calculator: safe evaluation and keypad behaviour."""
import pytest

from frontend import calculator as C


@pytest.mark.parametrize("expr,want", [("1+2", 3), ("2×3+4", 10), ("10÷4", 2.5), ("(1+2)×3", 9), ("1,000×1.05", 1050),
                                        ("2^10", 1024), ("-5+8", 3), ("100−30", 70), ("0.1+0.2", 0.3)])
def test_evaluate(expr, want):
    assert C.evaluate(expr) == pytest.approx(want)


@pytest.mark.parametrize("bad", ["", "1/0", "1+", "abs(3)", "__import__('os')", "2**9999", "1;2", "a+b", "10 10 +"])
def test_evaluate_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        C.evaluate(bad)


def test_percent_works_like_a_pocket_calculator():
    assert C.evaluate(C._percent("200×5%")) == pytest.approx(10)
    assert C.evaluate(C._percent("50%")) == pytest.approx(0.5)


def test_fmt():
    assert C.fmt(1234567.0) == "1,234,567"
    assert C.fmt(2.5) == "2.5"
    assert C.fmt(1 / 3) == "0.333333"
