"""
Modul visualisasi Matplotlib untuk Intervly.

Menampilkan dua panel terpadu sesuai spesifikasi:
1. Grafik fungsi (y = ruas kiri dan y = ruas kanan) dengan penandaan jelas
   pada sumbu-x yang memenuhi pertidaksamaan.
2. Garis bilangan dengan bulatan penuh (<=, >=), bulatan kosong (<, >),
   serta daerah penyelesaian yang diarsir.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
import sympy as sp

from intervly.formatter import (
    exact_float,
    extract_boundary_points,
    format_expr_ast,
    format_interval_set,
    format_parsed_inequality,
    format_sympy_number,
    sorted_set_components,
)
from intervly.parser import (
    AbsNode,
    BinOpNode,
    ConstNode,
    ExprNode,
    NumberNode,
    RootNode,
    UnaryNode,
    VarNode,
)
from intervly.solver import SolutionResult


# ============================================================================
# Evaluator Numerik Aman (untuk Kurva Matplotlib)
# ============================================================================

def _eval_ast_numpy(node: ExprNode, x_arr: np.ndarray) -> np.ndarray:
    """
    Mengevaluasi AST ekspresi di atas array NumPy dengan aman tanpa warning
    untuk akar genap bilangan negatif, akar ganjil negatif, dan pembagian nol.
    """
    if isinstance(node, NumberNode):
        return np.full_like(x_arr, float(node.value), dtype=float)

    if isinstance(node, ConstNode):
        val = math.pi if node.name == "pi" else math.e
        return np.full_like(x_arr, val, dtype=float)

    if isinstance(node, VarNode):
        return x_arr.astype(float)

    if isinstance(node, UnaryNode):
        inner = _eval_ast_numpy(node.operand, x_arr)
        return -inner if node.op == "-" else inner

    if isinstance(node, AbsNode):
        return np.abs(_eval_ast_numpy(node.inner, x_arr))

    if isinstance(node, RootNode):
        rad = _eval_ast_numpy(node.radicand, x_arr)
        if node.degree % 2 == 0:
            safe_rad = np.where(rad >= 0.0, rad, np.nan)
            with np.errstate(invalid="ignore"):
                return np.power(safe_rad, 1.0 / node.degree)
        else:
            with np.errstate(invalid="ignore"):
                return np.sign(rad) * np.power(np.abs(rad), 1.0 / node.degree)

    if isinstance(node, BinOpNode):
        left = _eval_ast_numpy(node.left, x_arr)
        right = _eval_ast_numpy(node.right, x_arr)
        if node.op == "+":
            return left + right
        if node.op == "-":
            return left - right
        if node.op == "*":
            return left * right
        if node.op == "/":
            safe_right = np.where(np.abs(right) > 1e-9, right, np.nan)
            with np.errstate(divide="ignore", invalid="ignore"):
                return left / safe_right
        if node.op == "^":
            return _eval_numpy_power(node, left, right, x_arr)

    return np.full_like(x_arr, np.nan, dtype=float)


def _eval_numpy_power(
    node: BinOpNode,
    left: np.ndarray,
    right: np.ndarray,
    x_arr: np.ndarray,
) -> np.ndarray:
    """Mengevaluasi perpangkatan di atas NumPy, termasuk eksponen pecahan ganjil."""
    # Cek jika eksponen adalah pecahan konstan berpenyebut ganjil (misal x^(1/3))
    exp_rat = _try_ast_rational(node.right)
    if exp_rat is not None:
        if exp_rat.is_Integer:
            exp_i = int(exp_rat)
            with np.errstate(divide="ignore", invalid="ignore"):
                if exp_i <= 0:
                    safe_l = np.where(np.abs(left) > 1e-9, left, np.nan)
                    return np.power(safe_l, exp_i)
                return np.power(left, exp_i)
        p, q = exp_rat.p, exp_rat.q
        if q % 2 == 1:
            with np.errstate(divide="ignore", invalid="ignore"):
                root_val = np.sign(left) * np.power(np.abs(left), 1.0 / q)
                if p < 0:
                    root_val = np.where(np.abs(root_val) > 1e-9, root_val, np.nan)
                return np.power(root_val, p)
        else:
            with np.errstate(divide="ignore", invalid="ignore"):
                cond = (left > 0.0) if p < 0 else (left >= 0.0)
                safe_l = np.where(cond, left, np.nan)
                return np.power(safe_l, float(exp_rat))

    with np.errstate(divide="ignore", invalid="ignore"):
        safe_l = np.where(left > 0.0, left, np.nan)
        return np.power(safe_l, right)


def _try_ast_rational(node: ExprNode) -> Optional[sp.Rational]:
    if isinstance(node, NumberNode):
        return node.value
    if isinstance(node, UnaryNode):
        v = _try_ast_rational(node.operand)
        return (-v if node.op == "-" else v) if v is not None else None
    if isinstance(node, BinOpNode):
        l = _try_ast_rational(node.left)
        r = _try_ast_rational(node.right)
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
    return None


def _mask_asymptotes(y: np.ndarray, y_clip: float) -> np.ndarray:
    """Memutus garis plot di titik asimtot vertikal agar tidak ada garis vertikal palsu."""
    cleaned = np.where(np.abs(y) <= y_clip, y, np.nan)
    diffs = np.abs(np.diff(cleaned))
    jump_idx = np.where(
        (diffs > max(8.0, 0.45 * y_clip))
        & (cleaned[:-1] * cleaned[1:] < 0)
    )[0]
    if len(jump_idx) > 0:
        cleaned = cleaned.copy()
        cleaned[jump_idx] = np.nan
    return cleaned


# ============================================================================
# Penentuan Jendela Koordinat (x_min, x_max, y_min, y_max)
# ============================================================================

def _compute_view_xlim(result: SolutionResult) -> tuple[float, float]:
    """Menentukan rentang sumbu-x yang proporsional terhadap titik kritis dan HP."""
    pts: list[float] = []

    for bp in extract_boundary_points(result.solution_set):
        val = exact_float(bp.value)
        if math.isfinite(val):
            pts.append(val)

    for cp in result.critical_points:
        val = exact_float(cp)
        if math.isfinite(val):
            pts.append(val)

    # Tambahkan juga puncak/pembuat nol nilai mutlak agar grafik terlihat utuh
    # (misal |x + 1| < -2 punya puncak grafik di x = -1 walau HP kosong)
    _collect_abs_vertex_hints(result.parsed.expressions, result.parsed.var_name, pts)

    if not pts:
        return -6.0, 6.0

    p_min = min(pts)
    p_max = max(pts)
    span = max(p_max - p_min, 4.0)
    pad = 0.45 * span + 1.5
    return p_min - pad, p_max + pad


def _collect_abs_vertex_hints(nodes: list[ExprNode], var_name: str, pts: list[float]) -> None:
    """Mencari perkiraan titik puncak mutlak sederhana ax + b = 0 untuk pusatkan plot."""
    var_sym = sp.Symbol(var_name, real=True)

    def _walk(node: ExprNode) -> None:
        if isinstance(node, AbsNode):
            # Cek cepat apakah inner berbentuk ax + b
            from intervly.solver import ast_to_sympy

            try:
                expr = ast_to_sympy(node.inner, var_sym)
                if expr.is_polynomial(var_sym) and sp.Poly(expr, var_sym).degree() == 1:
                    roots = sp.solve(expr, var_sym)
                    for r in roots:
                        val = exact_float(r)
                        if math.isfinite(val):
                            pts.append(val)
            except Exception:
                pass
            _walk(node.inner)
        elif isinstance(node, UnaryNode):
            _walk(node.operand)
        elif isinstance(node, RootNode):
            _walk(node.radicand)
        elif isinstance(node, BinOpNode):
            _walk(node.left)
            _walk(node.right)

    for n in nodes:
        _walk(n)


def _compute_view_ylim(curves: list[np.ndarray]) -> tuple[float, float]:
    """Menentukan batas sumbu-y yang nyaman dan tahan terhadap asimtot ekstrem."""
    finite_vals = np.concatenate([c[np.isfinite(c)] for c in curves if np.any(np.isfinite(c))])
    if finite_vals.size == 0:
        return -5.0, 5.0

    low_q = float(np.percentile(finite_vals, 3))
    high_q = float(np.percentile(finite_vals, 97))

    # Pastikan sumbu-x (y = 0) selalu terlihat jelas di grafik
    low_y = min(low_q, 0.0)
    high_y = max(high_q, 0.0)
    span = max(high_y - low_y, 4.0)

    # Jika rentang wajar (bukan meledak akibat asimtot), gunakan nilai penuh
    abs_min = float(np.min(finite_vals))
    abs_max = float(np.max(finite_vals))
    if abs_max - abs_min <= 4.0 * span:
        low_y = min(abs_min, 0.0)
        high_y = max(abs_max, 0.0)
        span = max(high_y - low_y, 4.0)

    pad = 0.22 * span + 0.8
    return low_y - pad, high_y + pad


# ============================================================================
# Fungsi Utama Pembuatan & Penampilan Grafik + Garis Bilangan
# ============================================================================

def build_solution_figure(result: SolutionResult) -> Figure:
    """
    Membangun figur Matplotlib berisi dua panel:
    - Panel atas: Grafik fungsi ruas kiri & kanan beserta penandaan sumbu-x.
    - Panel bawah: Garis bilangan dengan bulatan penuh/kosong dan arsiran.
    """
    var_name = result.parsed.var_name
    x_min, x_max = _compute_view_xlim(result)
    x_grid = np.linspace(x_min, x_max, 1600)

    # Evaluasi seluruh ekspresi (2 untuk pertidaksamaan biasa, 3+ untuk berantai)
    raw_curves = [_eval_ast_numpy(expr, x_grid) for expr in result.parsed.expressions]
    y_min, y_max = _compute_view_ylim(raw_curves)
    y_clip = max(abs(y_min), abs(y_max)) * 2.5 + 10.0
    curves = [_mask_asymptotes(c, y_clip) for c in raw_curves]

    fig, (ax_graph, ax_line) = plt.subplots(
        2,
        1,
        figsize=(10.5, 7.6),
        gridspec_kw={"height_ratios": [3.1, 1.45]},
    )
    fig.patch.set_facecolor("#ffffff")

    title_expr = format_parsed_inequality(result.parsed)
    fig.suptitle(
        f"Visualisasi Intervly:  {title_expr}\nHP = {result.hp_interval}",
        fontsize=13,
        fontweight="bold",
        color="#111827",
        y=0.97,
    )

    _draw_function_graph(ax_graph, result, x_grid, curves, x_min, x_max, y_min, y_max, var_name)
    _draw_number_line(ax_line, result, x_min, x_max, var_name)

    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.92])
    return fig


def _draw_function_graph(
    ax_graph,
    result: SolutionResult,
    x_grid: np.ndarray,
    curves: list[np.ndarray],
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    var_name: str,
) -> None:
    """Menggambar panel atas: grafik fungsi dan daerah pemenuhan pada sumbu-x."""
    ax_graph.set_facecolor("#fafafa")
    ax_graph.grid(True, linestyle=":", color="#cbd5e1", linewidth=0.8, zorder=0)

    # Garis sumbu-x dan sumbu-y referensi
    ax_graph.axhline(0, color="#475569", linewidth=1.2, zorder=1)
    if x_min <= 0 <= x_max:
        ax_graph.axvline(0, color="#94a3b8", linewidth=1.0, linestyle="--", zorder=1)

    # Plot setiap kurva fungsi menggunakan ax.plot
    palette = ["#2563eb", "#dc2626", "#7c3aed", "#d97706"]
    styles = ["-", "--", "-.", ":"]
    for idx, (expr_ast, y_vals) in enumerate(zip(result.parsed.expressions, curves)):
        label_txt = f"y = {format_expr_ast(expr_ast)}"
        ax_graph.plot(
            x_grid,
            y_vals,
            color=palette[idx % len(palette)],
            linestyle=styles[idx % len(styles)],
            linewidth=2.3,
            label=label_txt,
            zorder=3,
        )

    # Tandai asimtot vertikal (titik kritis yang dikecualikan dari domain)
    for cp in result.critical_points:
        if result.domain_set.contains(cp) != sp.S.true:
            cp_f = exact_float(cp)
            if x_min < cp_f < x_max:
                ax_graph.axvline(
                    cp_f,
                    color="#94a3b8",
                    linestyle=":",
                    linewidth=1.3,
                    zorder=2,
                )

    # Tandai daerah pada sumbu-x yang memenuhi pertidaksamaan
    sol_set = result.solution_set
    if sol_set == sp.EmptySet:
        ax_graph.text(
            0.5,
            0.90,
            "HP = ∅  (Tidak ada nilai pada sumbu-x yang memenuhi)",
            transform=ax_graph.transAxes,
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold",
            color="#991b1b",
            bbox=dict(boxstyle="round,pad=0.35", facecolor="#fee2e2", edgecolor="#ef4444"),
            zorder=7,
        )
    elif sol_set == sp.S.Reals:
        ax_graph.axvspan(x_min, x_max, color="#22c55e", alpha=0.14, zorder=1)
        ax_graph.plot(
            [x_min, x_max],
            [0, 0],
            color="#16a34a",
            linewidth=5.5,
            label="Daerah memenuhi pada sumbu-x (ℝ)",
            zorder=4,
        )
    else:
        labeled_region = False
        for comp in sorted_set_components(sol_set):
            if isinstance(comp, sp.Interval):
                seg_a = x_min if comp.start == -sp.oo else max(x_min, exact_float(comp.start))
                seg_b = x_max if comp.end == sp.oo else min(x_max, exact_float(comp.end))
                if seg_b > seg_a:
                    ax_graph.axvspan(seg_a, seg_b, color="#22c55e", alpha=0.14, zorder=1)
                    ax_graph.plot(
                        [seg_a, seg_b],
                        [0, 0],
                        color="#16a34a",
                        linewidth=5.5,
                        solid_capstyle="butt",
                        label=None if labeled_region else "Daerah memenuhi pada sumbu-x",
                        zorder=4,
                    )
                    labeled_region = True

        # Tandai titik batas pada sumbu-x & titik potong kurva dengan garis pandu vertikal
        boundaries = extract_boundary_points(sol_set)
        labeled_point = False
        for bp in boundaries:
            bx = exact_float(bp.value)
            if x_min <= bx <= x_max:
                # Titik batas pada sumbu-x (bulatan penuh atau kosong)
                pt_label = None
                if not labeled_region and not labeled_point and bp.included:
                    pt_label = "Titik memenuhi pada sumbu-x"
                    labeled_point = True
                if bp.included:
                    ax_graph.scatter(
                        [bx],
                        [0.0],
                        s=90,
                        facecolor="#16a34a",
                        edgecolor="#14532d",
                        linewidths=1.8,
                        label=pt_label,
                        zorder=6,
                    )
                else:
                    ax_graph.scatter(
                        [bx],
                        [0.0],
                        s=90,
                        facecolor="white",
                        edgecolor="#16a34a",
                        linewidths=2.2,
                        zorder=6,
                    )

                # Garis putus-putus vertikal ke titik potong kurva pada x = bx jika terdefinisi
                y_candidates = [
                    float(_eval_ast_numpy(expr, np.array([bx]))[0])
                    for expr in result.parsed.expressions
                ]
                y_at_b = y_candidates[0]
                if len(y_candidates) >= 2:
                    # Pilih kurva yang saling berpotongan di x = bx (penting untuk berantai)
                    matched_y = None
                    for i in range(len(y_candidates) - 1):
                        yi, yj = y_candidates[i], y_candidates[i + 1]
                        if np.isfinite(yi) and np.isfinite(yj) and abs(yi - yj) < 1e-5:
                            matched_y = yi
                            break
                    if matched_y is not None:
                        y_at_b = matched_y

                if np.isfinite(y_at_b) and y_min <= y_at_b <= y_max:
                    ax_graph.plot(
                        [bx, bx],
                        [0.0, y_at_b],
                        color="#15803d",
                        linestyle=":",
                        linewidth=1.2,
                        alpha=0.8,
                        zorder=2,
                    )
                    ax_graph.scatter(
                        [bx],
                        [y_at_b],
                        s=45,
                        facecolor="#f59e0b" if bp.included else "white",
                        edgecolor="#b45309",
                        linewidths=1.6,
                        zorder=5,
                    )

    ax_graph.set_xlim(x_min, x_max)
    ax_graph.set_ylim(y_min, y_max)
    ax_graph.set_xlabel(f"Sumbu {var_name}", fontsize=10, fontweight="bold")
    ax_graph.set_ylabel("y", fontsize=10, fontweight="bold")
    ax_graph.set_title("Grafik Fungsi & Daerah Memenuhi pada Sumbu-x", fontsize=11, fontweight="bold", pad=8)
    ax_graph.legend(loc="best", fontsize=9, framealpha=0.92)


def _draw_number_line(
    ax_line,
    result: SolutionResult,
    x_min: float,
    x_max: float,
    var_name: str,
) -> None:
    """
    Menggambar panel bawah: Garis bilangan dengan bulatan penuh/kosong dan arsiran.

    Menggunakan:
    - ``ax.plot`` untuk garis bilangan & segmen penyelesaian
    - ``ax.fill_between`` untuk arsiran wajib pada daerah penyelesaian
    - ``ax.scatter`` untuk titik batas (bulatan kosong memakai ``facecolor='white'``)
    """
    ax_line.set_facecolor("#ffffff")
    sol_set = result.solution_set

    # Garis bilangan dasar menggunakan ax.plot
    ax_line.plot([x_min, x_max], [0, 0], color="#334155", linewidth=2.2, zorder=2)

    # Panah ujung -∞ dan +∞
    span = x_max - x_min
    ax_line.annotate(
        "",
        xy=(x_min, 0),
        xytext=(x_min + 0.03 * span, 0),
        arrowprops=dict(arrowstyle="-|>", color="#334155", lw=2.0),
        zorder=7,
    )
    ax_line.annotate(
        "",
        xy=(x_max, 0),
        xytext=(x_max - 0.03 * span, 0),
        arrowprops=dict(arrowstyle="-|>", color="#334155", lw=2.0),
        zorder=7,
    )

    if sol_set == sp.EmptySet:
        ax_line.text(
            0.5,
            0.70,
            "Himpunan Penyelesaian: ∅ (Himpunan Kosong — tidak ada daerah yang diarsir)",
            transform=ax_line.transAxes,
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold",
            color="#991b1b",
        )
    elif sol_set == sp.S.Reals:
        ax_line.plot([x_min, x_max], [0, 0], color="#16a34a", linewidth=6.0, zorder=3)
        ax_line.fill_between(
            [x_min + 0.015 * span, x_max - 0.015 * span],
            -0.28,
            0.28,
            facecolor="#86efac",
            alpha=0.45,
            hatch="///",
            edgecolor="#15803d",
            linewidth=0.8,
            zorder=1,
        )
        ax_line.annotate(
            "",
            xy=(x_min, 0),
            xytext=(x_min + 0.04 * span, 0),
            arrowprops=dict(arrowstyle="-|>", color="#16a34a", lw=2.8),
            zorder=8,
        )
        ax_line.annotate(
            "",
            xy=(x_max, 0),
            xytext=(x_max - 0.04 * span, 0),
            arrowprops=dict(arrowstyle="-|>", color="#16a34a", lw=2.8),
            zorder=8,
        )
        ax_line.text(
            0.5,
            0.80,
            "Daerah Penyelesaian: Seluruh Bilangan Real (ℝ / (-∞, ∞))",
            transform=ax_line.transAxes,
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold",
            color="#14532d",
        )
    else:
        for comp in sorted_set_components(sol_set):
            if isinstance(comp, sp.Interval):
                seg_a = x_min if comp.start == -sp.oo else max(x_min, exact_float(comp.start))
                seg_b = x_max if comp.end == sp.oo else min(x_max, exact_float(comp.end))
                if seg_b > seg_a:
                    ax_line.plot(
                        [seg_a, seg_b],
                        [0, 0],
                        color="#16a34a",
                        linewidth=6.0,
                        solid_capstyle="butt",
                        zorder=3,
                    )
                    fill_a = seg_a + (0.015 * span if comp.start == -sp.oo else 0.0)
                    fill_b = seg_b - (0.015 * span if comp.end == sp.oo else 0.0)
                    if fill_b > fill_a:
                        ax_line.fill_between(
                            [fill_a, fill_b],
                            -0.28,
                            0.28,
                            facecolor="#86efac",
                            alpha=0.45,
                            hatch="///",
                            edgecolor="#15803d",
                            linewidth=0.8,
                            zorder=1,
                        )

                    if comp.start == -sp.oo:
                        ax_line.annotate(
                            "",
                            xy=(x_min, 0),
                            xytext=(x_min + 0.04 * span, 0),
                            arrowprops=dict(arrowstyle="-|>", color="#16a34a", lw=2.8),
                            zorder=8,
                        )
                    if comp.end == sp.oo:
                        ax_line.annotate(
                            "",
                            xy=(x_max, 0),
                            xytext=(x_max - 0.04 * span, 0),
                            arrowprops=dict(arrowstyle="-|>", color="#16a34a", lw=2.8),
                            zorder=8,
                        )

        # Gambar titik batas memakai ax.scatter
        boundaries = extract_boundary_points(sol_set)
        min_gap = 0.065 * (x_max - x_min)
        prev_x: Optional[float] = None
        alt_level = 0

        for bp in boundaries:
            bx = exact_float(bp.value)
            if not (x_min <= bx <= x_max):
                continue

            if bp.included:
                # Bulatan penuh (≤, ≥, atau titik tunggal)
                ax_line.scatter(
                    [bx],
                    [0.0],
                    s=140,
                    facecolor="#16a34a",
                    edgecolor="#14532d",
                    linewidths=2.0,
                    zorder=6,
                )
            else:
                # Bulatan kosong (<, >, atau titik pengecualian domain)
                ax_line.scatter(
                    [bx],
                    [0.0],
                    s=140,
                    facecolor="white",
                    edgecolor="#16a34a",
                    linewidths=2.5,
                    zorder=6,
                )

            # Hindari label saling tumpang tindih bila dua titik batas sangat dekat
            if prev_x is not None and abs(bx - prev_x) < min_gap:
                alt_level = (alt_level + 1) % 2
            else:
                alt_level = 0
            prev_x = bx

            y_lbl = -0.48 if alt_level == 0 else -0.74
            lbl_text = format_sympy_number(bp.value)
            ax_line.text(
                bx,
                y_lbl,
                lbl_text,
                ha="center",
                va="top",
                fontsize=9.5,
                fontweight="bold",
                color="#0f172a",
                bbox=dict(boxstyle="round,pad=0.15", facecolor="#ffffff", edgecolor="none", alpha=0.8),
            )

    # Atur tampilan sumbu agar tampak bersih seperti garis bilangan buku teks
    ax_line.set_xlim(x_min, x_max)
    ax_line.set_ylim(-1.02, 0.95)
    ax_line.set_yticks([])
    ax_line.spines["left"].set_visible(False)
    ax_line.spines["right"].set_visible(False)
    ax_line.spines["top"].set_visible(False)
    ax_line.spines["bottom"].set_position(("data", -0.95))
    ax_line.spines["bottom"].set_color("#cbd5e1")
    ax_line.tick_params(axis="x", labelsize=8.5, colors="#64748b")
    ax_line.set_xlabel(f"Garis Bilangan ({var_name} ∈ ℝ)", fontsize=10, fontweight="bold")
    ax_line.set_title("Garis Bilangan & Daerah Penyelesaian", fontsize=11, fontweight="bold", pad=6)

    legend_handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor="#16a34a",
            markeredgecolor="#14532d",
            markeredgewidth=1.8,
            markersize=8,
            label="Bulatan penuh (≤, ≥)",
        ),
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor="white",
            markeredgecolor="#16a34a",
            markeredgewidth=2.2,
            markersize=8,
            label="Bulatan kosong (<, >)",
        ),
        Patch(
            facecolor="#86efac",
            edgecolor="#15803d",
            hatch="///",
            alpha=0.5,
            label="Daerah diarsir",
        ),
    ]
    ax_line.legend(
        handles=legend_handles,
        loc="upper right",
        ncol=3,
        fontsize=8.2,
        framealpha=0.92,
    )


def save_solution_plot(result: SolutionResult, output_path: str | Path) -> Path:
    """Menyimpan figur grafik dan garis bilangan ke file PNG/PDF/SVG."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig = build_solution_figure(result)
    try:
        fig.savefig(out, dpi=150, bbox_inches="tight")
    finally:
        plt.close(fig)
    return out


def show_solution_plot(result: SolutionResult) -> None:
    """Menampilkan jendela grafik dan garis bilangan Matplotlib secara interaktif."""
    fig = build_solution_figure(result)
    try:
        plt.show()
    finally:
        plt.close(fig)
