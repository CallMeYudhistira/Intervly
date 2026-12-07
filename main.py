"""
Intervly — Aplikasi CLI Penyelesaian Pertidaksamaan Linear dan Harga Mutlak.

Mendukung bentuk:
- Pertidaksamaan linear       : ax + b (<, <=, >, >=) c
- Pertidaksamaan harga mutlak : |ax + b| (<, <=, >, >=) c
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import re
import sys
from typing import Optional

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

# Rentang interval: (batas_bawah, bawah_termasuk, batas_atas, atas_termasuk).
# Nilai None menandakan tak hingga (-∞ atau +∞).
Rentang = tuple[Optional[Fraction], bool, Optional[Fraction], bool]
Himpunan = list[Rentang]

SIMBOL_OP = {"<": "<", "<=": "≤", ">": ">", ">=": "≥"}
BALIK_OP = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}
KOSONG: Himpunan = []
REAL: Himpunan = [(None, False, None, False)]


@dataclass(frozen=True)
class DataSoal:
    jenis: str  # "linear" atau "mutlak"
    a: Fraction
    b: Fraction
    op: str
    c: Fraction
    teks_asli: str
    a_kanan: Fraction = Fraction(0)


# --- 1. Pemformatan Angka & Himpunan Penyelesaian (HP) ---

def format_angka(nilai: Fraction) -> str:
    return str(nilai.numerator) if nilai.denominator == 1 else f"{nilai.numerator}/{nilai.denominator}"


def format_linear(a: Fraction, b: Fraction) -> str:
    if a == 0:
        return format_angka(b)
    suku_x = "x" if a == 1 else ("-x" if a == -1 else f"{format_angka(a)}x")
    if b == 0:
        return suku_x
    return f"{suku_x} + {format_angka(b)}" if b > 0 else f"{suku_x} - {format_angka(-b)}"


def format_hp(hp: Himpunan) -> str:
    if not hp:
        return "∅"
    if hp == REAL:
        return "(-∞, ∞)  (ℝ)"
    bagian = []
    for lo, lo_inc, hi, hi_inc in hp:
        if lo is not None and lo == hi and lo_inc and hi_inc:
            bagian.append("{" + format_angka(lo) + "}")
        else:
            kiri = "[" if (lo is not None and lo_inc) else "("
            kanan = "]" if (hi is not None and hi_inc) else ")"
            bagian.append(
                f"{kiri}{'-∞' if lo is None else format_angka(lo)}, "
                f"{'∞' if hi is None else format_angka(hi)}{kanan}"
            )
    return " ∪ ".join(bagian)


def ambil_titik_batas(hp: Himpunan) -> list[tuple[Fraction, bool]]:
    titik: dict[Fraction, bool] = {}
    for lo, lo_inc, hi, hi_inc in hp:
        if lo is not None:
            titik[lo] = titik.get(lo, False) or lo_inc
        if hi is not None:
            titik[hi] = titik.get(hi, False) or hi_inc
    return sorted(titik.items())


# --- 2. Operasi Himpunan Interval (Gabungan & Irisan) ---

def _kunci_bawah(lo: Optional[Fraction], inc: bool) -> tuple[float, int]:
    return (float("-inf") if lo is None else float(lo), 0 if inc else 1)


def _kunci_atas(hi: Optional[Fraction], inc: bool) -> tuple[float, int]:
    return (float("inf") if hi is None else float(hi), 1 if inc else 0)


def rapikan_interval(daftar: Himpunan) -> Himpunan:
    """Mengurutkan dan menggabungkan interval yang bertumpuk atau bersambungan."""
    if not daftar:
        return []
    terurut = sorted(daftar, key=lambda r: _kunci_bawah(r[0], r[1]))
    hasil: Himpunan = [terurut[0]]
    for lo, lo_inc, hi, hi_inc in terurut[1:]:
        p_lo, p_linc, p_hi, p_hinc = hasil[-1]
        if p_hi is None:
            continue
        if lo is None or lo < p_hi or (lo == p_hi and (lo_inc or p_hinc)):
            if _kunci_atas(hi, hi_inc) > _kunci_atas(p_hi, p_hinc):
                hasil[-1] = (p_lo, p_linc, hi, hi_inc)
        else:
            hasil.append((lo, lo_inc, hi, hi_inc))
    return hasil


def irisan_interval(h1: Himpunan, h2: Himpunan) -> Himpunan:
    """Mencari irisan (∩) dari dua himpunan interval."""
    hasil: Himpunan = []
    for l1, li1, r1, ri1 in h1:
        for l2, li2, r2, ri2 in h2:
            lo, lo_inc = (l1, li1) if _kunci_bawah(l1, li1) >= _kunci_bawah(l2, li2) else (l2, li2)
            hi, hi_inc = (r1, ri1) if _kunci_atas(r1, ri1) <= _kunci_atas(r2, ri2) else (r2, ri2)
            if lo is None or hi is None or lo < hi or (lo == hi and lo_inc and hi_inc):
                hasil.append((lo, lo_inc, hi, hi_inc))
    return rapikan_interval(hasil)


# --- 3. Validasi & Parser Input ---

def baca_linear(teks: str) -> tuple[Fraction, Fraction]:
    """Mengubah ekspresi linear ax + b menjadi pasangan (a, b)."""
    if not teks.strip():
        raise ValueError("Ekspresi tidak boleh kosong.")
    if re.search(r"\d\s+\d|[xX]\s+[xX\d]", teks):
        raise ValueError(f"Penulisan '{teks}' tidak valid.")

    ringkas = re.sub(r"\s+", "", teks)
    if "(" in ringkas or ")" in ringkas:
        raise ValueError("Gunakan bentuk langsung ax + b atau |ax + b| tanpa tanda kurung.")

    pola_suku = re.compile(r"[+-]?(?:\d+(?:\.\d+)?\*?[xX]|\d+(?:\.\d+)?|[xX])")
    pos, a, b = 0, Fraction(0), Fraction(0)
    while pos < len(ringkas):
        cocok = pola_suku.match(ringkas, pos)
        if not cocok:
            raise ValueError(f"Suku '{teks}' tidak valid (gunakan hanya variabel x, angka, +, -).")
        suku = cocok.group(0)
        if pos > 0 and suku[0] not in "+-":
            raise ValueError(f"Operator '+' atau '-' hilang pada '{teks}'.")
        pos = cocok.end()
        if suku.lower().endswith("x"):
            koef = suku[:-1].rstrip("*")
            a += 1 if koef in ("", "+") else (-1 if koef == "-" else Fraction(koef))
        else:
            b += Fraction(suku)
    return a, b


def baca_pertidaksamaan(teks_soal: str) -> DataSoal:
    """Memvalidasi dan memisahkan input pertidaksamaan."""
    if not teks_soal or not teks_soal.strip():
        raise ValueError("Soal pertidaksamaan tidak boleh kosong.")

    teks = teks_soal.strip()
    for lama, baru in (("≤", "<="), ("≥", ">="), ("−", "-"), ("–", "-"), ("×", "*"), ("·", "*")):
        teks = teks.replace(lama, baru)

    teks_kecil = teks.lower()
    if any(k in teks_kecil for k in ("/", "÷", "frac", "pecahan")):
        raise ValueError("Input pecahan tidak didukung.")
    if any(k in teks_kecil for k in ("^", "**", "pangkat")) or any(ch in teks for ch in "⁰¹²³⁴⁵⁶⁷⁸⁹"):
        raise ValueError("Input kuadrat atau pangkat tidak didukung.")
    if any(k in teks_kecil for k in ("√", "∛", "∜", "sqrt", "cbrt", "akar", "root")):
        raise ValueError("Input akar tidak didukung.")
    if re.search(r"(?<![<>])=(?![<>])", teks) or "=<" in teks or "=>" in teks:
        raise ValueError("Gunakan tanda pertidaksamaan yang valid: <, <=, >, atau >=.")

    daftar_op = list(re.finditer(r"<=|>=|<|>", teks))
    if len(daftar_op) != 1:
        raise ValueError("Masukkan tepat satu tanda pertidaksamaan (<, <=, >, atau >=).")

    m = daftar_op[0]
    kiri, op, kanan = teks[: m.start()].strip(), m.group(0), teks[m.end() :].strip()
    if not kiri or not kanan:
        raise ValueError("Kedua ruas pertidaksamaan harus diisi.")
    if "|" in kanan and "|" not in kiri:
        kiri, op, kanan = kanan, BALIK_OP[op], kiri

    if "|" in kiri or "|" in kanan:
        if "|" in kanan or kiri.count("|") != 2 or not (kiri.startswith("|") and kiri.endswith("|")):
            raise ValueError("Gunakan bentuk harga mutlak |ax + b| (tanda) c.")
        a, b = baca_linear(kiri[1:-1])
        a_kanan, c = baca_linear(kanan)
        if a_kanan != 0:
            raise ValueError("Ruas kanan harga mutlak harus berupa konstanta c.")
        return DataSoal("mutlak", a, b, op, c, teks_soal.strip())

    a1, b1 = baca_linear(kiri)
    a2, b2 = baca_linear(kanan)
    return DataSoal("linear", a1 - a2, b1, op, b2, teks_soal.strip(), a_kanan=a2)


# --- 4. Penyelesaian & Langkah Perhitungan ---

def selesaikan_linear(a: Fraction, b: Fraction, op: str, c: Fraction, indentasi: str = "") -> tuple[Himpunan, list[str]]:
    langkah = [f"{indentasi}• Bentuk pertidaksamaan: {format_linear(a, b)} {SIMBOL_OP[op]} {format_angka(c)}"]
    ruas_kanan = c - b
    if b != 0:
        langkah.append(f"{indentasi}• Pindahkan konstanta: {format_linear(a, Fraction(0))} {SIMBOL_OP[op]} {format_angka(ruas_kanan)}")

    if a == 0:
        benar = {"<": 0 < ruas_kanan, "<=": 0 <= ruas_kanan, ">": 0 > ruas_kanan, ">=": 0 >= ruas_kanan}[op]
        langkah.append(f"{indentasi}• Hasil 0 {SIMBOL_OP[op]} {format_angka(ruas_kanan)} → selalu {'benar (ℝ)' if benar else 'salah (∅)'}.")
        return (REAL if benar else KOSONG), langkah

    batas = ruas_kanan / a
    if a > 0:
        op_akhir = op
        if a != 1:
            langkah.append(f"{indentasi}• Bagi kedua ruas dengan {format_angka(a)} (positif, tanda tetap): x {SIMBOL_OP[op_akhir]} {format_angka(batas)}")
    else:
        op_akhir = BALIK_OP[op]
        langkah.append(
            f"{indentasi}• Bagi kedua ruas dengan {format_angka(a)} "
            f"(negatif → tanda berbalik dari {SIMBOL_OP[op]} menjadi {SIMBOL_OP[op_akhir]}): "
            f"x {SIMBOL_OP[op_akhir]} {format_angka(batas)}"
        )
    termasuk = op_akhir in ("<=", ">=")
    hp = [(None, False, batas, termasuk)] if op_akhir in ("<", "<=") else [(batas, termasuk, None, False)]
    return hp, langkah


def selesaikan_soal(soal: DataSoal) -> tuple[Himpunan, list[str]]:
    if soal.jenis == "linear":
        hp, langkah = selesaikan_linear(soal.a, soal.b, soal.op, soal.c)
        langkah.append(f"• Himpunan Penyelesaian (HP): {format_hp(hp)}")
        return hp, langkah

    isi = format_linear(soal.a, soal.b)
    sim_op = SIMBOL_OP[soal.op]
    pakai_irisan = soal.op in ("<", "<=")
    kata_gabung = "irisan (∩)" if pakai_irisan else "gabungan (∪)"
    langkah = [f"• Bentuk harga mutlak: |{isi}| {sim_op} {format_angka(soal.c)}"]

    if soal.c < 0:
        langkah += [
            f"• Sifat harga mutlak: |{isi}| selalu ≥ 0 (tidak pernah negatif).",
            f"• Tinjau dua kasus ({isi} dan -({isi})):",
            f"  - Kasus 1 [+({isi})]: {isi} {sim_op} {format_angka(soal.c)}",
            f"  - Kasus 2 [-({isi})]: -({isi}) {sim_op} {format_angka(soal.c)}",
        ]
        if pakai_irisan:
            langkah.append(f"• Karena |{isi}| ≥ 0 tidak mungkin {sim_op} {format_angka(soal.c)} → HP = ∅.")
            return KOSONG, langkah
        langkah.append(f"• Karena |{isi}| ≥ 0 selalu {sim_op} {format_angka(soal.c)} → HP = (-∞, ∞)  (ℝ).")
        return REAL, langkah

    langkah.append(f"• Pecah menjadi dua kasus dan gabungkan dengan {kata_gabung}:")
    langkah.append(f"  [Kasus 1: +({isi})]")
    hp1, l1 = selesaikan_linear(soal.a, soal.b, soal.op, soal.c, "    ")
    langkah += l1 + [f"    → HP₁ = {format_hp(hp1)}", f"  [Kasus 2: -({isi})]"]
    hp2, l2 = selesaikan_linear(-soal.a, -soal.b, soal.op, soal.c, "    ")
    langkah += l2 + [f"    → HP₂ = {format_hp(hp2)}"]

    hp = irisan_interval(hp1, hp2) if pakai_irisan else rapikan_interval(hp1 + hp2)
    sim = "∩" if pakai_irisan else "∪"
    langkah.append(f"• Hasil {kata_gabung}: {format_hp(hp1)} {sim} {format_hp(hp2)} = {format_hp(hp)}")
    return hp, langkah


# --- 5. Visualisasi Matplotlib (Grafik & Garis Bilangan) ---

def buat_visualisasi(soal: DataSoal, hp: Himpunan) -> Figure:
    """Membuat grafik fungsi dan garis bilangan menggunakan Matplotlib."""
    daftar_batas = ambil_titik_batas(hp)
    acuan = [float(p) for p, _ in daftar_batas] + ([float(-soal.b / soal.a)] if soal.a != 0 else [])
    x_min, x_max = (min(acuan) - 4.0, max(acuan) + 4.0) if acuan else (-6.0, 6.0)
    if x_max - x_min < 8.0:
        tengah = (x_min + x_max) / 2.0
        x_min, x_max = tengah - 4.0, tengah + 4.0

    xs = [x_min + i * (x_max - x_min) / 200.0 for i in range(201)]
    if soal.jenis == "mutlak" and soal.a != 0 and x_min < float(-soal.b / soal.a) < x_max:
        xs = sorted(xs + [float(-soal.b / soal.a)])

    af, bf, cf, ak = float(soal.a), float(soal.b), float(soal.c), float(soal.a_kanan)
    ys_kiri = [abs(af * x + bf) if soal.jenis == "mutlak" else (af + ak) * x + bf for x in xs]
    ys_kanan = [ak * x + cf for x in xs]

    fig, (ax_grafik, ax_garis) = plt.subplots(2, 1, figsize=(9.2, 6.4), gridspec_kw={"height_ratios": [3, 1.3]})
    fig.suptitle(f"{soal.teks_asli}   →   HP = {format_hp(hp)}", fontsize=13, fontweight="bold")

    # Panel 1: Grafik fungsi + penandaan sumbu-x yang memenuhi
    ax_grafik.grid(True, linestyle=":", color="#cbd5e1")
    ax_grafik.axhline(0, color="#475569", lw=1.1)
    ax_grafik.axvline(0, color="#94a3b8", lw=0.9, ls="--")
    label_kiri = f"y = |{format_linear(soal.a, soal.b)}|" if soal.jenis == "mutlak" else f"y = {format_linear(soal.a + soal.a_kanan, soal.b)}"
    ax_grafik.plot(xs, ys_kiri, color="#2563eb", lw=2.2, label=label_kiri)
    ax_grafik.plot(xs, ys_kanan, color="#dc2626", lw=2.0, ls="--", label=f"y = {format_linear(soal.a_kanan, soal.c)}")

    def gambar_bulatan(ax, ukuran: int, beri_label: bool = False) -> None:
        for nilai, termasuk in daftar_batas:
            bx = float(nilai)
            ax.scatter(
                [bx],
                [0],
                s=ukuran,
                facecolor="#16a34a" if termasuk else "white",
                edgecolor="#14532d" if termasuk else "#16a34a",
                lw=2.2,
                zorder=7,
            )
            if beri_label:
                ax.text(bx, -0.45, format_angka(nilai), ha="center", va="top", fontsize=9.5, fontweight="bold")

    if hp == REAL:
        ax_grafik.axvspan(x_min, x_max, color="#22c55e", alpha=0.14)
        ax_grafik.plot([x_min, x_max], [0, 0], color="#16a34a", lw=5.0, label="Sumbu-x memenuhi (ℝ)")
    elif not hp:
        ax_grafik.text(
            0.5, 0.88, "HP = ∅ (Tidak ada bagian sumbu-x yang memenuhi)",
            transform=ax_grafik.transAxes, ha="center", color="#991b1b", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#fee2e2", edgecolor="#ef4444"),
        )
    else:
        for i, (lo, _, hi, _) in enumerate(hp):
            sa, sb = (x_min if lo is None else float(lo)), (x_max if hi is None else float(hi))
            ax_grafik.axvspan(sa, sb, color="#22c55e", alpha=0.14)
            ax_grafik.plot(
                [sa, sb], [0, 0], color="#16a34a", lw=5.0, solid_capstyle="butt",
                label="Daerah memenuhi pada sumbu-x" if i == 0 else None,
            )
        gambar_bulatan(ax_grafik, 85)
    ax_grafik.set(xlim=(x_min, x_max), xlabel="x", ylabel="y", title="Grafik Fungsi & Daerah Memenuhi pada Sumbu-x")
    ax_grafik.legend(loc="best", fontsize=9)

    # Panel 2: Garis bilangan (bulatan penuh/kosong + arsiran)
    rentang = x_max - x_min
    ax_garis.plot([x_min, x_max], [0, 0], color="#334155", lw=2.0, zorder=2)
    if hp == REAL:
        ax_garis.plot([x_min, x_max], [0, 0], color="#16a34a", lw=5.5, zorder=3)
        ax_garis.fill_between(
            [x_min + 0.015 * rentang, x_max - 0.015 * rentang], -0.25, 0.25,
            facecolor="#86efac", alpha=0.5, hatch="///", edgecolor="#15803d", zorder=1,
        )
    elif not hp:
        ax_garis.text(0.5, 0.68, "HP = ∅ (Tidak ada daerah diarsir)", transform=ax_garis.transAxes,
                      ha="center", color="#991b1b", fontweight="bold")
    else:
        for lo, _, hi, _ in hp:
            sa, sb = (x_min if lo is None else float(lo)), (x_max if hi is None else float(hi))
            ax_garis.plot([sa, sb], [0, 0], color="#16a34a", lw=5.5, solid_capstyle="butt", zorder=3)
            fa, fb = sa + (0.015 * rentang if lo is None else 0), sb - (0.015 * rentang if hi is None else 0)
            if fb > fa:
                ax_garis.fill_between(
                    [fa, fb], -0.25, 0.25, facecolor="#86efac", alpha=0.5,
                    hatch="///", edgecolor="#15803d", zorder=1,
                )
            if lo is None:
                ax_garis.annotate("", xy=(x_min, 0), xytext=(x_min + 0.04 * rentang, 0),
                                  arrowprops=dict(arrowstyle="-|>", color="#16a34a", lw=2.5), zorder=6)
            if hi is None:
                ax_garis.annotate("", xy=(x_max, 0), xytext=(x_max - 0.04 * rentang, 0),
                                  arrowprops=dict(arrowstyle="-|>", color="#16a34a", lw=2.5), zorder=6)
        gambar_bulatan(ax_garis, 130, beri_label=True)

    ax_garis.set(xlim=(x_min, x_max), ylim=(-0.9, 0.85), yticks=[], title="Garis Bilangan & Daerah Penyelesaian")
    for sisi in ("left", "right", "top"):
        ax_garis.spines[sisi].set_visible(False)
    ax_garis.legend(
        handles=[
            Line2D([0], [0], marker="o", color="none", markerfacecolor="#16a34a", markeredgecolor="#14532d", ms=8, label="Bulatan penuh (≤, ≥)"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor="white", markeredgecolor="#16a34a", mew=2, ms=8, label="Bulatan kosong (<, >)"),
            Patch(facecolor="#86efac", edgecolor="#15803d", hatch="///", alpha=0.5, label="Diarsir"),
        ],
        loc="upper right", ncol=3, fontsize=8,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    return fig


# --- 6. Program Utama CLI ---

def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    print("=" * 58)
    print("  INTERVLY — Pertidaksamaan Linear & Harga Mutlak")
    print("  Contoh : 3x - 2 >= 4 | |x - 2| < 3 | |2x + 1| >= 5")
    print("  Ketik 'keluar' untuk mengakhiri program.")
    print("=" * 58)

    while True:
        try:
            masukan = input("intervly> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSampai jumpa!")
            break
        if not masukan:
            continue
        if masukan.lower() in ("keluar", "exit", "quit", "q"):
            print("Sampai jumpa!")
            break

        try:
            soal = baca_pertidaksamaan(masukan)
            hp, langkah = selesaikan_soal(soal)
        except ValueError as err:
            print(f"\n[Input Ditolak] {err}\n")
            continue

        print("\n" + "=" * 58)
        print(f"Soal: {soal.teks_asli}\nLangkah Penyelesaian:")
        for baris in langkah:
            print(f"  {baris}")
        print(f"\nHimpunan Penyelesaian (HP): {format_hp(hp)}")
        print("=" * 58 + "\n")

        fig = buat_visualisasi(soal, hp)
        plt.show()
        plt.close(fig)


if __name__ == "__main__":
    main()
