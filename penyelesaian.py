"""Menyelesaikan pertidaksamaan dan menyusun langkah perhitungannya."""

from __future__ import annotations

from fractions import Fraction

from format_teks import ubah_angka_ke_teks, ubah_bentuk_linear_ke_teks, ubah_himpunan_ke_teks
from interval import cari_irisan_interval, gabungkan_interval
from model import (HIMPUNAN_KOSONG, OPERATOR_KEBALIKAN, SEMUA_BILANGAN_REAL,
                   SIMBOL_OPERATOR, DaftarInterval, DataPertidaksamaan)


def hitung_pertidaksamaan_linear(koefisien_x: Fraction, konstanta: Fraction, operator: str, batas_nilai: Fraction, spasi_indentasi: str = "") -> tuple[DaftarInterval, list[str]]:
    daftar_langkah = [f"{spasi_indentasi}• Bentuk pertidaksamaan: {ubah_bentuk_linear_ke_teks(koefisien_x, konstanta)} {SIMBOL_OPERATOR[operator]} {ubah_angka_ke_teks(batas_nilai)}"]
    hasil_ruas_kanan = batas_nilai - konstanta
    if konstanta != 0:
        daftar_langkah.append(f"{spasi_indentasi}• Pindahkan konstanta: {ubah_bentuk_linear_ke_teks(koefisien_x, Fraction(0))} {SIMBOL_OPERATOR[operator]} {ubah_angka_ke_teks(hasil_ruas_kanan)}")

    if koefisien_x == 0:
        kondisi_benar = {"<": 0 < hasil_ruas_kanan, "<=": 0 <= hasil_ruas_kanan, ">": 0 > hasil_ruas_kanan, ">=": 0 >= hasil_ruas_kanan}[operator]
        daftar_langkah.append(f"{spasi_indentasi}• Hasil 0 {SIMBOL_OPERATOR[operator]} {ubah_angka_ke_teks(hasil_ruas_kanan)} → selalu {'benar (ℝ)' if kondisi_benar else 'salah (∅)'}.")
        return (SEMUA_BILANGAN_REAL if kondisi_benar else HIMPUNAN_KOSONG), daftar_langkah

    nilai_batas = hasil_ruas_kanan / koefisien_x
    if koefisien_x > 0:
        operator_akhir = operator
        if koefisien_x != 1:
            daftar_langkah.append(f"{spasi_indentasi}• Bagi kedua ruas dengan {ubah_angka_ke_teks(koefisien_x)} (positif, tanda tetap): x {SIMBOL_OPERATOR[operator_akhir]} {ubah_angka_ke_teks(nilai_batas)}")
    else:
        operator_akhir = OPERATOR_KEBALIKAN[operator]
        daftar_langkah.append(
            f"{spasi_indentasi}• Bagi kedua ruas dengan {ubah_angka_ke_teks(koefisien_x)} "
            f"(negatif → tanda berbalik dari {SIMBOL_OPERATOR[operator]} menjadi {SIMBOL_OPERATOR[operator_akhir]}): "
            f"x {SIMBOL_OPERATOR[operator_akhir]} {ubah_angka_ke_teks(nilai_batas)}"
        )
    batas_termasuk = operator_akhir in ("<=", ">=")
    himpunan = [(None, False, nilai_batas, batas_termasuk)] if operator_akhir in ("<", "<=") else [(nilai_batas, batas_termasuk, None, False)]
    return himpunan, daftar_langkah


def hitung_soal_pertidaksamaan(data_soal: DataPertidaksamaan) -> tuple[DaftarInterval, list[str]]:
    if data_soal.jenis_soal == "linear":
        himpunan, daftar_langkah = hitung_pertidaksamaan_linear(data_soal.koefisien_x, data_soal.konstanta, data_soal.operator, data_soal.batas_nilai)
        daftar_langkah.append(f"• Himpunan Penyelesaian (HP): {ubah_himpunan_ke_teks(himpunan)}")
        return himpunan, daftar_langkah

    isi = ubah_bentuk_linear_ke_teks(data_soal.koefisien_x, data_soal.konstanta)
    simbol = SIMBOL_OPERATOR[data_soal.operator]
    batas = ubah_angka_ke_teks(data_soal.batas_nilai)
    gunakan_irisan = data_soal.operator in ("<", "<=")
    jenis_gabungan = "irisan (∩)" if gunakan_irisan else "gabungan (∪)"
    daftar_langkah = [f"• Bentuk harga mutlak: |{isi}| {simbol} {batas}"]

    if data_soal.batas_nilai < 0:
        daftar_langkah += [
            f"• Sifat harga mutlak: |{isi}| selalu ≥ 0 (tidak pernah negatif).",
            f"• Tinjau dua kasus ({isi} dan -({isi})):",
            f"  - Kasus 1 [+({isi})]: {isi} {simbol} {batas}",
            f"  - Kasus 2 [-({isi})]: -({isi}) {simbol} {batas}",
        ]
        if gunakan_irisan:
            daftar_langkah.append(f"• Karena |{isi}| ≥ 0 tidak mungkin {simbol} {batas} → HP = ∅.")
            return HIMPUNAN_KOSONG, daftar_langkah
        daftar_langkah.append(f"• Karena |{isi}| ≥ 0 selalu {simbol} {batas} → HP = (-∞, ∞)  (ℝ).")
        return SEMUA_BILANGAN_REAL, daftar_langkah

    daftar_langkah.append(f"• Pecah menjadi dua kasus dan gabungkan dengan {jenis_gabungan}:")
    daftar_langkah.append(f"  [Kasus 1: +({isi})]")
    hp_1, langkah_1 = hitung_pertidaksamaan_linear(data_soal.koefisien_x, data_soal.konstanta, data_soal.operator, data_soal.batas_nilai, "    ")
    daftar_langkah += langkah_1 + [f"    → HP₁ = {ubah_himpunan_ke_teks(hp_1)}", f"  [Kasus 2: -({isi})]"]
    hp_2, langkah_2 = hitung_pertidaksamaan_linear(-data_soal.koefisien_x, -data_soal.konstanta, data_soal.operator, data_soal.batas_nilai, "    ")
    daftar_langkah += langkah_2 + [f"    → HP₂ = {ubah_himpunan_ke_teks(hp_2)}"]

    himpunan = cari_irisan_interval(hp_1, hp_2) if gunakan_irisan else gabungkan_interval(hp_1 + hp_2)
    simbol_gabungan = "∩" if gunakan_irisan else "∪"
    daftar_langkah.append(f"• Hasil {jenis_gabungan}: {ubah_himpunan_ke_teks(hp_1)} {simbol_gabungan} {ubah_himpunan_ke_teks(hp_2)} = {ubah_himpunan_ke_teks(himpunan)}")
    return himpunan, daftar_langkah
