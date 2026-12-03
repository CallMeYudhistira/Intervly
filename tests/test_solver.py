"""Pengujian unit untuk mesin penyelesaian pertidaksamaan intervly.solver."""

import pytest
import sympy as sp

from intervly.parser import parse_inequality
from intervly.solver import SolveError, solve_inequality


def _solve_set(expr: str) -> sp.Set:
    return solve_inequality(parse_inequality(expr)).solution_set


def test_mandatory_specification_cases():
    # Contoh dan kasus uji wajib dari specification.md
    assert _solve_set("3x - 2 >= 4") == sp.Interval(2, sp.oo)
    assert _solve_set("|x - 2| < 3") == sp.Interval.open(-1, 5)
    assert _solve_set("|2x + 1| >= 5") == sp.Union(
        sp.Interval(-sp.oo, -3), sp.Interval(2, sp.oo)
    )
    assert _solve_set("|x + 1| < -2") == sp.EmptySet
    assert _solve_set("|x + 1| >= -2") == sp.S.Reals
    assert _solve_set("-2x + 4 > 0") == sp.Interval.open(-sp.oo, 2)


def test_step_by_step_requirements():
    # Wajib menampilkan pemecahan dua kasus: u dan -(u)
    res_abs_lt = solve_inequality(parse_inequality("|x - 2| < 3"))
    joined_lt = "\n".join(res_abs_lt.steps)
    assert "+(x - 2)" in joined_lt
    assert "-(x - 2)" in joined_lt
    assert "IRISAN" in joined_lt

    res_abs_ge = solve_inequality(parse_inequality("|2x + 1| >= 5"))
    joined_ge = "\n".join(res_abs_ge.steps)
    assert "+(2x + 1)" in joined_ge
    assert "-(2x + 1)" in joined_ge
    assert "GABUNGAN" in joined_ge

    # Wajib menandai pembalikan arah saat dibagi bilangan negatif
    res_neg = solve_inequality(parse_inequality("-2x + 4 > 0"))
    joined_neg = "\n".join(res_neg.steps).lower()
    assert "berbalik" in joined_neg


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        # Kasus khusus linear
        ("0x + 5 > 2", sp.S.Reals),
        ("0x + 1 > 5", sp.EmptySet),
        ("2(x - 1) + 3 < 2x + 5", sp.S.Reals),
        ("2(x - 1) + 5 < 2x + 3", sp.EmptySet),
        # Kasus batas harga mutlak di c = 0
        ("|x - 2| <= 0", sp.FiniteSet(2)),
        ("|x - 2| < 0", sp.EmptySet),
        ("|x - 2| > 0", sp.Union(sp.Interval.open(-sp.oo, 2), sp.Interval.open(2, sp.oo))),
        ("|x - 2| >= 0", sp.S.Reals),
        # Harga mutlak dengan isolasi & pengali negatif
        ("2|3x - 1| - 4 < 6", sp.Interval.open(sp.Rational(-4, 3), 2)),
        ("-|x + 2| + 1 >= -3", sp.Interval(-6, 2)),
        ("|2x - 1| <= x + 3", sp.Interval(sp.Rational(-2, 3), 4)),
        # Harga mutlak majemuk dan bersarang
        ("|x - 1| + |x + 2| < 5", sp.Interval.open(-3, 2)),
        ("|x - 1| - |x + 2| >= 1", sp.Interval(-sp.oo, -1)),
        ("||x - 2| - 3| <= 1", sp.Union(sp.Interval(-2, 0), sp.Interval(4, 6))),
        (
            "|2|x + 1| - 4| > 2",
            sp.Union(
                sp.Interval.open(-sp.oo, -4),
                sp.Interval.open(-2, 0),
                sp.Interval.open(2, sp.oo),
            ),
        ),
        (
            "|(x - 1)/(x + 2)| <= 3",
            sp.Union(
                sp.Interval(-sp.oo, sp.Rational(-7, 2)),
                sp.Interval(sp.Rational(-5, 4), sp.oo),
            ),
        ),
        # Mutlak non-linear
        (
            "|x^2 - 4| <= 3",
            sp.Union(sp.Interval(-sp.sqrt(7), -1), sp.Interval(1, sp.sqrt(7))),
        ),
        ("|x^2 - 4| >= x + 2", sp.Union(sp.Interval(-sp.oo, 1), sp.Interval(3, sp.oo))),
        # Pecahan bilangan dan pecahan rasional
        ("(1/2)x - 3/4 <= (2/3)x + 1", sp.Interval(sp.Rational(-21, 2), sp.oo)),
        ("(x + 1)/(x - 2) >= 0", sp.Union(sp.Interval(-sp.oo, -1), sp.Interval.open(2, sp.oo))),
        ("(x^2 - 4)/(x - 2) > 0", sp.Union(sp.Interval.open(-2, 2), sp.Interval.open(2, sp.oo))),
        ("1/(|x| - 2) > 0", sp.Union(sp.Interval.open(-sp.oo, -2), sp.Interval.open(2, sp.oo))),
        # Akar kuadrat dan akar ganjil
        ("sqrt(2x - 1) >= x - 2", sp.Interval(sp.Rational(1, 2), 5)),
        ("sqrt(x + 2)/(x - 1) >= 0", sp.Union(sp.FiniteSet(-2), sp.Interval.open(1, sp.oo))),
        ("sqrt(x - 1) + sqrt(1 - x) >= 0", sp.FiniteSet(1)),
        ("sqrt(x - 1) + sqrt(1 - x) > 0", sp.EmptySet),
        ("sqrt(x)^2 < 4", sp.Interval.Ropen(0, 4)),
        ("akar(x - 1, 3) <= 2", sp.Interval(-sp.oo, 9)),
        ("cbrt(x - 1) >= -2", sp.Interval(-7, sp.oo)),
        ("x^(1/3) < -1", sp.Interval.open(-sp.oo, -1)),
        # Kuadrat, pangkat, eksponensial, berantai
        ("x^2 - 5x + 6 > 0", sp.Union(sp.Interval.open(-sp.oo, 2), sp.Interval.open(3, sp.oo))),
        ("x² - 2 >= 0", sp.Union(sp.Interval(-sp.oo, -sp.sqrt(2)), sp.Interval(sp.sqrt(2), sp.oo))),
        ("-3 < 2x + 1 <= 7", sp.Interval.Lopen(-2, 3)),
        ("1 <= |x - 2| < 4", sp.Union(sp.Interval.Lopen(-2, 1), sp.Interval.Ropen(3, 6))),
        ("2^x < 8", sp.Interval.open(-sp.oo, 3)),
    ],
)
def test_complex_and_edge_cases(expr: str, expected: sp.Set):
    assert _solve_set(expr) == expected


def test_constant_zero_division_raises_solve_error():
    with pytest.raises(SolveError):
        solve_inequality(parse_inequality("1/0 > 2"))
