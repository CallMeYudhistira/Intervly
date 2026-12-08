"""Mengubah angka, bentuk linear, dan himpunan penyelesaian menjadi teks."""

from __future__ import annotations

from fractions import Fraction

from model import SEMUA_BILANGAN_REAL, DaftarInterval


def ubah_angka_ke_teks(angka: Fraction) -> str:
    return str(angka.numerator) if angka.denominator == 1 else f"{angka.numerator}/{angka.denominator}"


def ubah_bentuk_linear_ke_teks(koefisien_x: Fraction, konstanta: Fraction) -> str:
    if koefisien_x == 0:
        return ubah_angka_ke_teks(konstanta)
    suku_x = "x" if koefisien_x == 1 else ("-x" if koefisien_x == -1 else f"{ubah_angka_ke_teks(koefisien_x)}x")
    if konstanta == 0:
        return suku_x
    return f"{suku_x} + {ubah_angka_ke_teks(konstanta)}" if konstanta > 0 else f"{suku_x} - {ubah_angka_ke_teks(-konstanta)}"


def ubah_himpunan_ke_teks(himpunan_penyelesaian: DaftarInterval) -> str:
    if not himpunan_penyelesaian:
        return "∅"
    if himpunan_penyelesaian == SEMUA_BILANGAN_REAL:
        return "(-∞, ∞)  (ℝ)"
    daftar_bagian = []
    for batas_bawah, batas_bawah_termasuk, batas_atas, batas_atas_termasuk in himpunan_penyelesaian:
        if batas_bawah is not None and batas_bawah == batas_atas and batas_bawah_termasuk and batas_atas_termasuk:
            daftar_bagian.append("{" + ubah_angka_ke_teks(batas_bawah) + "}")
        else:
            ruas_kiri = "[" if (batas_bawah is not None and batas_bawah_termasuk) else "("
            ruas_kanan_teks = "]" if (batas_atas is not None and batas_atas_termasuk) else ")"
            daftar_bagian.append(
                f"{ruas_kiri}{'-∞' if batas_bawah is None else ubah_angka_ke_teks(batas_bawah)}, "
                f"{'∞' if batas_atas is None else ubah_angka_ke_teks(batas_atas)}{ruas_kanan_teks}"
            )
    return " ∪ ".join(daftar_bagian)
