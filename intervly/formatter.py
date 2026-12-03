"""
Modul pemformatan hasil untuk Intervly.

Bertugas mengubah AST, ekspresi SymPy, bilangan eksak (pecahan/akar),
dan himpunan interval SymPy menjadi tampilan teks yang rapi dan mudah
dibaca di terminal (termasuk garis bilangan berbasis teks).
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Union

import sympy as sp

from intervly.parser import (
    AbsNode,
    BinOpNode,
    ConstNode,
    ExprNode,
    NumberNode,
    ParsedInequality,
    RootNode,
    UnaryNode,
    VarNode,
)

_SUPERSCRIPT_DIGITS = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
_SUBSCRIPT_DIGITS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")

_OP_DISPLAY = {
    "<": "<",
    "<=": "≤",
    ">": ">",
    ">=": "≥",
}


def format_op(op: str) -> str:
    """Mengubah operator ASCII (<=, >=) menjadi simbol matematika rapi (≤, ≥)."""
    return _OP_DISPLAY.get(op, op)


def _to_superscript(text: str) -> str:
    if all(ch in "0123456789-" for ch in text):
        return text.translate(_SUPERSCRIPT_DIGITS)
    return f"^({text})"


# ============================================================================
# Pemformatan AST (sesuai masukan pengguna sebelum disederhanakan)
# ============================================================================

def _precedence(node: ExprNode) -> int:
    if isinstance(node, BinOpNode):
        if node.op in ("+", "-"):
            return 1
        if node.op in ("*", "/"):
            return 2
        if node.op == "^":
            return 4
    if isinstance(node, UnaryNode):
        return 3
    return 5


def format_expr_ast(node: ExprNode) -> str:
    """Memformat AST ekspresi menjadi string matematika yang mudah dibaca."""
    if isinstance(node, NumberNode):
        if node.raw:
            return node.raw
        return format_sympy_number(node.value)

    if isinstance(node, ConstNode):
        return "π" if node.name == "pi" else node.name

    if isinstance(node, VarNode):
        return node.name

    if isinstance(node, UnaryNode):
        inner = format_expr_ast(node.operand)
        if _precedence(node.operand) < 3:
            inner = f"({inner})"
        return f"-{inner}" if node.op == "-" else inner

    if isinstance(node, AbsNode):
        return f"|{format_expr_ast(node.inner)}|"

    if isinstance(node, RootNode):
        inner = format_expr_ast(node.radicand)
        if node.degree == 2:
            if isinstance(node.radicand, (NumberNode, VarNode, ConstNode)):
                return f"√{inner}"
            return f"√({inner})"
        if node.degree == 3:
            return f"∛({inner})"
        return f"akar({inner}, {node.degree})"

    if isinstance(node, BinOpNode):
        left_s = format_expr_ast(node.left)
        right_s = format_expr_ast(node.right)

        if node.op in ("+", "-"):
            if isinstance(node.right, BinOpNode) and node.right.op in ("+", "-") and node.op == "-":
                right_s = f"({right_s})"
            return f"{left_s} {node.op} {right_s}"

        if node.op == "*":
            # Gunakan perkalian implisit rapi untuk koefisien * variabel / mutlak / akar / kurung
            if _precedence(node.left) < 2:
                left_s = f"({left_s})"
            if _precedence(node.right) < 2:
                right_s = f"({right_s})"

            can_omit_star = isinstance(
                node.left, (NumberNode, ConstNode)
            ) and isinstance(node.right, (VarNode, AbsNode, RootNode))
            if isinstance(node.left, BinOpNode) and node.left.op == "/" and isinstance(
                node.right, (VarNode, AbsNode, RootNode)
            ):
                left_s = f"({left_s})"
                can_omit_star = True
            if isinstance(node.right, BinOpNode) and node.right.op == "^" and isinstance(
                node.left, NumberNode
            ) and isinstance(node.right.left, VarNode):
                can_omit_star = True

            return f"{left_s}{right_s}" if can_omit_star else f"{left_s} · {right_s}"

        if node.op == "/":
            if _precedence(node.left) <= 1 or (
                isinstance(node.left, BinOpNode) and node.left.op == "/"
            ):
                left_s = f"({left_s})"
            if _precedence(node.right) <= 2:
                right_s = f"({right_s})"
            return f"{left_s}/{right_s}"

        if node.op == "^":
            if _precedence(node.left) < 4:
                left_s = f"({left_s})"
            if isinstance(node.right, NumberNode) and node.right.value.is_Integer:
                return f"{left_s}{_to_superscript(str(node.right.value))}"
            if isinstance(node.right, UnaryNode) and isinstance(
                node.right.operand, NumberNode
            ) and node.right.operand.value.is_Integer:
                sign = "-" if node.right.op == "-" else ""
                return f"{left_s}{_to_superscript(sign + str(node.right.operand.value))}"
            if _precedence(node.right) < 4:
                right_s = f"({right_s})"
            return f"{left_s}^{right_s}"

    return str(node)


def format_parsed_inequality(parsed: ParsedInequality) -> str:
    """Memformat pertidaksamaan lengkap (biasa atau berantai)."""
    pieces: list[str] = [format_expr_ast(parsed.expressions[0])]
    for op, expr in zip(parsed.operators, parsed.expressions[1:]):
        pieces.append(format_op(op))
        pieces.append(format_expr_ast(expr))
    return " ".join(pieces)


# ============================================================================
# Pemformatan Bilangan & Ekspresi SymPy
# ============================================================================

def exact_float(val: sp.Expr) -> float:
    """Mengonversi bilangan real SymPy menjadi float untuk pengurutan & plot."""
    if val is sp.oo:
        return math.inf
    if val is -sp.oo:
        return -math.inf
    return float(sp.N(val, 30))


def compare_exact(a: sp.Expr, b: sp.Expr) -> int:
    """
    Membandingkan dua bilangan real eksak:
    -1 jika a < b, 0 jika a == b, +1 jika a > b.
    """
    if a == b:
        return 0
    if a is -sp.oo or b is sp.oo:
        return -1
    if a is sp.oo or b is -sp.oo:
        return 1

    diff = a - b
    try:
        if diff.equals(0):
            return 0
    except Exception:
        pass

    num_diff = complex(sp.N(diff, 60))
    if abs(num_diff.real) > 1e-45:
        return -1 if num_diff.real < 0 else 1

    # Pengaman bila ekspresi radikal sangat dekat ke nol
    simplified = sp.simplify(diff)
    if simplified == 0 or simplified.equals(0):
        return 0
    num_high = float(sp.N(simplified, 120))
    if abs(num_high) < 1e-90:
        return 0
    return -1 if num_high < 0 else 1


def format_sympy_number(val: sp.Expr) -> str:
    """
    Memformat bilangan eksak SymPy (pecahan, akar, pi, tak hingga) dengan bersih.
    """
    if val is sp.oo:
        return "∞"
    if val is -sp.oo:
        return "-∞"
    if isinstance(val, sp.CRootOf):
        approx = float(val.evalf(6))
        return f"α({approx:.4g})"

    try:
        val = sp.nsimplify(val, rational=False) if isinstance(val, sp.Float) else val
    except Exception:
        pass

    if isinstance(val, sp.Integer):
        return str(int(val))
    if isinstance(val, sp.Rational):
        return f"{val.p}/{val.q}"

    # Rapikan ekspresi seperti 1/2 - sqrt(13)/2 menjadi (1 - √13)/2
    if val.has(sp.Add, sp.Mul, sp.Pow):
        val_together = sp.together(val)
        return _format_sympy_tree(val_together)

    return _format_sympy_tree(val)


def format_sympy_expr(expr: sp.Expr, var_name: str = "x") -> str:
    """Memformat ekspresi aljabar SymPy menjadi notasi matematika Unicode."""
    return _format_sympy_tree(expr)


def _format_sympy_tree(expr: sp.Expr) -> str:
    """Mengubah ekspresi SymPy menjadi string yang rapi."""
    if expr is sp.oo:
        return "∞"
    if expr is -sp.oo:
        return "-∞"
    if expr is sp.pi:
        return "π"
    if expr is sp.E:
        return "e"
    if isinstance(expr, sp.CRootOf):
        return f"α({float(expr.evalf(5)):.4g})"
    if isinstance(expr, sp.Integer):
        return str(int(expr))
    if isinstance(expr, sp.Rational):
        return f"{expr.p}/{expr.q}"
    if isinstance(expr, sp.Float):
        return f"{float(expr):.6g}"
    if isinstance(expr, sp.Symbol):
        return expr.name
    if isinstance(expr, sp.Abs):
        return f"|{_format_sympy_tree(expr.args[0])}|"

    if expr.func.__name__ == "RealRoot":
        radicand, degree = expr.args
        inner = _format_sympy_tree(radicand)
        if int(degree) == 2:
            if radicand.is_Atom:
                return f"√{inner}"
            return f"√({inner})"
        if int(degree) == 3:
            return f"∛({inner})"
        return f"akar({inner}, {int(degree)})"

    if isinstance(expr, sp.Pow):
        base, exp = expr.args
        # Akar kuadrat: base**(1/2)
        if exp == sp.Rational(1, 2):
            inner = _format_sympy_tree(base)
            return f"√{inner}" if base.is_Atom and not base.is_negative else f"√({inner})"
        # Akar kubik
        if exp == sp.Rational(1, 3):
            return f"∛({_format_sympy_tree(base)})"
        # Pecahan pangkat negatif sederhana 1 / x
        if exp == -1:
            den_s = _format_sympy_tree(base)
            if isinstance(base, (sp.Add, sp.Mul)):
                den_s = f"({den_s})"
            return f"1/{den_s}"
        if isinstance(exp, sp.Integer) and int(exp) < 0:
            den_s = _format_sympy_tree(base)
            if isinstance(base, (sp.Add, sp.Mul)):
                den_s = f"({den_s})"
            power_abs = -int(exp)
            sup = "" if power_abs == 1 else _to_superscript(str(power_abs))
            return f"1/{den_s}{sup}"

        base_s = _format_sympy_tree(base)
        if isinstance(base, (sp.Add, sp.Mul, sp.Pow)) or (
            isinstance(base, sp.Rational) and not base.is_Integer
        ) or base.is_negative:
            base_s = f"({base_s})"

        if isinstance(exp, sp.Integer):
            return f"{base_s}{_to_superscript(str(int(exp)))}"
        exp_s = _format_sympy_tree(exp)
        if isinstance(exp, (sp.Add, sp.Mul)) or (isinstance(exp, sp.Rational) and not exp.is_Integer):
            exp_s = f"({exp_s})"
        return f"{base_s}^{exp_s}"

    if isinstance(expr, sp.Mul):
        num, den = expr.as_numer_denom()
        if den != 1:
            num_s = _format_mul_plain(num)
            den_s = _format_sympy_tree(den)
            if isinstance(num, sp.Add):
                num_s = f"({num_s})"
            if isinstance(den, (sp.Add, sp.Mul)):
                den_s = f"({den_s})"
            return f"{num_s}/{den_s}"
        return _format_mul_plain(expr)

    if isinstance(expr, sp.Add):
        # Urutkan suku dari derajat variabel tertinggi ke konstanta
        def _term_order_key(t: sp.Expr) -> tuple[int, int, str]:
            syms = t.free_symbols
            if not syms:
                return (1, 0, "")
            sym = next(iter(syms))
            try:
                deg = sp.degree(t, sym)
                deg_val = -int(deg) if deg.is_number and deg.is_real else 0
            except Exception:
                deg_val = 0
            return (0, deg_val, str(t))

        terms = sorted(expr.args, key=_term_order_key)
        parts: list[str] = []
        for idx, term in enumerate(terms):
            is_neg = _starts_with_minus(term)
            abs_term = -term if is_neg else term
            term_s = _format_sympy_tree(abs_term)
            if idx == 0:
                parts.append(f"-{term_s}" if is_neg else term_s)
            else:
                parts.append(f" - {term_s}" if is_neg else f" + {term_s}")
        return "".join(parts)

    return str(expr)


def _starts_with_minus(term: sp.Expr) -> bool:
    coeff, _ = term.as_coeff_Mul()
    return bool(coeff.is_number and coeff.is_real and coeff < 0)


def _format_mul_plain(expr: sp.Expr) -> str:
    if not isinstance(expr, sp.Mul):
        return _format_sympy_tree(expr)

    coeff, rest = expr.as_coeff_Mul()
    if rest == 1:
        return _format_sympy_tree(coeff)

    # Susun faktor simbolik
    factors = rest.args if isinstance(rest, sp.Mul) else (rest,)
    factor_strs: list[str] = []
    for f in factors:
        fs = _format_sympy_tree(f)
        if isinstance(f, sp.Add):
            fs = f"({fs})"
        factor_strs.append(fs)
    rest_s = "".join(factor_strs) if len(factor_strs) == 1 else "·".join(factor_strs)
    # Rapikan koefisien * variabel tunggal atau mutlak
    if coeff == 1:
        return rest_s
    if coeff == -1:
        return f"-{rest_s}"

    coeff_s = _format_sympy_tree(coeff)
    if isinstance(coeff, sp.Rational) and not coeff.is_Integer:
        coeff_s = f"({coeff_s})"
    elif isinstance(coeff, sp.Add):
        coeff_s = f"({coeff_s})"

    first_factor = factors[0]
    if isinstance(first_factor, (sp.Symbol, sp.Abs)) or (
        isinstance(first_factor, sp.Pow) and isinstance(first_factor.args[0], sp.Symbol)
    ):
        return f"{coeff_s}{rest_s}"
    if first_factor.has(sp.sqrt) or isinstance(first_factor, sp.Pow):
        return f"{coeff_s}{rest_s}"
    return f"{coeff_s}·{rest_s}"


# ============================================================================
# Manipulasi & Pemformatan Himpunan Interval (HP)
# ============================================================================

@dataclass(frozen=True)
class BoundaryPoint:
    """Titik batas pada garis bilangan beserta status bulatan penuh/kosong."""

    value: sp.Expr
    included: bool  # True -> bulatan penuh (<=, >=), False -> bulatan kosong (<, >)


def sorted_set_components(sol_set: sp.Set) -> list[sp.Set]:
    """
    Memecah himpunan SymPy menjadi daftar Interval dan FiniteSet satuan
    yang terurut rapi dari kiri (-∞) ke kanan (+∞).
    """
    if sol_set == sp.EmptySet:
        return []
    if sol_set == sp.S.Reals:
        return [sp.S.Reals]

    raw_items: list[sp.Set] = []
    if isinstance(sol_set, sp.Union):
        raw_items = list(sol_set.args)
    else:
        raw_items = [sol_set]

    flat: list[sp.Set] = []
    for item in raw_items:
        if isinstance(item, sp.FiniteSet):
            for el in item:
                flat.append(sp.FiniteSet(el))
        elif isinstance(item, sp.Interval):
            flat.append(item)
        elif isinstance(item, sp.Union):
            flat.extend(sorted_set_components(item))

    def _sort_key(comp: sp.Set) -> tuple[float, int]:
        if isinstance(comp, sp.FiniteSet):
            pt = next(iter(comp))
            return (exact_float(pt), 0)
        if isinstance(comp, sp.Interval):
            return (exact_float(comp.start), 0 if not comp.left_open else 1)
        return (0.0, 0)

    return sorted(flat, key=_sort_key)


def extract_boundary_points(sol_set: sp.Set) -> list[BoundaryPoint]:
    """
    Mengambil semua titik batas berhingga dari HP beserta status bulatannya.
    """
    if sol_set in (sp.EmptySet, sp.S.Reals):
        return []

    raw_points: list[BoundaryPoint] = []
    for comp in sorted_set_components(sol_set):
        if isinstance(comp, sp.FiniteSet):
            pt = next(iter(comp))
            raw_points.append(BoundaryPoint(pt, True))
        elif isinstance(comp, sp.Interval):
            if comp.start != -sp.oo:
                raw_points.append(BoundaryPoint(comp.start, not comp.left_open))
            if comp.end != sp.oo:
                raw_points.append(BoundaryPoint(comp.end, not comp.right_open))

    # Gabungkan titik batas yang identik (misal (-∞, 2) ∪ (2, ∞) -> satu titik 2 kosong)
    merged: list[BoundaryPoint] = []
    for bp in sorted(raw_points, key=lambda p: exact_float(p.value)):
        if merged and compare_exact(merged[-1].value, bp.value) == 0:
            prev = merged[-1]
            merged[-1] = BoundaryPoint(prev.value, prev.included or bp.included)
        else:
            merged.append(bp)
    return merged


def format_interval_set(sol_set: sp.Set) -> str:
    """
    Memformat himpunan penyelesaian dalam notasi interval standar.

    Contoh:
    - ``[2, ∞)``
    - ``(-∞, -3] ∪ [2, ∞)``
    - ``∅``
    - ``(-∞, ∞)  (ℝ)``
    """
    if sol_set == sp.EmptySet:
        return "∅"
    if sol_set == sp.S.Reals:
        return "(-∞, ∞)  (ℝ / seluruh bilangan real)"

    parts: list[str] = []
    for comp in sorted_set_components(sol_set):
        if isinstance(comp, sp.FiniteSet):
            el = next(iter(comp))
            parts.append("{" + format_sympy_number(el) + "}")
        elif isinstance(comp, sp.Interval):
            left_br = "(" if (comp.start == -sp.oo or comp.left_open) else "["
            right_br = ")" if (comp.end == sp.oo or comp.right_open) else "]"
            parts.append(
                f"{left_br}{format_sympy_number(comp.start)}, {format_sympy_number(comp.end)}{right_br}"
            )
    return " ∪ ".join(parts)


def format_set_builder(sol_set: sp.Set, var_name: str = "x") -> str:
    """Memformat himpunan penyelesaian dalam notasi pembentuk himpunan."""
    if sol_set == sp.EmptySet:
        return "∅ (Himpunan Kosong)"
    if sol_set == sp.S.Reals:
        return f"{{ {var_name} ∈ ℝ }}"

    clauses: list[str] = []
    for comp in sorted_set_components(sol_set):
        if isinstance(comp, sp.FiniteSet):
            el = next(iter(comp))
            clauses.append(f"{var_name} = {format_sympy_number(el)}")
        elif isinstance(comp, sp.Interval):
            if comp.start == -sp.oo and comp.end == sp.oo:
                return f"{{ {var_name} ∈ ℝ }}"
            if comp.start == -sp.oo:
                op = "<" if comp.right_open else "≤"
                clauses.append(f"{var_name} {op} {format_sympy_number(comp.end)}")
            elif comp.end == sp.oo:
                op = ">" if comp.left_open else "≥"
                clauses.append(f"{var_name} {op} {format_sympy_number(comp.start)}")
            else:
                lop = "<" if comp.left_open else "≤"
                rop = "<" if comp.right_open else "≤"
                clauses.append(
                    f"{format_sympy_number(comp.start)} {lop} {var_name} {rop} {format_sympy_number(comp.end)}"
                )

    return f"{{ {var_name} ∈ ℝ | " + " atau ".join(clauses) + " }"


def format_decimal_hint(sol_set: sp.Set) -> str:
    """Memberikan pendekatan desimal apabila batas himpunan memuat pecahan/akar."""
    boundaries = extract_boundary_points(sol_set)
    hints: list[str] = []
    for bp in boundaries:
        if not isinstance(bp.value, sp.Integer):
            hints.append(f"{format_sympy_number(bp.value)} ≈ {exact_float(bp.value):.4f}")
    return ", ".join(hints)


# ============================================================================
# Garis Bilangan Berbasis Teks (ASCII / Unicode CLI)
# ============================================================================

def format_ascii_number_line(sol_set: sp.Set, width: int = 60) -> str:
    """
    Membuat visualisasi garis bilangan ringkas untuk ditampilkan langsung di CLI.

    - ``●`` = bulatan penuh (termasuk / ``≤`` / ``≥``)
    - ``○`` = bulatan kosong (tidak termasuk / ``<`` / ``>``)
    - ``═`` = daerah penyelesaian (diarsir tebal)
    - ``─`` = bukan daerah penyelesaian
    """
    if sol_set == sp.EmptySet:
        line = "◄" + "─" * (width - 2) + "►"
        return f"  {line}\n  (Tidak ada daerah penyelesaian / ∅)"

    if sol_set == sp.S.Reals:
        line = "◄" + "═" * (width - 2) + "►"
        return f"  {line}\n  (Seluruh bilangan real ℝ dari -∞ hingga +∞)"

    boundaries = extract_boundary_points(sol_set)
    n_pts = len(boundaries)
    if n_pts == 0:
        return ""

    # Tentukan posisi kolom tiap titik batas secara proporsional namun berjarak aman
    margin = 10
    usable = max(width - 2 * margin, n_pts * 8)
    total_w = usable + 2 * margin

    floats = [exact_float(bp.value) for bp in boundaries]
    if n_pts == 1:
        positions = [total_w // 2]
    else:
        span = floats[-1] - floats[0]
        if span <= 0:
            positions = [total_w // 2]
        else:
            raw_pos = [
                margin + int(round(((val - floats[0]) / span) * usable))
                for val in floats
            ]
            # Pastikan jarak minimal 6 karakter agar label tidak saling bertumpuk
            positions = [raw_pos[0]]
            for p in raw_pos[1:]:
                positions.append(max(p, positions[-1] + 7))
            if positions[-1] > total_w - margin:
                total_w = positions[-1] + margin

    # Cek setiap segmen di antara titik-titik batas secara eksak lewat Interval
    intervals = [c for c in sorted_set_components(sol_set) if isinstance(c, sp.Interval)]

    def _is_segment_inside(left_sym: sp.Expr, right_sym: sp.Expr) -> bool:
        for iv in intervals:
            if compare_exact(iv.start, left_sym) <= 0 and compare_exact(iv.end, right_sym) >= 0:
                return True
        return False

    # Bangun karakter garis dari kiri ke kanan
    chars = ["─"] * total_w
    chars[0] = "◄"
    chars[-1] = "►"

    sym_bounds: list[sp.Expr] = [-sp.oo] + [bp.value for bp in boundaries] + [sp.oo]
    segment_cols = [1] + positions + [total_w - 1]
    for idx in range(len(sym_bounds) - 1):
        if _is_segment_inside(sym_bounds[idx], sym_bounds[idx + 1]):
            start_c = segment_cols[idx] + (1 if idx > 0 else 0)
            end_c = segment_cols[idx + 1]
            for col in range(start_c, end_c):
                chars[col] = "═"

    for col, bp in zip(positions, boundaries):
        chars[col] = "●" if bp.included else "○"

    # Susun baris label angka tepat di bawah tiap titik batas
    label_row = [" "] * (total_w + 12)
    for col, bp in zip(positions, boundaries):
        lbl = format_sympy_number(bp.value)
        start_c = max(0, col - len(lbl) // 2)
        for offset, ch in enumerate(lbl):
            if start_c + offset < len(label_row):
                label_row[start_c + offset] = ch

    line_str = "".join(chars)
    label_str = "".join(label_row).rstrip()
    return f"  {line_str}\n  {label_str}"
