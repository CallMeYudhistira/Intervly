"""Grafik fungsi dan garis bilangan dengan Matplotlib."""

from __future__ import annotations

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from format_teks import ubah_angka_ke_teks, ubah_bentuk_linear_ke_teks, ubah_himpunan_ke_teks
from interval import ambil_titik_batas_hp
from model import SEMUA_BILANGAN_REAL, DaftarInterval, DataPertidaksamaan


def _tentukan_rentang_x(data_soal: DataPertidaksamaan, himpunan: DaftarInterval) -> tuple[float, float]:
    acuan = [float(titik) for titik, _ in ambil_titik_batas_hp(himpunan)]
    if data_soal.koefisien_x != 0:
        acuan.append(float(-data_soal.konstanta / data_soal.koefisien_x))
    x_min, x_maks = (min(acuan) - 4.0, max(acuan) + 4.0) if acuan else (-6.0, 6.0)
    if x_maks - x_min < 8.0:
        tengah = (x_min + x_maks) / 2.0
        x_min, x_maks = tengah - 4.0, tengah + 4.0
    return x_min, x_maks


def _gambar_titik_batas(ax, himpunan: DaftarInterval, ukuran: int, tampilkan_label: bool = False) -> None:
    for angka, termasuk in ambil_titik_batas_hp(himpunan):
        posisi_x = float(angka)
        ax.scatter([posisi_x], [0], s=ukuran, facecolor="#16a34a" if termasuk else "white",
                   edgecolor="#14532d" if termasuk else "#16a34a", lw=2.2, zorder=7)
        if tampilkan_label:
            ax.text(posisi_x, -0.45, ubah_angka_ke_teks(angka), ha="center", va="top", fontsize=9.5, fontweight="bold")


def _gambar_grafik_fungsi(ax, data_soal: DataPertidaksamaan, himpunan: DaftarInterval, x_min: float, x_maks: float) -> None:
    """Panel 1: grafik fungsi + penandaan sumbu-x yang memenuhi."""
    mutlak = data_soal.jenis_soal == "mutlak"
    nilai_x = [x_min + i * (x_maks - x_min) / 200.0 for i in range(201)]
    if mutlak and data_soal.koefisien_x != 0:
        titik_puncak = float(-data_soal.konstanta / data_soal.koefisien_x)
        if x_min < titik_puncak < x_maks:
            nilai_x = sorted(nilai_x + [titik_puncak])

    a, b = float(data_soal.koefisien_x), float(data_soal.konstanta)
    c, a_kanan = float(data_soal.batas_nilai), float(data_soal.koefisien_kanan)
    y_kiri = [abs(a * x + b) if mutlak else (a + a_kanan) * x + b for x in nilai_x]
    y_kanan = [a_kanan * x + c for x in nilai_x]

    ax.grid(True, linestyle=":", color="#cbd5e1")
    ax.axhline(0, color="#475569", lw=1.1)
    ax.axvline(0, color="#94a3b8", lw=0.9, ls="--")
    label_kiri = (f"y = |{ubah_bentuk_linear_ke_teks(data_soal.koefisien_x, data_soal.konstanta)}|" if mutlak
                  else f"y = {ubah_bentuk_linear_ke_teks(data_soal.koefisien_x + data_soal.koefisien_kanan, data_soal.konstanta)}")
    ax.plot(nilai_x, y_kiri, color="#2563eb", lw=2.2, label=label_kiri)
    ax.plot(nilai_x, y_kanan, color="#dc2626", lw=2.0, ls="--",
            label=f"y = {ubah_bentuk_linear_ke_teks(data_soal.koefisien_kanan, data_soal.batas_nilai)}")

    if himpunan == SEMUA_BILANGAN_REAL:
        ax.axvspan(x_min, x_maks, color="#22c55e", alpha=0.14)
        ax.plot([x_min, x_maks], [0, 0], color="#16a34a", lw=5.0, label="Sumbu-x memenuhi (ℝ)")
    elif not himpunan:
        ax.text(0.5, 0.88, "HP = ∅ (Tidak ada bagian sumbu-x yang memenuhi)", transform=ax.transAxes,
                ha="center", color="#991b1b", fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.3", facecolor="#fee2e2", edgecolor="#ef4444"))
    else:
        for indeks, (bawah, _, atas, _) in enumerate(himpunan):
            awal, akhir = (x_min if bawah is None else float(bawah)), (x_maks if atas is None else float(atas))
            ax.axvspan(awal, akhir, color="#22c55e", alpha=0.14)
            ax.plot([awal, akhir], [0, 0], color="#16a34a", lw=5.0, solid_capstyle="butt",
                    label="Daerah memenuhi pada sumbu-x" if indeks == 0 else None)
        _gambar_titik_batas(ax, himpunan, 85)
    ax.set(xlim=(x_min, x_maks), xlabel="x", ylabel="y", title="Grafik Fungsi & Daerah Memenuhi pada Sumbu-x")
    ax.legend(loc="best", fontsize=9)


def _gambar_garis_bilangan(ax, himpunan: DaftarInterval, x_min: float, x_maks: float) -> None:
    """Panel 2: garis bilangan (bulatan penuh/kosong + arsiran)."""
    lebar = x_maks - x_min
    gaya_arsir = dict(facecolor="#86efac", alpha=0.5, hatch="///", edgecolor="#15803d", zorder=1)
    ax.plot([x_min, x_maks], [0, 0], color="#334155", lw=2.0, zorder=2)

    if himpunan == SEMUA_BILANGAN_REAL:
        ax.plot([x_min, x_maks], [0, 0], color="#16a34a", lw=5.5, zorder=3)
        ax.fill_between([x_min + 0.015 * lebar, x_maks - 0.015 * lebar], -0.25, 0.25, **gaya_arsir)
    elif not himpunan:
        ax.text(0.5, 0.68, "HP = ∅ (Tidak ada daerah diarsir)", transform=ax.transAxes,
                ha="center", color="#991b1b", fontweight="bold")
    else:
        gaya_panah = dict(arrowstyle="-|>", color="#16a34a", lw=2.5)
        for bawah, _, atas, _ in himpunan:
            awal, akhir = (x_min if bawah is None else float(bawah)), (x_maks if atas is None else float(atas))
            ax.plot([awal, akhir], [0, 0], color="#16a34a", lw=5.5, solid_capstyle="butt", zorder=3)
            arsir_awal = awal + (0.015 * lebar if bawah is None else 0)
            arsir_akhir = akhir - (0.015 * lebar if atas is None else 0)
            if arsir_akhir > arsir_awal:
                ax.fill_between([arsir_awal, arsir_akhir], -0.25, 0.25, **gaya_arsir)
            if bawah is None:
                ax.annotate("", xy=(x_min, 0), xytext=(x_min + 0.04 * lebar, 0), arrowprops=gaya_panah, zorder=6)
            if atas is None:
                ax.annotate("", xy=(x_maks, 0), xytext=(x_maks - 0.04 * lebar, 0), arrowprops=gaya_panah, zorder=6)
        _gambar_titik_batas(ax, himpunan, 130, tampilkan_label=True)

    ax.set(xlim=(x_min, x_maks), ylim=(-0.9, 0.85), yticks=[], title="Garis Bilangan & Daerah Penyelesaian")
    for sisi in ("left", "right", "top"):
        ax.spines[sisi].set_visible(False)
    ax.legend(handles=[
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#16a34a", markeredgecolor="#14532d", ms=8, label="Bulatan penuh (≤, ≥)"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="white", markeredgecolor="#16a34a", mew=2, ms=8, label="Bulatan kosong (<, >)"),
        Patch(facecolor="#86efac", edgecolor="#15803d", hatch="///", alpha=0.5, label="Diarsir"),
    ], loc="upper right", ncol=3, fontsize=8)


def buat_grafik_dan_garis_bilangan(data_soal: DataPertidaksamaan, himpunan: DaftarInterval) -> Figure:
    """Fungsi utama modul: menyusun kedua panel dalam satu gambar."""
    x_min, x_maks = _tentukan_rentang_x(data_soal, himpunan)
    gambar, (sumbu_grafik, sumbu_garis) = plt.subplots(2, 1, figsize=(9.2, 6.4), gridspec_kw={"height_ratios": [3, 1.3]})
    gambar.suptitle(f"{data_soal.teks_awal}   →   HP = {ubah_himpunan_ke_teks(himpunan)}", fontsize=13, fontweight="bold")
    _gambar_grafik_fungsi(sumbu_grafik, data_soal, himpunan, x_min, x_maks)
    _gambar_garis_bilangan(sumbu_garis, himpunan, x_min, x_maks)
    gambar.tight_layout(rect=[0, 0, 1, 0.94])
    return gambar
