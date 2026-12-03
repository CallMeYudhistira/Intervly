"""
Mesin penyelesaian pertidaksamaan eksak dan pembuat langkah penyelesaian.

Mendukung:
1. Pertidaksamaan linear (termasuk pembagian bilangan negatif dan koefisien 0)
2. Pertidaksamaan harga mutlak tunggal (wajib pemecahan dua kasus: +(u) dan -(u))
3. Pertidaksamaan harga mutlak majemuk/bersarang (pembagian daerah pembuat nol)
4. Pertidaksamaan kuadrat/polinomial, pecahan rasional, pangkat, akar, dan berantai
5. Kasus khusus himpunan kosong (∅) dan seluruh bilangan real (ℝ)
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Optional

import sympy as sp
from sympy.solvers.solvers import unrad

from intervly.formatter import (
    compare_exact,
    exact_float,
    format_expr_ast,
    format_interval_set,
    format_op,
    format_parsed_inequality,
    format_set_builder,
    format_sympy_expr,
    format_sympy_number,
)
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


class SolveError(ValueError):
    """Kesalahan matematis saat menyelesaikan pertidaksamaan."""


class RealRoot(sp.Function):
    """
    Fungsi pembantu untuk akar pangkat-n nyata di himpunan bilangan real.

    SymPy standar memperlakukan (-8)**(1/3) sebagai bilangan kompleks, padahal
    pada Sistem Bilangan Real akar pangkat ganjil dari bilangan negatif tetap
    bernilai real (contoh: akar_3(-8) = -2).
    """

    nargs = 2

    @classmethod
    def eval(cls, radicand: sp.Expr, degree: sp.Expr) -> Optional[sp.Expr]:
        if not isinstance(degree, sp.Integer) or int(degree) < 2:
            return None
        deg = int(degree)
        if radicand == 0:
            return sp.Integer(0)
        if radicand.is_number and radicand.is_real:
            if radicand >= 0:
                return sp.root(radicand, deg)
            if deg % 2 == 1:
                return -sp.root(-radicand, deg)
        return None


@dataclass
class IntervalTestRecord:
    """Catatan hasil uji tanda pada satu sub-interval atau titik kritis."""

    label: str
    sample_point: str
    sample_value: str
    accepted: bool


@dataclass
class SolutionResult:
    """Hasil lengkap penyelesaian satu soal pertidaksamaan."""

    parsed: ParsedInequality
    category: str
    solution_set: sp.Set
    steps: list[str]
    critical_points: list[sp.Expr] = field(default_factory=list)
    domain_set: sp.Set = sp.S.Reals
    interval_records: list[IntervalTestRecord] = field(default_factory=list)

    @property
    def hp_interval(self) -> str:
        return format_interval_set(self.solution_set)

    @property
    def hp_set_builder(self) -> str:
        return format_set_builder(self.solution_set, self.parsed.var_name)


# ============================================================================
# Konversi AST -> SymPy & Evaluasi Real Eksak
# ============================================================================

def ast_to_sympy(node: ExprNode, var_sym: sp.Symbol) -> sp.Expr:
    """
    Mengonversi AST ekspresi ke objek SymPy dengan menjaga akar ganjil nyata.
    """
    if isinstance(node, NumberNode):
        return node.value
    if isinstance(node, ConstNode):
        return sp.pi if node.name == "pi" else sp.E
    if isinstance(node, VarNode):
        return var_sym
    if isinstance(node, UnaryNode):
        val = ast_to_sympy(node.operand, var_sym)
        return -val if node.op == "-" else val
    if isinstance(node, AbsNode):
        return sp.Abs(ast_to_sympy(node.inner, var_sym))
    if isinstance(node, RootNode):
        rad = ast_to_sympy(node.radicand, var_sym)
        if node.degree == 2:
            return sp.sqrt(rad)
        if node.degree % 2 == 1:
            return RealRoot(rad, sp.Integer(node.degree))
        return rad ** sp.Rational(1, node.degree)
    if isinstance(node, BinOpNode):
        left = ast_to_sympy(node.left, var_sym)
        right = ast_to_sympy(node.right, var_sym)
        if node.op == "+":
            return left + right
        if node.op == "-":
            return left - right
        if node.op == "*":
            return left * right
        if node.op == "/":
            if right == 0:
                raise SolveError("Pembagian dengan nol (0) tidak terdefinisi pada bilangan real.")
            return left / right
        if node.op == "^":
            # Jika eksponen berupa pecahan berpenyebut ganjil, pertahankan sebagai RealRoot
            if isinstance(right, sp.Rational) and not right.is_Integer:
                p, q = right.p, right.q
                if q % 2 == 1:
                    return RealRoot(left, sp.Integer(q)) ** sp.Integer(p)
            if left == 0 and right.is_number and right.is_real and right <= 0:
                raise SolveError("Bentuk 0 pangkat nol atau negatif tidak terdefinisi.")
            return left ** right
    raise SolveError(f"Node ekspresi tidak didukung: {node}")


def eval_ast_real(node: ExprNode, var_name: str, x_val: sp.Expr) -> Optional[sp.Expr]:
    """
    Mengevaluasi AST secara eksak pada nilai real ``x_val``.

    Mengembalikan ``None`` apabila ekspresi tidak terdefinisi di R
    (misal pembagian dengan 0 atau akar genap dari bilangan negatif).
    """
    if isinstance(node, NumberNode):
        return node.value
    if isinstance(node, ConstNode):
        return sp.pi if node.name == "pi" else sp.E
    if isinstance(node, VarNode):
        return x_val
    if isinstance(node, UnaryNode):
        val = eval_ast_real(node.operand, var_name, x_val)
        if val is None:
            return None
        return -val if node.op == "-" else val
    if isinstance(node, AbsNode):
        val = eval_ast_real(node.inner, var_name, x_val)
        return sp.Abs(val) if val is not None else None
    if isinstance(node, RootNode):
        rad = eval_ast_real(node.radicand, var_name, x_val)
        if rad is None:
            return None
        cmp_zero = compare_exact(rad, sp.Integer(0))
        if node.degree % 2 == 0:
            if cmp_zero < 0:
                return None
            return sp.Integer(0) if cmp_zero == 0 else sp.root(rad, node.degree)
        else:
            if cmp_zero == 0:
                return sp.Integer(0)
            if cmp_zero > 0:
                return sp.root(rad, node.degree)
            return -sp.root(-rad, node.degree)
    if isinstance(node, BinOpNode):
        left = eval_ast_real(node.left, var_name, x_val)
        right = eval_ast_real(node.right, var_name, x_val)
        if left is None or right is None:
            return None
        if node.op == "+":
            return left + right
        if node.op == "-":
            return left - right
        if node.op == "*":
            return left * right
        if node.op == "/":
            if compare_exact(right, sp.Integer(0)) == 0:
                return None
            return left / right
        if node.op == "^":
            return _eval_real_power(left, right)
    return None


def _eval_real_power(base: sp.Expr, exp: sp.Expr) -> Optional[sp.Expr]:
    cmp_base = compare_exact(base, sp.Integer(0))
    if isinstance(exp, sp.Integer):
        if cmp_base == 0 and int(exp) <= 0:
            return None
        return base ** exp
    if isinstance(exp, sp.Rational):
        p, q = exp.p, exp.q
        if q % 2 == 0:
            if cmp_base < 0:
                return None
            if cmp_base == 0 and p <= 0:
                return None
            return base ** exp
        else:
            if cmp_base == 0:
                return None if p <= 0 else sp.Integer(0)
            if cmp_base > 0:
                return base ** exp
            signed_root = -sp.root(-base, q)
            return signed_root ** p
    # Eksponen irasional/variabel: basis harus > 0 agar bernilai real
    if cmp_base <= 0:
        return None
    return base ** exp


def _check_relation(val: sp.Expr, op: str, rhs: sp.Expr = sp.Integer(0)) -> bool:
    cmp = compare_exact(val, rhs)
    if op == "<":
        return cmp < 0
    if op == "<=":
        return cmp <= 0
    if op == ">":
        return cmp > 0
    if op == ">=":
        return cmp >= 0
    raise SolveError(f"Operator pertidaksamaan tidak dikenal: {op}")


def _flip_op(op: str) -> str:
    return {"<": ">", "<=": ">=", ">": "<", ">=": "<="}[op]


# ============================================================================
# Utilitas Akar Real, Pengambilan Titik Uji, dan Partisi Garis Bilangan
# ============================================================================

def _deduplicate_sorted_points(points: list[sp.Expr]) -> list[sp.Expr]:
    sorted_pts = sorted(points, key=exact_float)
    unique: list[sp.Expr] = []
    for pt in sorted_pts:
        if not unique or compare_exact(unique[-1], pt) != 0:
            unique.append(pt)
    return unique


def _pick_sample_point(low: sp.Expr, high: sp.Expr) -> sp.Rational:
    """
    Memilih titik uji rasional yang bersih tepat di dalam interval terbuka (low, high).
    """
    if low == -sp.oo and high == sp.oo:
        return sp.Integer(0)

    if low == -sp.oo:
        h_val = exact_float(high)
        cand = sp.Integer(math.floor(h_val) - 1)
        while compare_exact(cand, high) >= 0:
            cand -= 1
        return cand

    if high == sp.oo:
        l_val = exact_float(low)
        cand = sp.Integer(math.ceil(l_val) + 1)
        while compare_exact(cand, low) <= 0:
            cand += 1
        return cand

    # Coba titik bulat sederhana terlebih dahulu agar hasil langkah mudah dibaca
    l_val = exact_float(low)
    h_val = exact_float(high)
    for nice in (0, 1, -1, 2, -2):
        rat = sp.Integer(nice)
        if compare_exact(low, rat) < 0 and compare_exact(rat, high) < 0:
            return rat

    int_mid = math.floor((l_val + h_val) / 2.0)
    for offset in (0, 1, -1):
        rat = sp.Integer(int_mid + offset)
        if compare_exact(low, rat) < 0 and compare_exact(rat, high) < 0:
            return rat

    # Jika tidak ada bilangan bulat di antara low dan high, cari pecahan biner p / 2^k
    mid_f = (l_val + h_val) / 2.0
    for k in range(1, 65):
        denom = 1 << k
        numer = round(mid_f * denom)
        for delta in (0, -1, 1):
            cand = sp.Rational(numer + delta, denom)
            if compare_exact(low, cand) < 0 and compare_exact(cand, high) < 0:
                return cand

    # Cadangan terakhir bila interval sangat sempit: rata-rata eksak bila rasional
    return sp.Rational(str(mid_f))


def _partition_set_at_points(base_set: sp.Set, split_pts: list[sp.Expr]) -> tuple[list[tuple[sp.Expr, sp.Expr]], list[sp.Expr]]:
    """
    Memecah ``base_set`` pada titik-titik ``split_pts`` menjadi:
    - daftar interval terbuka ``(a, b)`` yang bebas titik pecah,
    - daftar titik batas/kritis terurut yang termasuk dalam ``base_set``.
    """
    if base_set == sp.EmptySet:
        return [], []

    if isinstance(base_set, sp.FiniteSet):
        pts = [p for p in base_set if isinstance(p, sp.Expr)]
        return [], _deduplicate_sorted_points(pts)

    components = list(base_set.args) if isinstance(base_set, sp.Union) else [base_set]
    open_intervals: list[tuple[sp.Expr, sp.Expr]] = []
    candidate_points: list[sp.Expr] = []

    unique_splits = _deduplicate_sorted_points(split_pts)

    for comp in components:
        if isinstance(comp, sp.FiniteSet):
            for el in comp:
                candidate_points.append(el)
        elif isinstance(comp, sp.Interval):
            if comp.start != -sp.oo and not comp.left_open:
                candidate_points.append(comp.start)
            if comp.end != sp.oo and not comp.right_open:
                candidate_points.append(comp.end)

            inner_splits = [
                p
                for p in unique_splits
                if compare_exact(comp.start, p) < 0 and compare_exact(p, comp.end) < 0
            ]
            candidate_points.extend(inner_splits)

            bounds = [comp.start] + inner_splits + [comp.end]
            for a, b in zip(bounds[:-1], bounds[1:]):
                if compare_exact(a, b) < 0:
                    open_intervals.append((a, b))

    # Hanya simpan titik yang benar-benar berada dalam domain base_set
    valid_points = [
        p for p in _deduplicate_sorted_points(candidate_points)
        if base_set.contains(p) == sp.S.true
    ]
    return open_intervals, valid_points


def _find_smooth_real_roots(expr: sp.Expr, var_sym: sp.Symbol, low: sp.Expr, high: sp.Expr) -> tuple[bool, list[sp.Expr]]:
    """
    Mencari seluruh akar real dari ekspresi mulus ``expr = 0`` di dalam ``(low, high)``.

    Mengembalikan ``(is_identical_zero, sorted_roots)``.
    """
    try:
        simplified = sp.together(sp.cancel(expr))
    except Exception:
        simplified = sp.simplify(expr)

    if simplified == 0:
        return True, []

    # Cek bila ekspresi tidak memuat variabel (konstanta tak nol)
    if var_sym not in simplified.free_symbols:
        return False, []

    candidates: list[sp.Expr] = []

    if simplified.is_rational_function(var_sym):
        num, _den = sp.fraction(simplified)
        try:
            poly = sp.Poly(num, var_sym)
            deg = poly.degree()
            if deg == 0:
                return False, []
            if deg <= 2:
                candidates = list(sp.solve(num, var_sym))
            elif poly.domain.is_ZZ or poly.domain.is_QQ:
                candidates = list(sp.real_roots(poly, var_sym))
            else:
                sol_set = sp.solveset(num, var_sym, sp.S.Reals)
                if isinstance(sol_set, sp.FiniteSet):
                    candidates = list(sol_set)
                else:
                    candidates = list(sp.solve(num, var_sym))
        except Exception:
            candidates = list(sp.solve(num, var_sym))
    else:
        sol_set = sp.solveset(simplified, var_sym, sp.S.Reals)
        if isinstance(sol_set, sp.FiniteSet):
            candidates = list(sol_set)
        elif isinstance(sol_set, sp.Union):
            for part in sol_set.args:
                if isinstance(part, sp.FiniteSet):
                    candidates.extend(part)
        else:
            # Cadangan unrad untuk persamaan akar kompleks
            try:
                poly_rad, _ = unrad(simplified, var_sym)
                if poly_rad is not None:
                    poly = sp.Poly(poly_rad, var_sym)
                    if poly.domain.is_ZZ or poly.domain.is_QQ:
                        candidates = list(sp.real_roots(poly, var_sym))
                    else:
                        candidates = list(sp.solve(poly_rad, var_sym))
            except Exception:
                pass
            if not candidates:
                try:
                    candidates = list(sp.solve(simplified, var_sym))
                except Exception:
                    pass

    # Saring hanya kandidat bilangan real murni yang berada di dalam (low, high)
    # dan benar-benar membuat simplified(r) == 0
    real_roots: list[sp.Expr] = []
    for cand in candidates:
        if cand is sp.nan or cand.has(sp.oo, -sp.oo, sp.zoo):
            continue
        try:
            cval = complex(sp.N(cand, 40))
            if abs(cval.imag) > 1e-25:
                continue
        except Exception:
            continue

        # Buang komponen imajiner residual (misal 1e-40*I)
        clean_cand = sp.re(cand) if cand.has(sp.I) else cand
        if compare_exact(low, clean_cand) < 0 and compare_exact(clean_cand, high) < 0:
            # Verifikasi substitusi untuk membuang akar palsu hasil pengkuadratan
            try:
                check_val = simplified.subs(var_sym, clean_cand)
                if check_val.has(sp.zoo, sp.nan):
                    continue
                check_c = complex(sp.N(check_val, 40))
                if abs(check_c.imag) > 1e-20 or abs(check_c.real) > 1e-18:
                    continue
            except Exception:
                continue
            real_roots.append(clean_cand)

    return False, _deduplicate_sorted_points(real_roots)


def _collapse_piecewise_to_smooth(
    node: ExprNode,
    var_sym: sp.Symbol,
    sample_pt: sp.Rational,
) -> sp.Expr:
    """
    Mengganti setiap ``|u|`` dan akar pangkat ganjil pada AST menjadi bentuk
    aljabar mulus (tanpa nilai mutlak) sesuai tandanya di ``sample_pt``.
    """
    if isinstance(node, NumberNode):
        return node.value
    if isinstance(node, ConstNode):
        return sp.pi if node.name == "pi" else sp.E
    if isinstance(node, VarNode):
        return var_sym
    if isinstance(node, UnaryNode):
        val = _collapse_piecewise_to_smooth(node.operand, var_sym, sample_pt)
        return -val if node.op == "-" else val
    if isinstance(node, AbsNode):
        inner_val = eval_ast_real(node.inner, var_sym.name, sample_pt)
        inner_sym = _collapse_piecewise_to_smooth(node.inner, var_sym, sample_pt)
        if inner_val is not None and compare_exact(inner_val, sp.Integer(0)) < 0:
            return -inner_sym
        return inner_sym
    if isinstance(node, RootNode):
        rad_sym = _collapse_piecewise_to_smooth(node.radicand, var_sym, sample_pt)
        if node.degree == 2:
            return sp.sqrt(rad_sym)
        if node.degree % 2 == 1:
            rad_val = eval_ast_real(node.radicand, var_sym.name, sample_pt)
            if rad_val is not None and compare_exact(rad_val, sp.Integer(0)) < 0:
                return -((-rad_sym) ** sp.Rational(1, node.degree))
            return rad_sym ** sp.Rational(1, node.degree)
        return rad_sym ** sp.Rational(1, node.degree)
    if isinstance(node, BinOpNode):
        left = _collapse_piecewise_to_smooth(node.left, var_sym, sample_pt)
        right = _collapse_piecewise_to_smooth(node.right, var_sym, sample_pt)
        if node.op == "+":
            return left + right
        if node.op == "-":
            return left - right
        if node.op == "*":
            return left * right
        if node.op == "/":
            return left / right
        if node.op == "^":
            if isinstance(right, sp.Rational) and not right.is_Integer and right.q % 2 == 1:
                base_val = eval_ast_real(node.left, var_sym.name, sample_pt)
                p, q = right.p, right.q
                if base_val is not None and compare_exact(base_val, sp.Integer(0)) < 0:
                    signed = -((-left) ** sp.Rational(1, q))
                    return signed ** p
                return (left ** sp.Rational(1, q)) ** p
            return left ** right
    raise SolveError(f"Node tidak dikenal saat kolaps cabang: {node}")


def _collect_piecewise_inner_nodes(node: ExprNode) -> list[ExprNode]:
    """
    Mengumpulkan semua ekspresi di dalam ``|...|`` dan akar pangkat ganjil,
    diurutkan dari yang terdalam ke yang terluar.
    """
    collected: list[ExprNode] = []

    def _walk(cur: ExprNode) -> None:
        if isinstance(cur, UnaryNode):
            _walk(cur.operand)
        elif isinstance(cur, BinOpNode):
            _walk(cur.left)
            _walk(cur.right)
            if cur.op == "^" and isinstance(cur.right, BinOpNode):
                pass
            # Tangkap juga pangkat rasional berpenyebut ganjil seperti x^(1/3)
            const_exp = _try_constant_rational(cur.right)
            if const_exp is not None and not const_exp.is_Integer and const_exp.q % 2 == 1:
                collected.append(cur.left)
        elif isinstance(cur, AbsNode):
            _walk(cur.inner)
            collected.append(cur.inner)
        elif isinstance(cur, RootNode):
            _walk(cur.radicand)
            if cur.degree % 2 == 1:
                collected.append(cur.radicand)

    _walk(node)
    return collected


def _try_constant_rational(node: ExprNode) -> Optional[sp.Rational]:
    """Mengembalikan nilai Rational bila node murni konstanta rasional."""
    if isinstance(node, NumberNode):
        return node.value
    if isinstance(node, UnaryNode):
        inner = _try_constant_rational(node.operand)
        if inner is None:
            return None
        return -inner if node.op == "-" else inner
    if isinstance(node, BinOpNode):
        l = _try_constant_rational(node.left)
        r = _try_constant_rational(node.right)
        if l is None or r is None:
            return None
        if node.op == "+":
            return l + r
        if node.op == "-":
            return l - r
        if node.op == "*":
            return l * r
        if node.op == "/":
            return None if r == 0 else l / r
        if node.op == "^" and r.is_Integer:
            if l == 0 and r <= 0:
                return None
            return l ** r
    return None


def _solve_node_equals_zero(node: ExprNode, var_sym: sp.Symbol, domain: sp.Set) -> list[sp.Expr]:
    """Mencari seluruh akar real persamaan ``node = 0`` di dalam ``domain``."""
    inner_nodes = _collect_piecewise_inner_nodes(node)
    split_pts: list[sp.Expr] = []
    for inner in inner_nodes:
        split_pts.extend(_solve_node_equals_zero(inner, var_sym, domain))

    open_ivs, boundary_pts = _partition_set_at_points(domain, split_pts)
    roots: list[sp.Expr] = []

    for p in boundary_pts:
        val = eval_ast_real(node, var_sym.name, p)
        if val is not None and compare_exact(val, sp.Integer(0)) == 0:
            roots.append(p)

    for low, high in open_ivs:
        sample = _pick_sample_point(low, high)
        smooth_expr = _collapse_piecewise_to_smooth(node, var_sym, sample)
        ident_zero, found = _find_smooth_real_roots(smooth_expr, var_sym, low, high)
        if ident_zero:
            # Jika seluruh interval bernilai 0, tidak perlu menambahkan tak hingga titik
            continue
        for r in found:
            val = eval_ast_real(node, var_sym.name, r)
            if val is not None and compare_exact(val, sp.Integer(0)) == 0:
                roots.append(r)

    return _deduplicate_sorted_points(roots)


def compute_real_domain(node: ExprNode, var_sym: sp.Symbol) -> sp.Set:
    """
    Menghitung domain bilangan real dari AST secara rekursif sebelum
    penyederhanaan (agar penyebut dan akar yang saling meniadakan tetap terjaga).
    """
    if isinstance(node, (NumberNode, ConstNode, VarNode)):
        return sp.S.Reals
    if isinstance(node, UnaryNode):
        return compute_real_domain(node.operand, var_sym)
    if isinstance(node, AbsNode):
        return compute_real_domain(node.inner, var_sym)
    if isinstance(node, RootNode):
        dom = compute_real_domain(node.radicand, var_sym)
        if node.degree % 2 == 0:
            valid_rad, _, _ = _solve_ast_inequality_core(
                node.radicand, ">=", NumberNode(sp.Integer(0), "0"), var_sym
            )
            dom = sp.Intersection(dom, valid_rad)
        return dom
    if isinstance(node, BinOpNode):
        dom_l = compute_real_domain(node.left, var_sym)
        dom_r = compute_real_domain(node.right, var_sym)
        dom = sp.Intersection(dom_l, dom_r)

        if node.op == "/":
            zeros = _solve_node_equals_zero(node.right, var_sym, dom)
            if zeros:
                dom = sp.Complement(dom, sp.FiniteSet(*zeros))
            # Pastikan konstanta 0 pada penyebut terdeteksi
            if not _has_var(node.right):
                val_r = eval_ast_real(node.right, var_sym.name, sp.Integer(0))
                if val_r is not None and compare_exact(val_r, sp.Integer(0)) == 0:
                    raise SolveError("Pembagian dengan nol (0) tidak terdefinisi pada bilangan real.")
            return dom

        if node.op == "^":
            const_exp = _try_constant_rational(node.right)
            if const_exp is not None:
                if const_exp.is_Integer:
                    if int(const_exp) <= 0:
                        zeros = _solve_node_equals_zero(node.left, var_sym, dom)
                        if zeros:
                            dom = sp.Complement(dom, sp.FiniteSet(*zeros))
                else:
                    p, q = const_exp.p, const_exp.q
                    if q % 2 == 0:
                        req_op = ">" if p < 0 else ">="
                        valid_base, _, _ = _solve_ast_inequality_core(
                            node.left, req_op, NumberNode(sp.Integer(0), "0"), var_sym
                        )
                        dom = sp.Intersection(dom, valid_base)
                    elif p < 0:
                        zeros = _solve_node_equals_zero(node.left, var_sym, dom)
                        if zeros:
                            dom = sp.Complement(dom, sp.FiniteSet(*zeros))
            else:
                # Eksponen variabel/irasional: basis wajib > 0
                valid_base, _, _ = _solve_ast_inequality_core(
                    node.left, ">", NumberNode(sp.Integer(0), "0"), var_sym
                )
                dom = sp.Intersection(dom, valid_base)
        return dom
    return sp.S.Reals


def _has_var(node: ExprNode) -> bool:
    if isinstance(node, VarNode):
        return True
    if isinstance(node, UnaryNode):
        return _has_var(node.operand)
    if isinstance(node, AbsNode):
        return _has_var(node.inner)
    if isinstance(node, RootNode):
        return _has_var(node.radicand)
    if isinstance(node, BinOpNode):
        return _has_var(node.left) or _has_var(node.right)
    return False


def _solve_ast_inequality_core(
    lhs_ast: ExprNode,
    op: str,
    rhs_ast: ExprNode,
    var_sym: sp.Symbol,
) -> tuple[sp.Set, list[sp.Expr], list[IntervalTestRecord]]:
    """
    Inti algoritma partisi garis bilangan yang eksak dan bebas bug akar/pecahan.

    Mengembalikan:
    - ``solution_set``: himpunan SymPy eksak
    - ``critical_points``: daftar titik kritis terurut
    - ``records``: catatan uji titik untuk keperluan langkah penyelesaian
    """
    diff_ast = BinOpNode("-", lhs_ast, rhs_ast)
    domain = compute_real_domain(diff_ast, var_sym)
    if domain == sp.EmptySet:
        return sp.EmptySet, [], []

    # 1. Kumpulkan semua titik pecah dari nilai mutlak dan akar ganjil
    inner_nodes = _collect_piecewise_inner_nodes(diff_ast)
    piecewise_splits: list[sp.Expr] = []
    for inner in inner_nodes:
        piecewise_splits.extend(_solve_node_equals_zero(inner, var_sym, domain))

    open_ivs, domain_pts = _partition_set_at_points(domain, piecewise_splits)

    # 2. Di tiap interval terbuka bebas titik pecah, cari akar smooth f(x) = 0
    all_roots: list[sp.Expr] = []
    ident_zero_ivs: list[tuple[sp.Expr, sp.Expr]] = []
    smooth_ivs: list[tuple[sp.Expr, sp.Expr, list[sp.Expr]]] = []

    for low, high in open_ivs:
        sample = _pick_sample_point(low, high)
        smooth_expr = _collapse_piecewise_to_smooth(diff_ast, var_sym, sample)
        is_zero, found_roots = _find_smooth_real_roots(smooth_expr, var_sym, low, high)
        if is_zero:
            ident_zero_ivs.append((low, high))
        else:
            smooth_ivs.append((low, high, found_roots))
            all_roots.extend(found_roots)

    accepted_pieces: list[sp.Set] = []
    records: list[IntervalTestRecord] = []

    # Interval yang identik nol (misal |x| - x = 0 pada x > 0)
    for low, high in ident_zero_ivs:
        accepted = op in ("<=", ">=")
        if accepted:
            accepted_pieces.append(sp.Interval.open(low, high))
        iv_lbl = f"({format_sympy_number(low)}, {format_sympy_number(high)})"
        sample = _pick_sample_point(low, high)
        records.append(
            IntervalTestRecord(
                label=iv_lbl,
                sample_point=format_sympy_number(sample),
                sample_value="0 (identik nol)",
                accepted=accepted,
            )
        )

    # Uji satu titik sampel di tiap sub-interval mulus yang dipisahkan oleh akar
    for low, high, found_roots in smooth_ivs:
        bounds = [low] + found_roots + [high]
        for sub_a, sub_b in zip(bounds[:-1], bounds[1:]):
            if compare_exact(sub_a, sub_b) >= 0:
                continue
            sample = _pick_sample_point(sub_a, sub_b)
            val = eval_ast_real(diff_ast, var_sym.name, sample)
            accepted = val is not None and _check_relation(val, op, sp.Integer(0))
            if accepted:
                accepted_pieces.append(sp.Interval.open(sub_a, sub_b))
            iv_lbl = f"({format_sympy_number(sub_a)}, {format_sympy_number(sub_b)})"
            val_str = format_sympy_number(val) if val is not None else "tak terdefinisi"
            records.append(
                IntervalTestRecord(
                    label=iv_lbl,
                    sample_point=format_sympy_number(sample),
                    sample_value=val_str,
                    accepted=accepted,
                )
            )

    # Uji semua titik kritis & batas domain
    all_test_points = _deduplicate_sorted_points(domain_pts + all_roots)
    for pt in all_test_points:
        if domain.contains(pt) != sp.S.true:
            continue
        val = eval_ast_real(diff_ast, var_sym.name, pt)
        if val is not None and _check_relation(val, op, sp.Integer(0)):
            accepted_pieces.append(sp.FiniteSet(pt))

    # Juga kumpulkan titik kritis batas domain yang dikecualikan agar ditampilkan di langkah
    all_critical = list(all_test_points)
    if isinstance(domain, sp.Union):
        for comp in domain.args:
            if isinstance(comp, sp.Interval):
                if comp.start != -sp.oo:
                    all_critical.append(comp.start)
                if comp.end != sp.oo:
                    all_critical.append(comp.end)
    elif isinstance(domain, sp.Interval):
        if domain.start != -sp.oo:
            all_critical.append(domain.start)
        if domain.end != sp.oo:
            all_critical.append(domain.end)
    all_critical = _deduplicate_sorted_points(all_critical)

    if not accepted_pieces:
        final_set: sp.Set = sp.EmptySet
    else:
        final_set = sp.Union(*accepted_pieces)

    return final_set, all_critical, records


# ============================================================================
# Deteksi Jenis Soal & Pembangun Langkah Penyelesaian Pedagogis
# ============================================================================

def _count_abs_nodes(node: ExprNode) -> int:
    if isinstance(node, AbsNode):
        return 1 + _count_abs_nodes(node.inner)
    if isinstance(node, UnaryNode):
        return _count_abs_nodes(node.operand)
    if isinstance(node, RootNode):
        return _count_abs_nodes(node.radicand)
    if isinstance(node, BinOpNode):
        return _count_abs_nodes(node.left) + _count_abs_nodes(node.right)
    return 0


def _count_root_nodes(node: ExprNode) -> int:
    if isinstance(node, RootNode):
        return 1 + _count_root_nodes(node.radicand)
    if isinstance(node, UnaryNode):
        return _count_root_nodes(node.operand)
    if isinstance(node, AbsNode):
        return _count_root_nodes(node.inner)
    if isinstance(node, BinOpNode):
        base_cnt = _count_root_nodes(node.left) + _count_root_nodes(node.right)
        ce = _try_constant_rational(node.right)
        if ce is not None and not ce.is_Integer:
            base_cnt += 1
        return base_cnt
    return 0


def _collect_abs_inners(node: ExprNode) -> list[ExprNode]:
    """Mengumpulkan semua inner AST dari AbsNode secara berurutan."""
    items: list[ExprNode] = []

    def _walk(cur: ExprNode) -> None:
        if isinstance(cur, AbsNode):
            _walk(cur.inner)
            items.append(cur.inner)
        elif isinstance(cur, UnaryNode):
            _walk(cur.operand)
        elif isinstance(cur, RootNode):
            _walk(cur.radicand)
        elif isinstance(cur, BinOpNode):
            _walk(cur.left)
            _walk(cur.right)

    _walk(node)
    return items


def _is_pure_linear_sympy(expr: sp.Expr, var_sym: sp.Symbol) -> bool:
    if expr.has(sp.Abs, RealRoot):
        return False
    if not expr.is_rational_function(var_sym):
        return False
    num, den = sp.fraction(sp.together(expr))
    if var_sym in den.free_symbols:
        return False
    return sp.Poly(expr, var_sym).degree() <= 1 if var_sym in expr.free_symbols else True


def _try_isolate_single_abs(
    lhs_ast: ExprNode,
    op: str,
    rhs_ast: ExprNode,
    var_sym: sp.Symbol,
) -> Optional[tuple[ExprNode, sp.Expr, sp.Expr, str, list[str]]]:
    """
    Mencoba menyederhanakan bentuk yang memuat tepat satu blok nilai mutlak
    terluar menjadi bentuk baku ``|u| <op'> rhs_norm``.

    Contoh:
    - ``|x - 2| < 3`` -> langsung ``u = x - 2``, ``rhs_norm = 3``
    - ``2|3x - 1| - 4 < 6`` -> ``|3x - 1| < 5``
    - ``-|x + 2| >= -4`` -> ``|x + 2| <= 4`` (tanda berbalik!)
    """
    total_abs = _count_abs_nodes(lhs_ast) + _count_abs_nodes(rhs_ast)
    if total_abs == 0:
        return None

    # Cek apakah hanya ada satu AbsNode di level terluar (boleh berisi Abs bersarang di dalamnya)
    lhs_sym_raw = ast_to_sympy(lhs_ast, var_sym)
    rhs_sym_raw = ast_to_sympy(rhs_ast, var_sym)

    # Gunakan simbol pengganti sementara U untuk Abs terluar jika ada tepat 1 Abs di sisi kiri/kanan
    top_abs_nodes = _find_top_level_abs(lhs_ast) + _find_top_level_abs(rhs_ast)
    if len(top_abs_nodes) != 1:
        return None

    target_abs = top_abs_nodes[0]
    u_sym = sp.Symbol("__ABS_U__", real=True)

    def _replace_target_abs(node: ExprNode) -> sp.Expr:
        if node is target_abs:
            return u_sym
        if isinstance(node, NumberNode):
            return node.value
        if isinstance(node, ConstNode):
            return sp.pi if node.name == "pi" else sp.E
        if isinstance(node, VarNode):
            return var_sym
        if isinstance(node, UnaryNode):
            val = _replace_target_abs(node.operand)
            return -val if node.op == "-" else val
        if isinstance(node, AbsNode):
            return sp.Abs(_replace_target_abs(node.inner))
        if isinstance(node, RootNode):
            rad = _replace_target_abs(node.radicand)
            if node.degree == 2:
                return sp.sqrt(rad)
            if node.degree % 2 == 1:
                return RealRoot(rad, sp.Integer(node.degree))
            return rad ** sp.Rational(1, node.degree)
        if isinstance(node, BinOpNode):
            l = _replace_target_abs(node.left)
            r = _replace_target_abs(node.right)
            if node.op == "+":
                return l + r
            if node.op == "-":
                return l - r
            if node.op == "*":
                return l * r
            if node.op == "/":
                return l / r
            if node.op == "^":
                return l ** r
        return sp.Integer(0)

    diff_u = sp.expand(_replace_target_abs(lhs_ast) - _replace_target_abs(rhs_ast))
    if not diff_u.is_polynomial(u_sym) or sp.Poly(diff_u, u_sym).degree() != 1:
        return None

    poly_u = sp.Poly(diff_u, u_sym)
    k = sp.simplify(poly_u.coeff_monomial(u_sym))
    rest = sp.simplify(poly_u.coeff_monomial(1))

    # k harus konstanta real bukan nol agar isolasi |u| valid tanpa mengubah tanda tak tentu
    if k == 0 or var_sym in k.free_symbols or not k.is_real:
        return None

    prep_steps: list[str] = []
    cur_op = op
    # k * |u| + rest <op> 0  ==>  k * |u| <op> -rest
    new_rhs = sp.simplify(-rest)

    # Jika bentuk awal belum berupa |u| <op> rhs, tampilkan langkah isolasinya
    is_already_clean = (
        isinstance(lhs_ast, AbsNode)
        and _count_abs_nodes(rhs_ast) == 0
        and k == 1
        and sp.simplify(rhs_sym_raw - new_rhs) == 0
    )
    if not is_already_clean:
        u_txt = format_expr_ast(target_abs.inner)
        if k == 1:
            prep_steps.append(
                f"Isolasi bentuk nilai mutlak: |{u_txt}| {format_op(cur_op)} {format_sympy_expr(new_rhs, var_sym.name)}"
            )
        elif k == -1:
            prep_steps.append(
                f"Isolasi suku nilai mutlak: -|{u_txt}| {format_op(cur_op)} {format_sympy_expr(new_rhs, var_sym.name)}"
            )
            cur_op = _flip_op(cur_op)
            new_rhs = sp.simplify(-new_rhs)
            prep_steps.append(
                f"Kalikan kedua ruas dengan -1 (tanda pertidaksamaan berbalik arah menjadi {format_op(cur_op)}): "
                f"|{u_txt}| {format_op(cur_op)} {format_sympy_expr(new_rhs, var_sym.name)}"
            )
        else:
            prep_steps.append(
                f"Isolasi suku nilai mutlak: {format_sympy_number(k)}·|{u_txt}| {format_op(cur_op)} {format_sympy_expr(new_rhs, var_sym.name)}"
            )
            if compare_exact(k, sp.Integer(0)) < 0:
                cur_op = _flip_op(cur_op)
                note = f"negatif ({format_sympy_number(k)} < 0) → tanda berbalik menjadi {format_op(cur_op)}"
            else:
                note = f"positif ({format_sympy_number(k)} > 0) → tanda tetap"
            new_rhs = sp.simplify(new_rhs / k)
            prep_steps.append(
                f"Bagi kedua ruas dengan {format_sympy_number(k)} ({note}): "
                f"|{u_txt}| {format_op(cur_op)} {format_sympy_expr(new_rhs, var_sym.name)}"
            )

    u_inner_sym = ast_to_sympy(target_abs.inner, var_sym)
    return target_abs.inner, u_inner_sym, new_rhs, cur_op, prep_steps


def _find_top_level_abs(node: ExprNode) -> list[AbsNode]:
    if isinstance(node, AbsNode):
        return [node]
    if isinstance(node, UnaryNode):
        return _find_top_level_abs(node.operand)
    if isinstance(node, RootNode):
        return _find_top_level_abs(node.radicand)
    if isinstance(node, BinOpNode):
        return _find_top_level_abs(node.left) + _find_top_level_abs(node.right)
    return []


# ============================================================================
# Penyelesai Per Kategori dengan Langkah Runtut
# ============================================================================

def _solve_linear_with_steps(
    lhs_expr: sp.Expr,
    op: str,
    rhs_expr: sp.Expr,
    var_sym: sp.Symbol,
    domain: sp.Set,
    indent: str = "",
) -> tuple[sp.Set, list[str]]:
    """
    Menyelesaikan pertidaksamaan linear (atau konstanta) dengan langkah runtut.
    """
    steps: list[str] = []
    var_name = var_sym.name
    expr_diff = sp.expand(lhs_expr - rhs_expr)
    poly = sp.Poly(expr_diff, var_sym) if var_sym in expr_diff.free_symbols else None
    a = sp.simplify(poly.coeff_monomial(var_sym)) if poly is not None else sp.Integer(0)
    b = sp.simplify(poly.coeff_monomial(1)) if poly is not None else sp.simplify(expr_diff)

    steps.append(
        f"{indent}• Bentuk awal: {format_sympy_expr(lhs_expr, var_name)} {format_op(op)} {format_sympy_expr(rhs_expr, var_name)}"
    )

    # Kasus khusus koefisien x = 0 (konstanta murni)
    if compare_exact(a, sp.Integer(0)) == 0:
        truth = _check_relation(b, op, sp.Integer(0))
        steps.append(
            f"{indent}• Sederhanakan kedua ruas: {format_sympy_number(b)} {format_op(op)} 0"
        )
        if truth:
            steps.append(
                f"{indent}• Pernyataan {format_sympy_number(b)} {format_op(op)} 0 selalu BENAR untuk semua {var_name} ∈ ℝ."
            )
            return domain, steps
        else:
            steps.append(
                f"{indent}• Pernyataan {format_sympy_number(b)} {format_op(op)} 0 selalu SALAH → tidak ada nilai {var_name} yang memenuhi."
            )
            return sp.EmptySet, steps

    rhs_const = sp.simplify(-b)
    if b != 0:
        steps.append(
            f"{indent}• Pindahkan konstanta ke ruas kanan: {format_sympy_expr(a * var_sym, var_name)} {format_op(op)} {format_sympy_number(rhs_const)}"
        )

    final_op = op
    bound = sp.simplify(rhs_const / a)
    cmp_a = compare_exact(a, sp.Integer(0))

    if cmp_a > 0:
        if a != 1:
            steps.append(
                f"{indent}• Bagi kedua ruas dengan {format_sympy_number(a)} (positif, tanda pertidaksamaan tetap): "
                f"{var_name} {format_op(final_op)} {format_sympy_number(bound)}"
            )
        elif b == 0:
            steps.append(f"{indent}• Diperoleh: {var_name} {format_op(final_op)} {format_sympy_number(bound)}")
    else:
        final_op = _flip_op(op)
        steps.append(
            f"{indent}• Bagi kedua ruas dengan {format_sympy_number(a)} (bilangan negatif → tanda pertidaksamaan berbalik arah dari {format_op(op)} menjadi {format_op(final_op)}): "
            f"{var_name} {format_op(final_op)} {format_sympy_number(bound)}"
        )

    if final_op == "<":
        sol = sp.Interval.open(-sp.oo, bound)
    elif final_op == "<=":
        sol = sp.Interval(-sp.oo, bound)
    elif final_op == ">":
        sol = sp.Interval.open(bound, sp.oo)
    else:
        sol = sp.Interval(bound, sp.oo)

    sol = sp.Intersection(sol, domain)
    return sol, steps


def _solve_single_abs_with_steps(
    lhs_ast: ExprNode,
    op: str,
    rhs_ast: ExprNode,
    var_sym: sp.Symbol,
    domain: sp.Set,
    depth: int = 0,
) -> Optional[tuple[sp.Set, list[str], list[sp.Expr], list[IntervalTestRecord]]]:
    """
    Menyelesaikan pertidaksamaan harga mutlak tunggal ``|u| <op> c``
    dengan wajib menampilkan pemecahan dua kasus: ``+(u)`` dan ``-(u)``.
    """
    isolated = _try_isolate_single_abs(lhs_ast, op, rhs_ast, var_sym)
    if isolated is None:
        return None

    u_ast, u_sym, rhs_sym, norm_op, prep_steps = isolated
    steps: list[str] = list(prep_steps)
    indent = "  " * depth
    var_name = var_sym.name
    u_txt = format_expr_ast(u_ast)
    rhs_txt = format_sympy_expr(rhs_sym, var_name)

    # Tentukan apakah dua kasus digabung dengan irisan (<, <=) atau gabungan (>, >=)
    is_intersection = norm_op in ("<", "<=")
    combine_word = "IRISAN (∩)" if is_intersection else "GABUNGAN (∪)"
    combine_symbol = "∩" if is_intersection else "∪"

    # Kasus khusus bila ruas kanan berupa konstanta (misal c < 0 atau c = 0)
    rhs_is_const = var_sym not in rhs_sym.free_symbols
    if rhs_is_const and compare_exact(rhs_sym, sp.Integer(0)) < 0:
        steps.append(
            f"{indent}• Periksa sifat dasar harga mutlak: untuk setiap bilangan real {var_name}, nilai |{u_txt}| selalu ≥ 0 (tidak pernah negatif)."
        )
        if is_intersection:
            steps.append(
                f"{indent}• Karena |{u_txt}| ≥ 0 tidak mungkin {format_op(norm_op)} {rhs_txt}, pertidaksamaan tidak memiliki solusi."
            )
            steps.append(
                f"{indent}• Verifikasi pemecahan dua kasus (digabung dengan {combine_word}):"
            )
            steps.append(f"{indent}  - Kasus 1 [ambil +({u_txt})]: {u_txt} {format_op(norm_op)} {rhs_txt}")
            steps.append(f"{indent}  - Kasus 2 [ambil -({u_txt})]: -({u_txt}) {format_op(norm_op)} {rhs_txt}")
            steps.append(f"{indent}  - Irisan keduanya menghasilkan himpunan kosong (∅).")
            return sp.EmptySet, steps, [], []
        else:
            steps.append(
                f"{indent}• Karena |{u_txt}| ≥ 0 selalu {format_op(norm_op)} {rhs_txt} untuk setiap {var_name} pada domain real."
            )
            steps.append(
                f"{indent}• Verifikasi pemecahan dua kasus (digabung dengan {combine_word}):"
            )
            steps.append(f"{indent}  - Kasus 1 [ambil +({u_txt})]: {u_txt} {format_op(norm_op)} {rhs_txt}")
            steps.append(f"{indent}  - Kasus 2 [ambil -({u_txt})]: -({u_txt}) {format_op(norm_op)} {rhs_txt}")
            if domain == sp.S.Reals:
                steps.append(f"{indent}  - Gabungan keduanya mencakup seluruh bilangan real (ℝ).")
            else:
                steps.append(
                    f"{indent}  - Gabungan keduanya pada domain real menghasilkan {format_interval_set(domain)}."
                )
            return domain, steps, [], []

    steps.append(
        f"{indent}• Pecah harga mutlak |{u_txt}| {format_op(norm_op)} {rhs_txt} menjadi dua kasus yang digabung dengan {combine_word}:"
    )

    # Bangun AST untuk +(u) dan -(u), serta AST untuk rhs_sym (menggunakan node asli jika tidak berubah)
    rhs_case_ast = _sympy_expr_to_simple_ast(rhs_sym, var_sym)
    pos_ast = u_ast
    neg_ast = UnaryNode("-", u_ast)

    # Kasus 1: +(u) <op> rhs
    steps.append(f"{indent}  [Kasus 1: ambil +({u_txt})]")
    sol1, steps1 = _solve_subproblem_with_steps(pos_ast, norm_op, rhs_case_ast, var_sym, domain, depth + 2)
    steps.extend(steps1)
    steps.append(f"{indent}  → Hasil Kasus 1 (HP₁): {format_interval_set(sol1)}")

    # Kasus 2: -(u) <op> rhs
    steps.append(f"{indent}  [Kasus 2: ambil -({u_txt})]")
    sol2, steps2 = _solve_subproblem_with_steps(neg_ast, norm_op, rhs_case_ast, var_sym, domain, depth + 2)
    steps.extend(steps2)
    steps.append(f"{indent}  → Hasil Kasus 2 (HP₂): {format_interval_set(sol2)}")

    # Gabungkan dua kasus
    if is_intersection:
        combined = sp.Intersection(sol1, sol2)
        steps.append(
            f"{indent}• Gabungkan kedua kasus dengan irisan (HP₁ {combine_symbol} HP₂): "
            f"{format_interval_set(sol1)} ∩ {format_interval_set(sol2)} = {format_interval_set(combined)}"
        )
    else:
        combined = sp.Union(sol1, sol2)
        steps.append(
            f"{indent}• Gabungkan kedua kasus dengan gabungan (HP₁ {combine_symbol} HP₂): "
            f"{format_interval_set(sol1)} ∪ {format_interval_set(sol2)} = {format_interval_set(combined)}"
        )

    # Verifikasi silang dengan mesin partisi eksak untuk jaminan 100% akurasi domain
    verified_set, critical_pts, records = _solve_ast_inequality_core(lhs_ast, op, rhs_ast, var_sym)
    if combined != verified_set:
        combined = verified_set

    return combined, steps, critical_pts, records


def _sympy_expr_to_simple_ast(expr: sp.Expr, var_sym: sp.Symbol) -> ExprNode:
    """Mengubah ekspresi SymPy kembali ke AST untuk keperluan sub-kasus."""
    if isinstance(expr, sp.Integer):
        return NumberNode(sp.Rational(int(expr)), str(int(expr)))
    if isinstance(expr, sp.Rational):
        return NumberNode(expr, f"{expr.p}/{expr.q}")
    if expr is sp.pi:
        return ConstNode("pi")
    if expr is sp.E:
        return ConstNode("e")
    if isinstance(expr, sp.Symbol):
        return VarNode(expr.name)
    if isinstance(expr, sp.Abs):
        return AbsNode(_sympy_expr_to_simple_ast(expr.args[0], var_sym))
    if expr.func.__name__ == "RealRoot":
        return RootNode(_sympy_expr_to_simple_ast(expr.args[0], var_sym), int(expr.args[1]))
    if isinstance(expr, sp.Pow):
        base, exp = expr.args
        if exp == sp.Rational(1, 2):
            return RootNode(_sympy_expr_to_simple_ast(base, var_sym), 2)
        if exp == -1:
            return BinOpNode("/", NumberNode(sp.Integer(1), "1"), _sympy_expr_to_simple_ast(base, var_sym))
        return BinOpNode("^", _sympy_expr_to_simple_ast(base, var_sym), _sympy_expr_to_simple_ast(exp, var_sym))
    if isinstance(expr, sp.Mul):
        args = expr.args
        cur = _sympy_expr_to_simple_ast(args[0], var_sym)
        for arg in args[1:]:
            cur = BinOpNode("*", cur, _sympy_expr_to_simple_ast(arg, var_sym))
        return cur
    if isinstance(expr, sp.Add):
        terms = list(expr.as_ordered_terms())
        cur = _sympy_expr_to_simple_ast(terms[0], var_sym)
        for t in terms[1:]:
            if isinstance(t, sp.Mul) and t.as_coeff_Mul()[0] < 0:
                cur = BinOpNode("-", cur, _sympy_expr_to_simple_ast(-t, var_sym))
            elif isinstance(t, (sp.Integer, sp.Rational)) and t < 0:
                cur = BinOpNode("-", cur, _sympy_expr_to_simple_ast(-t, var_sym))
            else:
                cur = BinOpNode("+", cur, _sympy_expr_to_simple_ast(t, var_sym))
        return cur
    raise SolveError(f"Tidak dapat mengonversi ekspresi SymPy ke AST: {expr}")


def _solve_subproblem_with_steps(
    lhs_ast: ExprNode,
    op: str,
    rhs_ast: ExprNode,
    var_sym: sp.Symbol,
    domain: sp.Set,
    depth: int = 0,
) -> tuple[sp.Set, list[str]]:
    """Menyelesaikan sub-pertidaksamaan dari suatu cabang kasus mutlak."""
    indent = "  " * depth
    abs_count = _count_abs_nodes(lhs_ast) + _count_abs_nodes(rhs_ast)

    # Jika masih memuat nilai mutlak tunggal bersarang (misal ||x - 2| - 3| <= 1)
    if abs_count >= 1:
        nested = _solve_single_abs_with_steps(lhs_ast, op, rhs_ast, var_sym, domain, depth)
        if nested is not None:
            sol_set, sub_steps, _, _ = nested
            return sol_set, sub_steps

    lhs_sym = ast_to_sympy(lhs_ast, var_sym)
    rhs_sym = ast_to_sympy(rhs_ast, var_sym)
    if abs_count == 0 and _is_pure_linear_sympy(lhs_sym, var_sym) and _is_pure_linear_sympy(rhs_sym, var_sym):
        return _solve_linear_with_steps(lhs_sym, op, rhs_sym, var_sym, domain, indent)

    sol_set, critical, records = _solve_ast_inequality_core(lhs_ast, op, rhs_ast, var_sym)
    sol_set = sp.Intersection(sol_set, domain)
    steps: list[str] = [
        f"{indent}• Selesaikan: {format_expr_ast(lhs_ast)} {format_op(op)} {format_expr_ast(rhs_ast)}"
    ]
    if critical:
        crit_str = ", ".join(format_sympy_number(c) for c in critical)
        steps.append(f"{indent}• Titik kritis: {var_sym.name} = {crit_str}")
    for rec in records:
        status = "memenuhi" if rec.accepted else "tidak memenuhi"
        steps.append(
            f"{indent}  - Interval {rec.label} (uji {var_sym.name} = {rec.sample_point}): {status}"
        )
    return sol_set, steps


def _solve_multi_abs_with_steps(
    lhs_ast: ExprNode,
    op: str,
    rhs_ast: ExprNode,
    var_sym: sp.Symbol,
    domain: sp.Set,
) -> tuple[sp.Set, list[str], list[sp.Expr], list[IntervalTestRecord]]:
    """
    Menyelesaikan pertidaksamaan harga mutlak majemuk (2+ mutlak) dengan
    pembagian daerah berdasarkan pembuat nol masing-masing nilai mutlak.
    """
    var_name = var_sym.name
    diff_ast = BinOpNode("-", lhs_ast, rhs_ast)
    abs_inners = _collect_abs_inners(diff_ast)

    steps: list[str] = []
    if domain != sp.S.Reals:
        steps.append(f"• Tentukan domain real yang valid: {format_interval_set(domain)}")

    split_pts: list[sp.Expr] = []
    zero_desc: list[str] = []
    for inner in abs_inners:
        zeros = _solve_node_equals_zero(inner, var_sym, domain)
        split_pts.extend(zeros)
        z_str = ", ".join(format_sympy_number(z) for z in zeros) if zeros else "tidak ada"
        zero_desc.append(f"|{format_expr_ast(inner)}| → pembuat nol: {z_str}")

    steps.append("• Cari pembuat nol dari setiap tanda nilai mutlak:")
    for desc in zero_desc:
        steps.append(f"  - {desc}")

    unique_splits = _deduplicate_sorted_points(split_pts)
    open_ivs, _ = _partition_set_at_points(domain, unique_splits)

    # Sajikan kasus per interval pembuat nol
    if open_ivs:
        steps.append("• Bagi garis bilangan menjadi daerah berdasarkan pembuat nol dan tentukan tanda tiap mutlak:")
        for idx, (low, high) in enumerate(open_ivs, start=1):
            sample = _pick_sample_point(low, high)
            # Susun interval dengan batas tertutup bila termasuk domain
            left_closed = low != -sp.oo and domain.contains(low) == sp.S.true
            right_closed = high != sp.oo and domain.contains(high) == sp.S.true and idx == len(open_ivs)
            region_iv = sp.Interval(low, high, left_open=not left_closed, right_open=not right_closed)

            lhs_smooth = _collapse_piecewise_to_smooth(lhs_ast, var_sym, sample)
            rhs_smooth = _collapse_piecewise_to_smooth(rhs_ast, var_sym, sample)

            region_lbl = format_interval_set(region_iv)
            steps.append(
                f"  Daerah {idx}: {var_name} ∈ {region_lbl}  ⇒  "
                f"{format_sympy_expr(lhs_smooth, var_name)} {format_op(op)} {format_sympy_expr(rhs_smooth, var_name)}"
            )

            # Hitung solusi lokal di daerah ini untuk ditampilkan
            local_sol, _, _ = _solve_ast_inequality_core(lhs_ast, op, rhs_ast, var_sym)
            local_piece = sp.Intersection(local_sol, region_iv)
            steps.append(f"    → Solusi pada Daerah {idx}: {format_interval_set(local_piece)}")

    sol_set, critical_pts, records = _solve_ast_inequality_core(lhs_ast, op, rhs_ast, var_sym)
    steps.append(f"• Gabungkan solusi seluruh daerah: HP = {format_interval_set(sol_set)}")
    return sol_set, steps, critical_pts, records


def _solve_general_with_steps(
    lhs_ast: ExprNode,
    op: str,
    rhs_ast: ExprNode,
    var_sym: sp.Symbol,
    domain: sp.Set,
    category: str,
) -> tuple[sp.Set, list[str], list[sp.Expr], list[IntervalTestRecord]]:
    """
    Menyelesaikan pertidaksamaan polinomial, pecahan rasional, pangkat, atau akar
    dengan langkah penentuan domain, titik kritis, dan uji titik per interval.
    """
    var_name = var_sym.name
    steps: list[str] = []

    if domain != sp.S.Reals:
        steps.append(
            f"• Tentukan domain real yang memenuhi syarat penyebut (≠ 0) dan akar genap (≥ 0): "
            f"D = {format_interval_set(domain)}"
        )

    lhs_sym = ast_to_sympy(lhs_ast, var_sym)
    rhs_sym = ast_to_sympy(rhs_ast, var_sym)
    diff_sym = sp.together(lhs_sym - rhs_sym)
    steps.append(
        f"• Pindahkan ke ruas kiri: {format_sympy_expr(diff_sym, var_name)} {format_op(op)} 0"
    )

    sol_set, critical_pts, records = _solve_ast_inequality_core(lhs_ast, op, rhs_ast, var_sym)

    if critical_pts:
        crit_str = ", ".join(format_sympy_number(c) for c in critical_pts)
        steps.append(f"• Titik kritis / batas pembagi interval: {var_name} = {crit_str}")
    else:
        steps.append("• Tidak ada titik pembuat nol real yang membagi garis bilangan.")

    if records:
        steps.append("• Uji tanda pada setiap interval:")
        for rec in records:
            verdict = "MEMENUHI ✓" if rec.accepted else "tidak memenuhi ✗"
            steps.append(
                f"  - {rec.label:20s} | uji {var_name} = {rec.sample_point:8s} → nilai = {rec.sample_value:12s} ({verdict})"
            )

    if critical_pts:
        boundary_notes: list[str] = []
        for pt in critical_pts:
            pt_s = format_sympy_number(pt)
            if domain.contains(pt) != sp.S.true:
                boundary_notes.append(f"{pt_s} (dikecualikan ○ — di luar domain)")
            elif sol_set.contains(pt) == sp.S.true:
                boundary_notes.append(f"{pt_s} (termasuk ●)")
            else:
                boundary_notes.append(f"{pt_s} (tidak termasuk ○)")
        steps.append("• Status titik batas: " + "; ".join(boundary_notes))

    return sol_set, steps, critical_pts, records


# ============================================================================
# Klasifikasi & Entry Point Utama Solver
# ============================================================================

def _solve_single_pair(
    lhs_ast: ExprNode,
    op: str,
    rhs_ast: ExprNode,
    var_sym: sp.Symbol,
) -> tuple[str, sp.Set, list[str], list[sp.Expr], sp.Set, list[IntervalTestRecord]]:
    """Menyelesaikan satu pasang pertidaksamaan ``lhs <op> rhs``."""
    diff_ast = BinOpNode("-", lhs_ast, rhs_ast)
    domain = compute_real_domain(diff_ast, var_sym)
    if domain == sp.EmptySet:
        steps = [
            f"• Bentuk pertidaksamaan: {format_expr_ast(lhs_ast)} {format_op(op)} {format_expr_ast(rhs_ast)}",
            "• Domain bilangan real kosong (syarat akar genap/penyebut tidak pernah terpenuhi secara bersamaan).",
            "• Himpunan Penyelesaian: ∅",
        ]
        return "Pertidaksamaan Domain Kosong", sp.EmptySet, steps, [], domain, []

    abs_count = _count_abs_nodes(lhs_ast) + _count_abs_nodes(rhs_ast)
    root_count = _count_root_nodes(lhs_ast) + _count_root_nodes(rhs_ast)

    lhs_sym = ast_to_sympy(lhs_ast, var_sym)
    rhs_sym = ast_to_sympy(rhs_ast, var_sym)

    # 1. Pertidaksamaan Linear (termasuk yang punya koefisien pecahan/akar konstanta)
    if abs_count == 0 and _is_pure_linear_sympy(lhs_sym, var_sym) and _is_pure_linear_sympy(rhs_sym, var_sym):
        sol_set, steps = _solve_linear_with_steps(lhs_sym, op, rhs_sym, var_sym, domain)
        sol_set = sp.Intersection(sol_set, domain)
        if domain != sp.S.Reals:
            steps.append(f"• Irisan dengan domain real {format_interval_set(domain)} → {format_interval_set(sol_set)}")
        steps.append(f"• Himpunan Penyelesaian: {format_interval_set(sol_set)}")
        # Hitung titik batas bila ada
        crit: list[sp.Expr] = []
        if isinstance(sol_set, sp.Interval):
            if sol_set.start != -sp.oo:
                crit.append(sol_set.start)
            if sol_set.end != sp.oo:
                crit.append(sol_set.end)
        return "Pertidaksamaan Linear", sol_set, steps, crit, domain, []

    # 2. Pertidaksamaan Harga Mutlak Tunggal (atau mutlak terluar bersarang)
    if abs_count >= 1:
        single_abs = _solve_single_abs_with_steps(lhs_ast, op, rhs_ast, var_sym, domain)
        if single_abs is not None:
            sol_set, steps, crit, recs = single_abs
            steps.append(f"• Himpunan Penyelesaian: {format_interval_set(sol_set)}")
            cat = (
                "Pertidaksamaan Harga Mutlak Bersarang"
                if abs_count > 1
                else "Pertidaksamaan Harga Mutlak"
            )
            return cat, sol_set, steps, crit, domain, recs

        # 3. Harga Mutlak Majemuk (2+ blok mutlak)
        sol_set, steps, crit, recs = _solve_multi_abs_with_steps(lhs_ast, op, rhs_ast, var_sym, domain)
        return "Pertidaksamaan Harga Mutlak Majemuk", sol_set, steps, crit, domain, recs

    # 4. Pertidaksamaan Kuadrat, Polinomial, Pecahan Rasional, Pangkat, atau Akar
    if domain != sp.S.Reals or not (lhs_sym - rhs_sym).is_polynomial(var_sym):
        category = (
            "Pertidaksamaan Akar / Irasional"
            if root_count > 0
            else "Pertidaksamaan Pecahan / Non-Linear"
        )
    else:
        deg = sp.Poly(sp.expand(lhs_sym - rhs_sym), var_sym).degree() if var_sym in (lhs_sym - rhs_sym).free_symbols else 0
        category = "Pertidaksamaan Kuadrat" if deg == 2 else "Pertidaksamaan Polinomial"

    sol_set, steps, crit, recs = _solve_general_with_steps(lhs_ast, op, rhs_ast, var_sym, domain, category)
    steps.append(f"• Himpunan Penyelesaian: {format_interval_set(sol_set)}")
    return category, sol_set, steps, crit, domain, recs


def solve_inequality(parsed: ParsedInequality) -> SolutionResult:
    """
    Menyelesaikan pertidaksamaan tunggal atau berantai secara lengkap dan eksak.
    """
    var_sym = sp.Symbol(parsed.var_name, real=True)

    # Pertidaksamaan tunggal: A <op> B
    if len(parsed.operators) == 1:
        category, sol_set, steps, crit, dom, recs = _solve_single_pair(
            parsed.expressions[0],
            parsed.operators[0],
            parsed.expressions[1],
            var_sym,
        )
        return SolutionResult(
            parsed=parsed,
            category=category,
            solution_set=sol_set,
            steps=steps,
            critical_points=crit,
            domain_set=dom,
            interval_records=recs,
        )

    # Pertidaksamaan berantai: A op1 B op2 C ...
    steps: list[str] = [
        f"• Bentuk pertidaksamaan berantai: {format_parsed_inequality(parsed)}",
        f"• Pecah menjadi {len(parsed.operators)} bagian pertidaksamaan yang harus dipenuhi bersamaan (IRISAN ∩):",
    ]
    sub_solutions: list[sp.Set] = []
    all_crit: list[sp.Expr] = []
    all_domains: list[sp.Set] = []

    for idx, op in enumerate(parsed.operators):
        left_e = parsed.expressions[idx]
        right_e = parsed.expressions[idx + 1]
        steps.append("")
        steps.append(
            f"[Bagian {idx + 1}] {format_expr_ast(left_e)} {format_op(op)} {format_expr_ast(right_e)}"
        )
        _cat, sub_sol, sub_steps, crit, dom, _recs = _solve_single_pair(
            left_e, op, right_e, var_sym
        )
        steps.extend(f"  {s}" for s in sub_steps)
        sub_solutions.append(sub_sol)
        all_crit.extend(crit)
        all_domains.append(dom)

    final_set = sub_solutions[0]
    for s in sub_solutions[1:]:
        final_set = sp.Intersection(final_set, s)

    final_dom = all_domains[0]
    for d in all_domains[1:]:
        final_dom = sp.Intersection(final_dom, d)

    parts_txt = " ∩ ".join(format_interval_set(s) for s in sub_solutions)
    steps.append("")
    steps.append(f"• Irisan seluruh bagian: {parts_txt} = {format_interval_set(final_set)}")

    return SolutionResult(
        parsed=parsed,
        category="Pertidaksamaan Berantai",
        solution_set=final_set,
        steps=steps,
        critical_points=_deduplicate_sorted_points(all_crit),
        domain_set=final_dom,
    )
