"""
Intervly (Versi Sederhana) — Penyelesai Pertidaksamaan Linear & Harga Mutlak.

Mendukung bentuk linear: ax + b (<, <=, >, >=) c
dan harga mutlak      : |ax + b| (<, <=, >, >=) c
(Tanpa input kuadrat/pangkat, akar, maupun pecahan.)
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from fractions import Fraction
import re
import sys
from typing import Optional

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

# Interval: (lo, lo_inc, hi, hi_inc); None pada lo = -∞, None pada hi = +∞.
Interval = tuple[Optional[Fraction], bool, Optional[Fraction], bool]
SolutionSet = list[Interval]

OP_SYM = {"<": "<", "<=": "≤", ">": ">", ">=": "≥"}
OP_FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}
EMPTY: SolutionSet = []
REALS: SolutionSet = [(None, False, None, False)]

MANDATORY_TESTS = [
    ("3x - 2 >= 4", "[2, ∞)"),
    ("|x - 2| < 3", "(-1, 5)"),
    ("|2x + 1| >= 5", "(-∞, -3] ∪ [2, ∞)"),
    ("|x + 1| < -2", "∅"),
    ("|x + 1| >= -2", "(-∞, ∞)  (ℝ)"),
    ("-2x + 4 > 0", "(-∞, 2)"),
]


@dataclass(frozen=True)
class Problem:
    kind: str  # "linear" atau "abs"
    a: Fraction
    b: Fraction
    op: str
    c: Fraction
    raw: str
    rhs_a: Fraction = Fraction(0)


# --- 1. Pemformatan Angka, Himpunan Penyelesaian (HP), & Garis Bilangan Teks ---

def fmt_num(v: Fraction) -> str:
    return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def fmt_lin(a: Fraction, b: Fraction) -> str:
    if a == 0:
        return fmt_num(b)
    ax = "x" if a == 1 else ("-x" if a == -1 else f"{fmt_num(a)}x")
    if b == 0:
        return ax
    return f"{ax} + {fmt_num(b)}" if b > 0 else f"{ax} - {fmt_num(-b)}"


def fmt_hp(sol: SolutionSet) -> str:
    if not sol:
        return "∅"
    if sol == REALS:
        return "(-∞, ∞)  (ℝ)"
    out = []
    for lo, li, hi, hi_inc in sol:
        if lo is not None and lo == hi and li and hi_inc:
            out.append("{" + fmt_num(lo) + "}")
        else:
            lb = "[" if (lo is not None and li) else "("
            rb = "]" if (hi is not None and hi_inc) else ")"
            out.append(f"{lb}{'-∞' if lo is None else fmt_num(lo)}, {'∞' if hi is None else fmt_num(hi)}{rb}")
    return " ∪ ".join(out)


def get_bounds(sol: SolutionSet) -> list[tuple[Fraction, bool]]:
    pts: dict[Fraction, bool] = {}
    for lo, li, hi, hi_inc in sol:
        if lo is not None:
            pts[lo] = pts.get(lo, False) or li
        if hi is not None:
            pts[hi] = pts.get(hi, False) or hi_inc
    return sorted(pts.items())


def ascii_line(sol: SolutionSet) -> str:
    if not sol:
        return "  ◄──────────────────────────────────────►  (∅ / himpunan kosong)"
    if sol == REALS:
        return "  ◄══════════════════════════════════════►  (ℝ / seluruh bilangan real)"
    bounds = get_bounds(sol)
    w = 42
    cols = [w // 2] if len(bounds) == 1 else [10, w - 11]
    chars = ["─"] * w
    chars[0], chars[-1] = "◄", "►"

    def contains(x: Fraction) -> bool:
        return any(
            (lo is None or (x >= lo if li else x > lo))
            and (hi is None or (x <= hi if hi_inc else x < hi))
            for lo, li, hi, hi_inc in sol
        )

    edges: list[Optional[Fraction]] = [None] + [p for p, _ in bounds] + [None]
    pos = [1] + cols + [w - 1]
    for i in range(len(edges) - 1):
        lv, rv = edges[i], edges[i + 1]
        sample = (rv - 1) if lv is None else ((lv + 1) if rv is None else (lv + rv) / 2)
        if contains(sample):
            for c in range(pos[i] + (1 if i > 0 else 0), pos[i + 1]):
                chars[c] = "═"
    for col, (_, inc) in zip(cols, bounds):
        chars[col] = "●" if inc else "○"

    labels = [" "] * (w + 10)
    for col, (val, _) in zip(cols, bounds):
        lbl = fmt_num(val)
        start = max(0, col - len(lbl) // 2)
        labels[start : start + len(lbl)] = list(lbl)
    return f"  {''.join(chars)}\n  {''.join(labels).rstrip()}"


# --- 2. Operasi Interval (Normalisasi, Irisan, Gabungan) ---

def _lo_key(lo: Optional[Fraction], li: bool) -> tuple[float, int]:
    return (float("-inf") if lo is None else float(lo), 0 if li else 1)


def _hi_key(hi: Optional[Fraction], hi_inc: bool) -> tuple[float, int]:
    return (float("inf") if hi is None else float(hi), 1 if hi_inc else 0)


def normalize_set(ivs: SolutionSet) -> SolutionSet:
    if not ivs:
        return []
    ordered = sorted(ivs, key=lambda iv: _lo_key(iv[0], iv[1]))
    merged: SolutionSet = [ordered[0]]
    for lo, li, hi, hi_inc in ordered[1:]:
        plo, pli, phi, phi_inc = merged[-1]
        if phi is None:
            continue
        if lo is None or lo < phi or (lo == phi and (li or phi_inc)):
            if _hi_key(hi, hi_inc) > _hi_key(phi, phi_inc):
                merged[-1] = (plo, pli, hi, hi_inc)
        else:
            merged.append((lo, li, hi, hi_inc))
    return merged


def intersect_sets(s1: SolutionSet, s2: SolutionSet) -> SolutionSet:
    res: SolutionSet = []
    for l1, li1, h1, hi1 in s1:
        for l2, li2, h2, hi2 in s2:
            lo, li = (l1, li1) if _lo_key(l1, li1) >= _lo_key(l2, li2) else (l2, li2)
            hi, hi_inc = (h1, hi1) if _hi_key(h1, hi1) <= _hi_key(h2, hi2) else (h2, hi2)
            if lo is None or hi is None or lo < hi or (lo == hi and li and hi_inc):
                res.append((lo, li, hi, hi_inc))
    return normalize_set(res)


# --- 3. Parser Input (Tolak Kuadrat/Pangkat, Akar, & Pecahan) ---

def _validate_allowed(text: str) -> None:
    low = text.lower()
    if any(k in low for k in ("/", "÷", "frac", "pecahan")):
        raise ValueError("Input pecahan tidak diizinkan pada versi sederhana ini.")
    if any(k in low for k in ("^", "**", "pangkat")) or any(ch in text for ch in "⁰¹²³⁴⁵⁶⁷⁸⁹"):
        raise ValueError("Input kuadrat/pangkat tidak diizinkan pada versi sederhana ini.")
    if any(k in low for k in ("√", "∛", "∜", "sqrt", "cbrt", "akar", "root")):
        raise ValueError("Input akar tidak diizinkan pada versi sederhana ini.")


def parse_linear(text: str) -> tuple[Fraction, Fraction]:
    if not text.strip():
        raise ValueError("Ekspresi tidak boleh kosong.")
    if re.search(r"\d\s+\d|[xX]\s+[xX\d]", text):
        raise ValueError(f"Penulisan '{text}' tidak valid.")
    compact = re.sub(r"\s+", "", text)
    if "(" in compact or ")" in compact:
        raise ValueError("Gunakan bentuk langsung ax + b atau |ax + b| tanpa tanda kurung.")

    term_re = re.compile(r"[+-]?(?:\d+(?:\.\d+)?\*?[xX]|\d+(?:\.\d+)?|[xX])")
    pos, a, b = 0, Fraction(0), Fraction(0)
    while pos < len(compact):
        m = term_re.match(compact, pos)
        if not m:
            if "*" in compact[pos:] and "x" in compact.lower():
                raise ValueError("Input kuadrat atau perkalian variabel tidak diizinkan.")
            raise ValueError(f"Suku tidak dikenali di '{text}' (gunakan variabel x, angka, +, -).")
        tok = m.group(0)
        if pos > 0 and tok[0] not in "+-":
            raise ValueError(f"Operator '+' atau '-' hilang pada '{text}'.")
        pos = m.end()
        if tok.lower().endswith("x"):
            coef = tok[:-1].rstrip("*")
            a += 1 if coef in ("", "+") else (-1 if coef == "-" else Fraction(coef))
        else:
            b += Fraction(tok)
    return a, b


def parse_inequality(raw: str) -> Problem:
    if not raw or not raw.strip():
        raise ValueError("Masukan pertidaksamaan masih kosong.")
    text = raw.strip()
    for src, dst in (("≤", "<="), ("≥", ">="), ("−", "-"), ("–", "-"), ("×", "*"), ("·", "*")):
        text = text.replace(src, dst)

    _validate_allowed(text)
    if "=<" in text or "=>" in text:
        raise ValueError("Penulisan tidak baku. Gunakan '<=' atau '>='.")
    if re.search(r"(?<![<>])=", text):
        raise ValueError("Gunakan tanda pertidaksamaan (<, <=, >, >=), bukan '='.")

    ops = list(re.finditer(r"<=|>=|<|>", text))
    if len(ops) != 1:
        msg = "Tanda pertidaksamaan (<, <=, >, >=) tidak ditemukan." if not ops else "Hanya mendukung satu tanda pertidaksamaan."
        raise ValueError(msg)

    m = ops[0]
    left, op, right = text[: m.start()].strip(), m.group(0), text[m.end() :].strip()
    if not left or not right:
        raise ValueError("Kedua ruas pertidaksamaan harus diisi.")
    if "|" in right and "|" not in left:
        left, op, right = right, OP_FLIP[op], left

    if "|" in left or "|" in right:
        if "|" in right or left.count("|") != 2 or not (left.startswith("|") and left.endswith("|")):
            raise ValueError("Hanya mendukung satu harga mutlak berbentuk |ax + b| <op> c.")
        a, b = parse_linear(left[1:-1])
        ca, cb = parse_linear(right)
        if ca != 0:
            raise ValueError("Ruas kanan harga mutlak harus konstanta (|ax + b| tanda c).")
        return Problem("abs", a, b, op, cb, raw.strip())

    a1, b1 = parse_linear(left)
    a2, b2 = parse_linear(right)
    return Problem("linear", a1 - a2, b1, op, b2, raw.strip(), rhs_a=a2)


# --- 4. Penyelesai & Langkah Perhitungan ---

def solve_linear(a: Fraction, b: Fraction, op: str, c: Fraction, indent: str = "") -> tuple[SolutionSet, list[str]]:
    steps = [f"{indent}• Bentuk pertidaksamaan: {fmt_lin(a, b)} {OP_SYM[op]} {fmt_num(c)}"]
    rhs = c - b
    if b != 0:
        steps.append(f"{indent}• Pindahkan konstanta: {fmt_lin(a, Fraction(0))} {OP_SYM[op]} {fmt_num(rhs)}")
    if a == 0:
        ok = {"<": 0 < rhs, "<=": 0 <= rhs, ">": 0 > rhs, ">=": 0 >= rhs}[op]
        steps.append(f"{indent}• Hasil 0 {OP_SYM[op]} {fmt_num(rhs)} → selalu {'BENAR (x ∈ ℝ)' if ok else 'SALAH (∅)'}.")
        return (REALS if ok else EMPTY), steps

    bound = rhs / a
    if a > 0:
        f_op = op
        if a != 1:
            steps.append(f"{indent}• Bagi dengan {fmt_num(a)} (positif, tanda tetap): x {OP_SYM[f_op]} {fmt_num(bound)}")
    else:
        f_op = OP_FLIP[op]
        steps.append(f"{indent}• Bagi dengan {fmt_num(a)} (negatif → tanda berbalik dari {OP_SYM[op]} ke {OP_SYM[f_op]}): x {OP_SYM[f_op]} {fmt_num(bound)}")
    inc = f_op in ("<=", ">=")
    return ([(None, False, bound, inc)] if f_op in ("<", "<=") else [(bound, inc, None, False)]), steps


def solve_problem(prob: Problem) -> tuple[SolutionSet, list[str]]:
    if prob.kind == "linear":
        sol, steps = solve_linear(prob.a, prob.b, prob.op, prob.c)
        steps.append(f"• Himpunan Penyelesaian (HP): {fmt_hp(sol)}")
        return sol, steps

    inner, op_s = fmt_lin(prob.a, prob.b), OP_SYM[prob.op]
    is_irisan = prob.op in ("<", "<=")
    comb = "IRISAN (∩)" if is_irisan else "GABUNGAN (∪)"
    steps = [f"• Bentuk harga mutlak: |{inner}| {op_s} {fmt_num(prob.c)}"]

    if prob.c < 0:
        steps += [
            f"• Sifat harga mutlak: |{inner}| selalu ≥ 0 (tidak pernah negatif).",
            f"• Pemecahan dua kasus ({inner} dan -({inner})) dengan {comb}:",
            f"  - Kasus 1 [+({inner})]: {inner} {op_s} {fmt_num(prob.c)}",
            f"  - Kasus 2 [-({inner})]: -({inner}) {op_s} {fmt_num(prob.c)}",
        ]
        if is_irisan:
            steps.append(f"• Karena |{inner}| ≥ 0 tidak mungkin {op_s} {fmt_num(prob.c)} → HP = ∅.")
            return EMPTY, steps
        steps.append(f"• Karena |{inner}| ≥ 0 selalu {op_s} {fmt_num(prob.c)} → HP = (-∞, ∞)  (ℝ).")
        return REALS, steps

    steps.append(f"• Pecah menjadi dua kasus yang digabung dengan {comb}:")
    steps.append(f"  [Kasus 1: ambil +({inner})]")
    hp1, s1 = solve_linear(prob.a, prob.b, prob.op, prob.c, "    ")
    steps += s1 + [f"    → HP₁ = {fmt_hp(hp1)}", f"  [Kasus 2: ambil -({inner})]"]
    hp2, s2 = solve_linear(-prob.a, -prob.b, prob.op, prob.c, "    ")
    steps += s2 + [f"    → HP₂ = {fmt_hp(hp2)}"]

    hp = intersect_sets(hp1, hp2) if is_irisan else normalize_set(hp1 + hp2)
    sym = "∩" if is_irisan else "∪"
    steps.append(f"• Gabungkan ({sym}): {fmt_hp(hp1)} {sym} {fmt_hp(hp2)} = {fmt_hp(hp)}")
    return hp, steps


# --- 5. Visualisasi Matplotlib (Grafik & Garis Bilangan) ---

def build_figure(prob: Problem, sol: SolutionSet) -> Figure:
    bounds = get_bounds(sol)
    hints = [float(p) for p, _ in bounds] + ([float(-prob.b / prob.a)] if prob.a != 0 else [])
    x_min, x_max = (min(hints) - 4.0, max(hints) + 4.0) if hints else (-6.0, 6.0)
    if x_max - x_min < 8.0:
        mid = (x_min + x_max) / 2.0
        x_min, x_max = mid - 4.0, mid + 4.0

    xs = [x_min + i * (x_max - x_min) / 200.0 for i in range(201)]
    if prob.kind == "abs" and prob.a != 0 and x_min < float(-prob.b / prob.a) < x_max:
        xs = sorted(xs + [float(-prob.b / prob.a)])
    af, bf, cf, raf = float(prob.a), float(prob.b), float(prob.c), float(prob.rhs_a)
    ys_l = [abs(af * x + bf) if prob.kind == "abs" else (af + raf) * x + bf for x in xs]
    ys_r = [raf * x + cf for x in xs]

    fig, (ax_g, ax_l) = plt.subplots(2, 1, figsize=(9.2, 6.4), gridspec_kw={"height_ratios": [3, 1.3]})
    fig.suptitle(f"{prob.raw}   →   HP = {fmt_hp(sol)}", fontsize=13, fontweight="bold")

    # Grafik fungsi + sumbu-x memenuhi
    ax_g.grid(True, linestyle=":", color="#cbd5e1")
    ax_g.axhline(0, color="#475569", lw=1.1)
    ax_g.axvline(0, color="#94a3b8", lw=0.9, ls="--")
    ax_g.plot(xs, ys_l, color="#2563eb", lw=2.2, label=f"y = |{fmt_lin(prob.a, prob.b)}|" if prob.kind == "abs" else f"y = {fmt_lin(prob.a + prob.rhs_a, prob.b)}")
    ax_g.plot(xs, ys_r, color="#dc2626", lw=2.0, ls="--", label=f"y = {fmt_lin(prob.rhs_a, prob.c)}")

    def _plot_dots(ax, size: int, label_text: bool = False) -> None:
        for val, inc in bounds:
            bx = float(val)
            ax.scatter([bx], [0], s=size, facecolor="#16a34a" if inc else "white",
                       edgecolor="#14532d" if inc else "#16a34a", lw=2.2, zorder=7)
            if label_text:
                ax.text(bx, -0.45, fmt_num(val), ha="center", va="top", fontsize=9.5, fontweight="bold")

    if sol == REALS:
        ax_g.axvspan(x_min, x_max, color="#22c55e", alpha=0.14)
        ax_g.plot([x_min, x_max], [0, 0], color="#16a34a", lw=5.0, label="Sumbu-x memenuhi (ℝ)")
    elif not sol:
        ax_g.text(0.5, 0.88, "HP = ∅ (Tidak ada bagian sumbu-x yang memenuhi)", transform=ax_g.transAxes,
                  ha="center", color="#991b1b", fontweight="bold",
                  bbox=dict(boxstyle="round,pad=0.3", facecolor="#fee2e2", edgecolor="#ef4444"))
    else:
        for i, (lo, _, hi, _) in enumerate(sol):
            sa, sb = (x_min if lo is None else float(lo)), (x_max if hi is None else float(hi))
            ax_g.axvspan(sa, sb, color="#22c55e", alpha=0.14)
            ax_g.plot([sa, sb], [0, 0], color="#16a34a", lw=5.0, solid_capstyle="butt",
                      label="Daerah memenuhi pada sumbu-x" if i == 0 else None)
        _plot_dots(ax_g, 85)
    ax_g.set(xlim=(x_min, x_max), xlabel="x", ylabel="y", title="Grafik Fungsi & Daerah Memenuhi pada Sumbu-x")
    ax_g.legend(loc="best", fontsize=9)

    # Garis bilangan (ax.plot + ax.scatter + arsiran)
    span = x_max - x_min
    ax_l.plot([x_min, x_max], [0, 0], color="#334155", lw=2.0, zorder=2)
    if sol == REALS:
        ax_l.plot([x_min, x_max], [0, 0], color="#16a34a", lw=5.5, zorder=3)
        ax_l.fill_between([x_min + 0.015 * span, x_max - 0.015 * span], -0.25, 0.25,
                          facecolor="#86efac", alpha=0.5, hatch="///", edgecolor="#15803d", zorder=1)
    elif not sol:
        ax_l.text(0.5, 0.68, "HP = ∅ (Tidak ada daerah diarsir)", transform=ax_l.transAxes,
                  ha="center", color="#991b1b", fontweight="bold")
    else:
        for lo, _, hi, _ in sol:
            sa, sb = (x_min if lo is None else float(lo)), (x_max if hi is None else float(hi))
            ax_l.plot([sa, sb], [0, 0], color="#16a34a", lw=5.5, solid_capstyle="butt", zorder=3)
            fa, fb = sa + (0.015 * span if lo is None else 0), sb - (0.015 * span if hi is None else 0)
            if fb > fa:
                ax_l.fill_between([fa, fb], -0.25, 0.25, facecolor="#86efac", alpha=0.5,
                                  hatch="///", edgecolor="#15803d", zorder=1)
            if lo is None:
                ax_l.annotate("", xy=(x_min, 0), xytext=(x_min + 0.04 * span, 0),
                              arrowprops=dict(arrowstyle="-|>", color="#16a34a", lw=2.5), zorder=6)
            if hi is None:
                ax_l.annotate("", xy=(x_max, 0), xytext=(x_max - 0.04 * span, 0),
                              arrowprops=dict(arrowstyle="-|>", color="#16a34a", lw=2.5), zorder=6)
        _plot_dots(ax_l, 130, label_text=True)

    ax_l.set(xlim=(x_min, x_max), ylim=(-0.9, 0.85), yticks=[], title="Garis Bilangan & Daerah Penyelesaian")
    for s in ("left", "right", "top"):
        ax_l.spines[s].set_visible(False)
    ax_l.legend(
        handles=[
            Line2D([0], [0], marker="o", color="none", markerfacecolor="#16a34a", markeredgecolor="#14532d", ms=8, label="Bulatan penuh (≤, ≥)"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor="white", markeredgecolor="#16a34a", mew=2, ms=8, label="Bulatan kosong (<, >)"),
            Patch(facecolor="#86efac", edgecolor="#15803d", hatch="///", alpha=0.5, label="Diarsir"),
        ],
        loc="upper right", ncol=3, fontsize=8,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    return fig


# --- 6. CLI & Pengujian Mandiri ---

def run_solve(raw: str, show_plot: bool = True, save_path: Optional[str] = None) -> bool:
    try:
        prob = parse_inequality(raw)
        sol, steps = solve_problem(prob)
    except ValueError as exc:
        print(f"\n[Input Ditolak] {exc}\n")
        return False

    print("\n" + "=" * 60 + f"\nSoal : {prob.raw}\nLangkah Penyelesaian:")
    for s in steps:
        print(f"  {s}")
    print(f"\nHimpunan Penyelesaian (HP): {fmt_hp(sol)}\nGaris Bilangan (Ringkasan CLI):")
    print(ascii_line(sol) + "\n" + "=" * 60 + "\n")

    if save_path:
        fig = build_figure(prob, sol)
        fig.savefig(save_path, dpi=140, bbox_inches="tight")
        plt.close(fig)
        print(f"[✓] Grafik disimpan ke: {save_path}\n")
    if show_plot:
        fig = build_figure(prob, sol)
        plt.show()
        plt.close(fig)
    return True


def run_self_test() -> bool:
    print("\n=== UJI KASUS WAJIB SPESIFIKASI ===")
    all_ok = True
    for expr, exp in MANDATORY_TESTS:
        sol, _ = solve_problem(parse_inequality(expr))
        got = fmt_hp(sol)
        ok = got == exp
        all_ok &= ok
        print(f"  [{'LULUS' if ok else 'GAGAL'}] {expr:16s} -> {got} (harapan: {exp})")
    print()
    return all_ok


def main(argv: Optional[list[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    ap = argparse.ArgumentParser(description="Intervly (Versi Sederhana): Pertidaksamaan Linear & Harga Mutlak.")
    ap.add_argument("expr", nargs="?", help="Pertidaksamaan untuk diselesaikan langsung.")
    ap.add_argument("--no-plot", action="store_true", help="Nonaktifkan jendela grafik Matplotlib.")
    ap.add_argument("--save", help="Simpan grafik dan garis bilangan ke file PNG.")
    ap.add_argument("--uji", action="store_true", help="Jalankan kasus uji wajib spesifikasi.")
    args = ap.parse_args(argv)

    if args.uji:
        return 0 if run_self_test() else 1
    if args.expr:
        return 0 if run_solve(args.expr, show_plot=not args.no_plot, save_path=args.save) else 1

    auto_plot, last_raw = not args.no_plot, None
    print("=" * 60)
    print("  INTERVLY (Versi Sederhana) — Linear & Harga Mutlak")
    print("  Contoh  : 3x - 2 >= 4 | |x - 2| < 3 | |2x + 1| >= 5")
    print("  Catatan : Tidak menerima input kuadrat, akar, atau pecahan.")
    print("  Perintah: contoh | uji | grafik on/off | simpan <file> | keluar")
    print("=" * 60)

    while True:
        try:
            cmd = input("intervly> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSampai jumpa!")
            break
        if not cmd:
            continue
        low = cmd.lower().lstrip(":")
        if low in ("keluar", "exit", "quit", "q"):
            print("Sampai jumpa!")
            break
        if low == "uji":
            run_self_test()
        elif low == "contoh":
            for i, (ex, exp) in enumerate(MANDATORY_TESTS, 1):
                print(f"  [{i}] {ex:16s} (HP: {exp})")
        elif low in ("grafik on", "grafik off"):
            auto_plot = low.endswith("on")
            print(f"Grafik otomatis {'diaktifkan' if auto_plot else 'dimatikan'}.")
        elif low.startswith("simpan"):
            if not last_raw:
                print("Belum ada soal yang diselesaikan.")
            else:
                fname = cmd.split(maxsplit=1)[1].strip() if len(cmd.split(maxsplit=1)) == 2 else "hasil_intervly.png"
                run_solve(last_raw, show_plot=False, save_path=fname)
        elif run_solve(cmd, show_plot=auto_plot):
            last_raw = cmd
    return 0


if __name__ == "__main__":
    sys.exit(main())
