"""Tipe data dan konstanta yang dipakai bersama oleh semua modul."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Optional

# Rentang interval: (batas_bawah, bawah_termasuk, batas_atas, atas_termasuk).
# Nilai None menandakan tak hingga (-∞ atau +∞).
Interval = tuple[Optional[Fraction], bool, Optional[Fraction], bool]
DaftarInterval = list[Interval]

SIMBOL_OPERATOR = {"<": "<", "<=": "≤", ">": ">", ">=": "≥"}
OPERATOR_KEBALIKAN = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}
HIMPUNAN_KOSONG: DaftarInterval = []
SEMUA_BILANGAN_REAL: DaftarInterval = [(None, False, None, False)]


@dataclass(frozen=True)
class DataPertidaksamaan:
    jenis_soal: str  # "linear" atau "mutlak"
    koefisien_x: Fraction
    konstanta: Fraction
    operator: str
    batas_nilai: Fraction
    teks_awal: str
    koefisien_kanan: Fraction = Fraction(0)
