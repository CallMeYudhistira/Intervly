"""Operasi himpunan interval: gabungan, irisan, dan titik batas."""

from __future__ import annotations

from fractions import Fraction
from typing import Optional

from model import DaftarInterval


def ambil_titik_batas_hp(himpunan_penyelesaian: DaftarInterval) -> list[tuple[Fraction, bool]]:
    daftar_titik: dict[Fraction, bool] = {}
    for batas_bawah, batas_bawah_termasuk, batas_atas, batas_atas_termasuk in himpunan_penyelesaian:
        if batas_bawah is not None:
            daftar_titik[batas_bawah] = daftar_titik.get(batas_bawah, False) or batas_bawah_termasuk
        if batas_atas is not None:
            daftar_titik[batas_atas] = daftar_titik.get(batas_atas, False) or batas_atas_termasuk
    return sorted(daftar_titik.items())


def _kunci_batas_bawah(batas_bawah: Optional[Fraction], termasuk_batas: bool) -> tuple[float, int]:
    return (float("-inf") if batas_bawah is None else float(batas_bawah), 0 if termasuk_batas else 1)


def _kunci_batas_atas(batas_atas: Optional[Fraction], termasuk_batas: bool) -> tuple[float, int]:
    return (float("inf") if batas_atas is None else float(batas_atas), 1 if termasuk_batas else 0)


def gabungkan_interval(daftar_interval: DaftarInterval) -> DaftarInterval:
    """Mengurutkan dan menggabungkan interval yang bertumpuk atau bersambungan."""
    if not daftar_interval:
        return []
    interval_terurut = sorted(daftar_interval, key=lambda r: _kunci_batas_bawah(r[0], r[1]))
    hasil_interval: DaftarInterval = [interval_terurut[0]]
    for batas_bawah, batas_bawah_termasuk, batas_atas, batas_atas_termasuk in interval_terurut[1:]:
        bawah_lama, bawah_lama_termasuk, atas_lama, atas_lama_termasuk = hasil_interval[-1]
        if atas_lama is None:
            continue
        if batas_bawah is None or batas_bawah < atas_lama or (batas_bawah == atas_lama and (batas_bawah_termasuk or atas_lama_termasuk)):
            if _kunci_batas_atas(batas_atas, batas_atas_termasuk) > _kunci_batas_atas(atas_lama, atas_lama_termasuk):
                hasil_interval[-1] = (bawah_lama, bawah_lama_termasuk, batas_atas, batas_atas_termasuk)
        else:
            hasil_interval.append((batas_bawah, batas_bawah_termasuk, batas_atas, batas_atas_termasuk))
    return hasil_interval


def cari_irisan_interval(himpunan_pertama: DaftarInterval, himpunan_kedua: DaftarInterval) -> DaftarInterval:
    """Mencari irisan (∩) dari dua himpunan interval."""
    hasil_interval: DaftarInterval = []
    for bawah_1, bawah_1_termasuk, atas_1, atas_1_termasuk in himpunan_pertama:
        for bawah_2, bawah_2_termasuk, atas_2, atas_2_termasuk in himpunan_kedua:
            # Irisan: ambil batas bawah terbesar dan batas atas terkecil
            batas_bawah, batas_bawah_termasuk = (bawah_1, bawah_1_termasuk) if _kunci_batas_bawah(bawah_1, bawah_1_termasuk) >= _kunci_batas_bawah(bawah_2, bawah_2_termasuk) else (bawah_2, bawah_2_termasuk)
            batas_atas, batas_atas_termasuk = (atas_1, atas_1_termasuk) if _kunci_batas_atas(atas_1, atas_1_termasuk) <= _kunci_batas_atas(atas_2, atas_2_termasuk) else (atas_2, atas_2_termasuk)
            if batas_bawah is None or batas_atas is None or batas_bawah < batas_atas or (batas_bawah == batas_atas and batas_bawah_termasuk and batas_atas_termasuk):
                hasil_interval.append((batas_bawah, batas_bawah_termasuk, batas_atas, batas_atas_termasuk))
    return gabungkan_interval(hasil_interval)
