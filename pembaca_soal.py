"""Validasi dan parser input pengguna."""

from __future__ import annotations

import re
from fractions import Fraction

from model import OPERATOR_KEBALIKAN, DataPertidaksamaan


def baca_bentuk_linear(teks_input: str) -> tuple[Fraction, Fraction]:
    """Mengubah ekspresi linear ax + b menjadi pasangan (a, b)."""
    if not teks_input.strip():
        raise ValueError("Ekspresi tidak boleh kosong.")
    if re.search(r"\d\s+\d|[xX]\s+[xX\d]", teks_input):
        raise ValueError(f"Penulisan '{teks_input}' tidak valid.")

    teks_ringkas = re.sub(r"\s+", "", teks_input)
    if "(" in teks_ringkas or ")" in teks_ringkas:
        raise ValueError("Gunakan bentuk langsung ax + b atau |ax + b| tanpa tanda kurung.")

    pola_bentuk = re.compile(r"[+-]?(?:\d+(?:\.\d+)?\*?[xX]|\d+(?:\.\d+)?|[xX])")
    posisi, koefisien_x, konstanta = 0, Fraction(0), Fraction(0)
    while posisi < len(teks_ringkas):
        hasil_pencocokan = pola_bentuk.match(teks_ringkas, posisi)
        if not hasil_pencocokan:
            raise ValueError(f"Suku '{teks_input}' tidak valid (gunakan hanya variabel x, angka, +, -).")
        bagian_bentuk = hasil_pencocokan.group(0)
        if posisi > 0 and bagian_bentuk[0] not in "+-":
            raise ValueError(f"Operator '+' atau '-' hilang pada '{teks_input}'.")
        posisi = hasil_pencocokan.end()
        if bagian_bentuk.lower().endswith("x"):
            koefisien = bagian_bentuk[:-1].rstrip("*")
            koefisien_x += 1 if koefisien in ("", "+") else (-1 if koefisien == "-" else Fraction(koefisien))
        else:
            konstanta += Fraction(bagian_bentuk)
    return koefisien_x, konstanta


def baca_soal_pertidaksamaan(teks_soal: str) -> DataPertidaksamaan:
    """Memvalidasi dan memisahkan input pertidaksamaan."""
    if not teks_soal or not teks_soal.strip():
        raise ValueError("Soal pertidaksamaan tidak boleh kosong.")

    teks_input = teks_soal.strip()
    for lama, baru in (("≤", "<="), ("≥", ">="), ("−", "-"), ("–", "-"), ("×", "*"), ("·", "*")):
        teks_input = teks_input.replace(lama, baru)

    teks_kecil = teks_input.lower()
    if any(kata in teks_kecil for kata in ("/", "÷", "frac", "pecahan")):
        raise ValueError("Input pecahan tidak didukung.")
    if any(kata in teks_kecil for kata in ("^", "**", "pangkat")) or any(karakter in teks_input for karakter in "⁰¹²³⁴⁵⁶⁷⁸⁹"):
        raise ValueError("Input kuadrat atau pangkat tidak didukung.")
    if any(kata in teks_kecil for kata in ("√", "∛", "∜", "sqrt", "cbrt", "akar", "root")):
        raise ValueError("Input akar tidak didukung.")
    if re.search(r"(?<![<>])=(?![<>])", teks_input) or "=<" in teks_input or "=>" in teks_input:
        raise ValueError("Gunakan tanda pertidaksamaan yang valid: <, <=, >, atau >=.")

    daftar_operator = list(re.finditer(r"<=|>=|<|>", teks_input))
    if len(daftar_operator) != 1:
        raise ValueError("Masukkan tepat satu tanda pertidaksamaan (<, <=, >, atau >=).")

    temuan = daftar_operator[0]
    operator = temuan.group(0)
    ruas_kiri, ruas_kanan = teks_input[: temuan.start()].strip(), teks_input[temuan.end():].strip()
    if not ruas_kiri or not ruas_kanan:
        raise ValueError("Kedua ruas pertidaksamaan harus diisi.")
    # Jika harga mutlak ada di kanan, tukar ruas dan balik tandanya
    if "|" in ruas_kanan and "|" not in ruas_kiri:
        ruas_kiri, operator, ruas_kanan = ruas_kanan, OPERATOR_KEBALIKAN[operator], ruas_kiri

    if "|" in ruas_kiri or "|" in ruas_kanan:
        if "|" in ruas_kanan or ruas_kiri.count("|") != 2 or not (ruas_kiri.startswith("|") and ruas_kiri.endswith("|")):
            raise ValueError("Gunakan bentuk harga mutlak |ax + b| (tanda) c.")
        koefisien_x, konstanta = baca_bentuk_linear(ruas_kiri[1:-1])
        koefisien_kanan, batas_nilai = baca_bentuk_linear(ruas_kanan)
        if koefisien_kanan != 0:
            raise ValueError("Ruas kanan harga mutlak harus berupa konstanta c.")
        return DataPertidaksamaan("mutlak", koefisien_x, konstanta, operator, batas_nilai, teks_soal.strip())

    koefisien_kiri, konstanta_kiri = baca_bentuk_linear(ruas_kiri)
    koefisien_kanan, konstanta_kanan = baca_bentuk_linear(ruas_kanan)
    return DataPertidaksamaan("linear", koefisien_kiri - koefisien_kanan, konstanta_kiri, operator, konstanta_kanan, teks_soal.strip(), koefisien_kanan=koefisien_kanan)
