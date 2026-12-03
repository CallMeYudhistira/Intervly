"""Pengujian unit untuk modul intervly.parser."""

import pytest
import sympy as sp

from intervly.parser import (
    AbsNode,
    BinOpNode,
    NumberNode,
    ParseError,
    RootNode,
    UnaryNode,
    VarNode,
    parse_inequality,
)


def test_parse_basic_linear_and_unicode_ops():
    parsed = parse_inequality("3x − 2 ≥ 4")
    assert parsed.operators == [">="]
    assert parsed.var_name == "x"
    assert len(parsed.expressions) == 2

    parsed2 = parse_inequality("-2x + 4 > 0")
    assert parsed2.operators == [">"]


def test_parse_multiple_and_nested_absolute_values():
    p_multi = parse_inequality("|x - 1| + |x + 2| < 5")
    assert isinstance(p_multi.expressions[0], BinOpNode)
    assert isinstance(p_multi.expressions[0].left, AbsNode)
    assert isinstance(p_multi.expressions[0].right, AbsNode)

    p_nested = parse_inequality("||x - 2| - 3| <= 1")
    outer = p_nested.expressions[0]
    assert isinstance(outer, AbsNode)
    assert isinstance(outer.inner, BinOpNode)
    assert isinstance(outer.inner.left, AbsNode)

    p_nested_mul = parse_inequality("|2|x + 1| - 4| > 2")
    outer2 = p_nested_mul.expressions[0]
    assert isinstance(outer2, AbsNode)
    assert isinstance(outer2.inner, BinOpNode)
    mul_part = outer2.inner.left
    assert isinstance(mul_part, BinOpNode) and mul_part.op == "*"
    assert isinstance(mul_part.right, AbsNode)

    p_adj = parse_inequality("|x - 1||x + 2| >= 0")
    assert isinstance(p_adj.expressions[0], BinOpNode)
    assert p_adj.expressions[0].op == "*"


def test_parse_fractions_powers_and_roots():
    p_frac = parse_inequality("frac(x + 1, x - 2) >= pecahan(1, 2)")
    assert isinstance(p_frac.expressions[0], BinOpNode) and p_frac.expressions[0].op == "/"
    assert isinstance(p_frac.expressions[1], BinOpNode) and p_frac.expressions[1].op == "/"

    p_pow = parse_inequality("x² - 2^3 <= -x^2")
    rhs = p_pow.expressions[1]
    # -x^2 harus bermakna -(x^2), bukan (-x)^2
    assert isinstance(rhs, UnaryNode) and rhs.op == "-"
    assert isinstance(rhs.operand, BinOpNode) and rhs.operand.op == "^"

    p_root = parse_inequality("√(2(x + 1)) + akar(x - 1, 3) < ∛8")
    lhs = p_root.expressions[0]
    assert isinstance(lhs, BinOpNode)
    assert isinstance(lhs.left, RootNode) and lhs.left.degree == 2
    assert isinstance(lhs.right, RootNode) and lhs.right.degree == 3
    assert isinstance(p_root.expressions[1], RootNode) and p_root.expressions[1].degree == 3


def test_parse_chained_inequality():
    p = parse_inequality("-3 < 2x + 1 <= 7")
    assert p.operators == ["<", "<="]
    assert len(p.expressions) == 3

    p2 = parse_inequality("1 ≤ |x - 2| < 4")
    assert p2.operators == ["<=", "<"]
    assert isinstance(p2.expressions[1], AbsNode)


def test_parse_decimal_exact_rational():
    p = parse_inequality("0.5x - 1.25 >= 0")
    lhs = p.expressions[0]
    assert isinstance(lhs, BinOpNode)
    mul = lhs.left
    assert isinstance(mul, BinOpNode)
    assert isinstance(mul.left, NumberNode)
    assert mul.left.value == sp.Rational(1, 2)


@pytest.mark.parametrize(
    "bad_input",
    [
        "",
        "   ",
        "3x - 2 = 4",
        "3x - 2",
        "|x - 2 < 3",
        "(x + 1 >= 0",
        "2x + 3y < 5",
        "3x - 2 => 4",
        "akar(x, 1) < 2",
        ">= 4",
    ],
)
def test_parse_errors_friendly(bad_input: str):
    with pytest.raises(ParseError):
        parse_inequality(bad_input)
