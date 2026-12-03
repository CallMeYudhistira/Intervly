"""
Intervly — Aplikasi Penyelesaian Pertidaksamaan Linear dan Nilai Mutlak.

Mendukung pertidaksamaan linear berbentuk ax + b dibandingkan dengan c.
Mendukung pertidaksamaan nilai mutlak berbentuk |ax + b| dibandingkan dengan c.
(Belum mendukung bentuk kuadrat/pangkat, akar, maupun pecahan.)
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

# Rentang: batas bawah dan atas, beserta penanda apakah setiap batas termasuk dalam HP. None berarti tak hingga.
Rentang = tuple[Optional[Fraction], bool, Optional[Fraction], bool]
HimpunanPenyelesaian = list[Rentang]

SIMBOL_OPERATOR = {"<": "<", "<=": "≤", ">": ">", ">=": "≥"}
BALIK_TANDA_OPERATOR = {"<": ">", "<=": ">=", ">": "<", ">=": "<="}
HIMPUNAN_KOSONG: HimpunanPenyelesaian = []
SELURUH_BILANGAN_REAL: HimpunanPenyelesaian = [(None, False, None, False)]

CONTOH_UJI_WAJIB = [
    ("3x - 2 >= 4", "[2, ∞)"),
    ("|x - 2| < 3", "(-1, 5)"),
    ("|2x + 1| >= 5", "(-∞, -3] ∪ [2, ∞)"),
    ("|x + 1| < -2", "∅"),
    ("|x + 1| >= -2", "(-∞, ∞)  (ℝ)"),
    ("-2x + 4 > 0", "(-∞, 2)"),
]


@dataclass(frozen=True)
class DataSoal:
    jenis_soal: str  # "linear" atau "abs"
    koefisien_x: Fraction
    konstanta: Fraction
    operator: str
    nilai_pembanding: Fraction
    teks_soal: str
    koefisien_x_ruas_kanan: Fraction = Fraction(0)


# --- 1. Mengatur tampilan angka, himpunan penyelesaian (HP), dan garis bilangan teks ---

def format_angka(nilai: Fraction) -> str:
    """Mengubah bilangan menjadi teks, termasuk pecahan seperti 1/2."""
    return str(nilai.numerator) if nilai.denominator == 1 else f"{nilai.numerator}/{nilai.denominator}"


def format_bentuk_linear(koefisien_x: Fraction, konstanta: Fraction) -> str:
    """Merapikan tampilan bentuk matematika ax + b."""
    if koefisien_x == 0:
        return format_angka(konstanta)
    sumbu = "x" if koefisien_x == 1 else ("-x" if koefisien_x == -1 else f"{format_angka(koefisien_x)}x")
    if konstanta == 0:
        return sumbu
    return f"{sumbu} + {format_angka(konstanta)}" if konstanta > 0 else f"{sumbu} - {format_angka(-konstanta)}"


def format_himpunan_penyelesaian(hp: HimpunanPenyelesaian) -> str:
    """Mengubah hasil hitung menjadi notasi interval atau himpunan."""
    if not hp:
        return "∅"
    if hp == SELURUH_BILANGAN_REAL:
        return "(-∞, ∞)  (ℝ)"
    daftar_hasil = []
    for batas_bawah, batas_bawah_termasuk, batas_atas, batas_atas_termasuk in hp:
        if batas_bawah is not None and batas_bawah == batas_atas and batas_bawah_termasuk and batas_atas_termasuk:
            daftar_hasil.append("{" + format_angka(batas_bawah) + "}")
        else:
            tanda_kiri = "[" if (batas_bawah is not None and batas_bawah_termasuk) else "("
            tanda_kanan = "]" if (batas_atas is not None and batas_atas_termasuk) else ")"
            daftar_hasil.append(f"{tanda_kiri}{'-∞' if batas_bawah is None else format_angka(batas_bawah)}, {'∞' if batas_atas is None else format_angka(batas_atas)}{tanda_kanan}")
    return " ∪ ".join(daftar_hasil)


def ambil_batas_himpunan(hp: HimpunanPenyelesaian) -> list[tuple[Fraction, bool]]:
    """Mengambil titik batas dari seluruh interval HP."""
    daftar_titik_batas: dict[Fraction, bool] = {}
    for batas_bawah, batas_bawah_termasuk, batas_atas, batas_atas_termasuk in hp:
        if batas_bawah is not None:
            daftar_titik_batas[batas_bawah] = daftar_titik_batas.get(batas_bawah, False) or batas_bawah_termasuk
        if batas_atas is not None:
            daftar_titik_batas[batas_atas] = daftar_titik_batas.get(batas_atas, False) or batas_atas_termasuk
    return sorted(daftar_titik_batas.items())


def buat_garis_bilangan_teks(hp: HimpunanPenyelesaian) -> str:
    """Menggambar garis bilangan sederhana menggunakan karakter terminal."""
    if not hp:
        return "  ◄──────────────────────────────────────►  (∅ / himpunan kosong)"
    if hp == SELURUH_BILANGAN_REAL:
        return "  ◄══════════════════════════════════════►  (ℝ / seluruh bilangan real)"
    batas_himpunan = ambil_batas_himpunan(hp)
    lebar_garis = 42
    posisi_titik_batas = [lebar_garis // 2] if len(batas_himpunan) == 1 else [10, lebar_garis - 11]
    karakter_garis = ["─"] * lebar_garis
    karakter_garis[0], karakter_garis[-1] = "◄", "►"

    def apakah_nilai_termasuk(x: Fraction) -> bool:
        """Memeriksa apakah suatu nilai berada dalam interval penyelesaian."""
        return any(
            (batas_bawah is None or (x >= batas_bawah if batas_bawah_termasuk else x > batas_bawah))
            and (batas_atas is None or (x <= batas_atas if batas_atas_termasuk else x < batas_atas))
            for batas_bawah, batas_bawah_termasuk, batas_atas, batas_atas_termasuk in hp
        )

    tepi_interval: list[Optional[Fraction]] = [None] + [titik_batas for titik_batas, _ in batas_himpunan] + [None]
    posisi = [1] + posisi_titik_batas + [lebar_garis - 1]
    for indeks in range(len(tepi_interval) - 1):
        batas_kiri_interval, batas_kanan_interval = tepi_interval[indeks], tepi_interval[indeks + 1]
        nilai_contoh = (batas_kanan_interval - 1) if batas_kiri_interval is None else ((batas_kiri_interval + 1) if batas_kanan_interval is None else (batas_kiri_interval + batas_kanan_interval) / 2)
        if apakah_nilai_termasuk(nilai_contoh):
            for posisi_karakter in range(posisi[indeks] + (1 if indeks > 0 else 0), posisi[indeks + 1]):
                karakter_garis[posisi_karakter] = "═"
    for col, (_, termasuk_batas) in zip(posisi_titik_batas, batas_himpunan):
        karakter_garis[col] = "●" if termasuk_batas else "○"

    daftar_label = [" "] * (lebar_garis + 10)
    for col, (nilai_batas, _) in zip(posisi_titik_batas, batas_himpunan):
        label_angka = format_angka(nilai_batas)
        posisi_awal = max(0, col - len(label_angka) // 2)
        daftar_label[posisi_awal : posisi_awal + len(label_angka)] = list(label_angka)
    return f"  {''.join(karakter_garis)}\n  {''.join(daftar_label).rstrip()}"


# --- 2. Mengolah interval: merapikan, mencari irisan, dan mencari gabungan ---

def kunci_batas_bawah(batas_bawah: Optional[Fraction], batas_bawah_termasuk: bool) -> tuple[float, int]:
    """Membantu mengurutkan interval berdasarkan batas bawahnya."""
    return (float("-inf") if batas_bawah is None else float(batas_bawah), 0 if batas_bawah_termasuk else 1)


def kunci_batas_atas(batas_atas: Optional[Fraction], batas_atas_termasuk: bool) -> tuple[float, int]:
    """Membantu membandingkan batas atas interval."""
    return (float("inf") if batas_atas is None else float(batas_atas), 1 if batas_atas_termasuk else 0)


def rapikan_himpunan_interval(daftar_interval: HimpunanPenyelesaian) -> HimpunanPenyelesaian:
    """Mengurutkan dan menggabungkan interval yang saling beririsan atau bersambungan."""
    if not daftar_interval:
        return []
    interval_terurut = sorted(daftar_interval, key=lambda interval: kunci_batas_bawah(interval[0], interval[1]))
    interval_tergabung: HimpunanPenyelesaian = [interval_terurut[0]]
    for batas_bawah, batas_bawah_termasuk, batas_atas, batas_atas_termasuk in interval_terurut[1:]:
        batas_bawah_sebelumnya, batas_bawah_sebelumnya_termasuk, batas_atas_sebelumnya, batas_atas_sebelumnya_termasuk = interval_tergabung[-1]
        if batas_atas_sebelumnya is None:
            continue
        if batas_bawah is None or batas_bawah < batas_atas_sebelumnya or (batas_bawah == batas_atas_sebelumnya and (batas_bawah_termasuk or batas_atas_sebelumnya_termasuk)):
            if kunci_batas_atas(batas_atas, batas_atas_termasuk) > kunci_batas_atas(batas_atas_sebelumnya, batas_atas_sebelumnya_termasuk):
                interval_tergabung[-1] = (batas_bawah_sebelumnya, batas_bawah_sebelumnya_termasuk, batas_atas, batas_atas_termasuk)
        else:
            interval_tergabung.append((batas_bawah, batas_bawah_termasuk, batas_atas, batas_atas_termasuk))
    return interval_tergabung


def cari_irisan_himpunan(himpunan_pertama: HimpunanPenyelesaian, himpunan_kedua: HimpunanPenyelesaian) -> HimpunanPenyelesaian:
    """Mencari bagian yang sama dari dua himpunan penyelesaian."""
    hasil_irisan: HimpunanPenyelesaian = []
    for batas_bawah_pertama, batas_bawah_pertama_termasuk, batas_atas_pertama, batas_atas_pertama_termasuk in himpunan_pertama:
        for batas_bawah_kedua, batas_bawah_kedua_termasuk, batas_atas_kedua, batas_atas_kedua_termasuk in himpunan_kedua:
            batas_bawah, batas_bawah_termasuk = (batas_bawah_pertama, batas_bawah_pertama_termasuk) if kunci_batas_bawah(batas_bawah_pertama, batas_bawah_pertama_termasuk) >= kunci_batas_bawah(batas_bawah_kedua, batas_bawah_kedua_termasuk) else (batas_bawah_kedua, batas_bawah_kedua_termasuk)
            batas_atas, batas_atas_termasuk = (batas_atas_pertama, batas_atas_pertama_termasuk) if kunci_batas_atas(batas_atas_pertama, batas_atas_pertama_termasuk) <= kunci_batas_atas(batas_atas_kedua, batas_atas_kedua_termasuk) else (batas_atas_kedua, batas_atas_kedua_termasuk)
            if batas_bawah is None or batas_atas is None or batas_bawah < batas_atas or (batas_bawah == batas_atas and batas_bawah_termasuk and batas_atas_termasuk):
                hasil_irisan.append((batas_bawah, batas_bawah_termasuk, batas_atas, batas_atas_termasuk))
    return rapikan_himpunan_interval(hasil_irisan)


# --- 3. Membaca dan memeriksa bentuk input pertidaksamaan ---

def validasi_bentuk_input(teks: str) -> None:
    """Memeriksa agar input sesuai batas kemampuan program."""
    perintah_huruf_kecil = teks.lower()
    if any(kata_pemeriksaan in perintah_huruf_kecil for kata_pemeriksaan in ("/", "÷", "frac", "pecahan")):
        raise ValueError("Input pecahan belum didukung pada versi sederhana ini.")
    if any(kata_pemeriksaan in perintah_huruf_kecil for kata_pemeriksaan in ("^", "**", "pangkat")) or any(karakter in teks for karakter in "⁰¹²³⁴⁵⁶⁷⁸⁹"):
        raise ValueError("Input kuadrat atau pangkat belum didukung pada versi sederhana ini.")
    if any(kata_pemeriksaan in perintah_huruf_kecil for kata_pemeriksaan in ("√", "∛", "∜", "sqrt", "cbrt", "akar", "root")):
        raise ValueError("Input akar belum didukung pada versi sederhana ini.")


def baca_bentuk_linear(teks: str) -> tuple[Fraction, Fraction]:
    """Membaca bentuk linear dan mengambil koefisien x serta konstantanya."""
    if not teks.strip():
        raise ValueError("Bentuk pertidaksamaan tidak boleh kosong.")
    if re.search(r"\d\s+\d|[xX]\s+[xX\d]", teks):
        raise ValueError(f"Penulisan '{teks}' tidak valid.")
    teks_ringkas = re.sub(r"\s+", "", teks)
    if "(" in teks_ringkas or ")" in teks_ringkas:
        raise ValueError("Gunakan bentuk ax + b atau |ax + b| tanpa tanda kurung.")

    pola_suku = re.compile(r"[+-]?(?:\d+(?:\.\d+)?\*?[xX]|\d+(?:\.\d+)?|[xX])")
    posisi, koefisien_x, konstanta = 0, Fraction(0), Fraction(0)
    while posisi < len(teks_ringkas):
        hasil_pencocokan = pola_suku.match(teks_ringkas, posisi)
        if not hasil_pencocokan:
            if "*" in teks_ringkas[posisi:] and "x" in teks_ringkas.lower():
                raise ValueError("Bentuk kuadrat atau perkalian antarvariabel belum didukung.")
            raise ValueError(f"Bagian '{teks}' tidak dikenali. Gunakan variabel x, angka, tanda tambah, dan tanda kurang.")
        teks_suku = hasil_pencocokan.group(0)
        if posisi > 0 and teks_suku[0] not in "+-":
            raise ValueError(f"Operator '+' atau '-' hilang pada '{teks}'.")
        posisi = hasil_pencocokan.end()
        if teks_suku.lower().endswith("x"):
            teks_koefisien = teks_suku[:-1].rstrip("*")
            koefisien_x += 1 if teks_koefisien in ("", "+") else (-1 if teks_koefisien == "-" else Fraction(teks_koefisien))
        else:
            konstanta += Fraction(teks_suku)
    return koefisien_x, konstanta


def baca_pertidaksamaan(teks_soal: str) -> DataSoal:
    """Memisahkan input menjadi ruas kiri, operator, dan ruas kanan."""
    if not teks_soal or not teks_soal.strip():
        raise ValueError("Soal pertidaksamaan belum diisi.")
    teks = teks_soal.strip()
    for simbol_awal, simbol_pengganti in (("≤", "<="), ("≥", ">="), ("−", "-"), ("–", "-"), ("×", "*"), ("·", "*")):
        teks = teks.replace(simbol_awal, simbol_pengganti)

    validasi_bentuk_input(teks)
    if "=<" in teks or "=>" in teks:
        raise ValueError("Penulisan operator belum benar. Gunakan '<=' atau '>='. ")
    if re.search(r"(?<![<>])=", teks):
        raise ValueError("Gunakan tanda pertidaksamaan (<, <=, >, >=), bukan tanda sama dengan (=).")

    daftar_operator = list(re.finditer(r"<=|>=|<|>", teks))
    if len(daftar_operator) != 1:
        pesan_kesalahan = "Tanda pertidaksamaan (<, <=, >, >=) belum ditemukan." if not daftar_operator else "Masukkan tepat satu tanda pertidaksamaan."
        raise ValueError(pesan_kesalahan)

    hasil_pencocokan = daftar_operator[0]
    ruas_kiri, operator, ruas_kanan = teks[: hasil_pencocokan.start()].strip(), hasil_pencocokan.group(0), teks[hasil_pencocokan.end() :].strip()
    if not ruas_kiri or not ruas_kanan:
        raise ValueError("Ruas kiri dan ruas kanan pertidaksamaan harus diisi.")
    if "|" in ruas_kanan and "|" not in ruas_kiri:
        ruas_kiri, operator, ruas_kanan = ruas_kanan, BALIK_TANDA_OPERATOR[operator], ruas_kiri

    if "|" in ruas_kiri or "|" in ruas_kanan:
        if "|" in ruas_kanan or ruas_kiri.count("|") != 2 or not (ruas_kiri.startswith("|") and ruas_kiri.endswith("|")):
            raise ValueError("Masukkan satu nilai mutlak dengan bentuk |ax + b| dan konstanta di ruas kanan.")
        koefisien_x, konstanta = baca_bentuk_linear(ruas_kiri[1:-1])
        koefisien_x_ruas_kanan_mutlak, konstanta_ruas_kanan_mutlak = baca_bentuk_linear(ruas_kanan)
        if koefisien_x_ruas_kanan_mutlak != 0:
            raise ValueError("Ruas kanan nilai mutlak harus berupa konstanta.")
        return DataSoal("abs", koefisien_x, konstanta, operator, konstanta_ruas_kanan_mutlak, teks_soal.strip())

    koefisien_x_kiri, konstanta_kiri = baca_bentuk_linear(ruas_kiri)
    koefisien_x_kanan, konstanta_kanan = baca_bentuk_linear(ruas_kanan)
    return DataSoal("linear", koefisien_x_kiri - koefisien_x_kanan, konstanta_kiri, operator, konstanta_kanan, teks_soal.strip(), koefisien_x_ruas_kanan=koefisien_x_kanan)


# --- 4. Menghitung pertidaksamaan dan menyusun langkah penyelesaian ---

def selesaikan_pertidaksamaan_linear(koefisien_x: Fraction, konstanta: Fraction, operator: str, nilai_pembanding: Fraction, indentasi: str = "") -> tuple[HimpunanPenyelesaian, list[str]]:
    """Menyelesaikan pertidaksamaan linear dan menyiapkan langkah hitungnya."""
    langkah_penyelesaian = [f"{indentasi}• Bentuk awal pertidaksamaan: {format_bentuk_linear(koefisien_x, konstanta)} {SIMBOL_OPERATOR[operator]} {format_angka(nilai_pembanding)}"]
    ruas_kanan_hasil = nilai_pembanding - konstanta
    if konstanta != 0:
        langkah_penyelesaian.append(f"{indentasi}• Pindahkan konstanta ke ruas kanan: {format_bentuk_linear(koefisien_x, Fraction(0))} {SIMBOL_OPERATOR[operator]} {format_angka(ruas_kanan_hasil)}")
    if koefisien_x == 0:
        sesuai = {"<": 0 < ruas_kanan_hasil, "<=": 0 <= ruas_kanan_hasil, ">": 0 > ruas_kanan_hasil, ">=": 0 >= ruas_kanan_hasil}[operator]
        langkah_penyelesaian.append(f"{indentasi}• Hasil 0 {SIMBOL_OPERATOR[operator]} {format_angka(ruas_kanan_hasil)} → selalu {'benar (semua bilangan real memenuhi)' if sesuai else 'salah (tidak ada penyelesaian)' }.")
        return (SELURUH_BILANGAN_REAL if sesuai else HIMPUNAN_KOSONG), langkah_penyelesaian

    nilai_batas = ruas_kanan_hasil / koefisien_x
    if koefisien_x > 0:
        operator_hasil = operator
        if koefisien_x != 1:
            langkah_penyelesaian.append(f"{indentasi}• Bagi kedua ruas dengan {format_angka(koefisien_x)} (bilangan positif, tanda tetap): x {SIMBOL_OPERATOR[operator_hasil]} {format_angka(nilai_batas)}")
    else:
        operator_hasil = BALIK_TANDA_OPERATOR[operator]
        langkah_penyelesaian.append(f"{indentasi}• Bagi kedua ruas dengan {format_angka(koefisien_x)} (bilangan negatif, tanda berbalik dari {SIMBOL_OPERATOR[operator]} ke {SIMBOL_OPERATOR[operator_hasil]}): x {SIMBOL_OPERATOR[operator_hasil]} {format_angka(nilai_batas)}")
    termasuk_batas = operator_hasil in ("<=", ">=")
    return ([(None, False, nilai_batas, termasuk_batas)] if operator_hasil in ("<", "<=") else [(nilai_batas, termasuk_batas, None, False)]), langkah_penyelesaian


def selesaikan_soal(data_soal: DataSoal) -> tuple[HimpunanPenyelesaian, list[str]]:
    """Memilih penyelesaian linear atau nilai mutlak sesuai jenis soal."""
    if data_soal.jenis_soal == "linear":
        hp, langkah_penyelesaian = selesaikan_pertidaksamaan_linear(data_soal.koefisien_x, data_soal.konstanta, data_soal.operator, data_soal.nilai_pembanding)
        langkah_penyelesaian.append(f"• Himpunan Penyelesaian (HP): {format_himpunan_penyelesaian(hp)}")
        return hp, langkah_penyelesaian

    isi_nilai_mutlak, simbol_operator = format_bentuk_linear(data_soal.koefisien_x, data_soal.konstanta), SIMBOL_OPERATOR[data_soal.operator]
    gunakan_irisan = data_soal.operator in ("<", "<=")
    metode_penggabungan = "IRISAN (∩)" if gunakan_irisan else "GABUNGAN (∪)"
    langkah_penyelesaian = [f"• Bentuk nilai mutlak: |{isi_nilai_mutlak}| {simbol_operator} {format_angka(data_soal.nilai_pembanding)}"]

    if data_soal.nilai_pembanding < 0:
        langkah_penyelesaian += [
            f"• Sifat nilai mutlak: |{isi_nilai_mutlak}| selalu ≥ 0 (tidak pernah negatif).",
            f"• Pemecahan dua kasus ({isi_nilai_mutlak} dan -({isi_nilai_mutlak})) dengan {metode_penggabungan}:",
            f"  - Kasus 1 [+({isi_nilai_mutlak})]: {isi_nilai_mutlak} {simbol_operator} {format_angka(data_soal.nilai_pembanding)}",
            f"  - Kasus 2 [-({isi_nilai_mutlak})]: -({isi_nilai_mutlak}) {simbol_operator} {format_angka(data_soal.nilai_pembanding)}",
        ]
        if gunakan_irisan:
            langkah_penyelesaian.append(f"• Karena |{isi_nilai_mutlak}| ≥ 0 tidak mungkin {simbol_operator} {format_angka(data_soal.nilai_pembanding)} → HP = ∅.")
            return HIMPUNAN_KOSONG, langkah_penyelesaian
        langkah_penyelesaian.append(f"• Karena |{isi_nilai_mutlak}| ≥ 0 selalu {simbol_operator} {format_angka(data_soal.nilai_pembanding)} → HP = (-∞, ∞)  (ℝ).")
        return SELURUH_BILANGAN_REAL, langkah_penyelesaian

    langkah_penyelesaian.append(f"• Pisahkan menjadi dua kasus, lalu gabungkan menggunakan {metode_penggabungan}:")
    langkah_penyelesaian.append(f"  [Kasus pertama: gunakan +({isi_nilai_mutlak})]")
    hp_kasus_pertama, himpunan_pertama = selesaikan_pertidaksamaan_linear(data_soal.koefisien_x, data_soal.konstanta, data_soal.operator, data_soal.nilai_pembanding, "    ")
    langkah_penyelesaian += himpunan_pertama + [f"    → HP₁ = {format_himpunan_penyelesaian(hp_kasus_pertama)}", f"  [Kasus kedua: gunakan -({isi_nilai_mutlak})]"]
    hp_kasus_kedua, himpunan_kedua = selesaikan_pertidaksamaan_linear(-data_soal.koefisien_x, -data_soal.konstanta, data_soal.operator, data_soal.nilai_pembanding, "    ")
    langkah_penyelesaian += himpunan_kedua + [f"    → HP₂ = {format_himpunan_penyelesaian(hp_kasus_kedua)}"]

    hp = cari_irisan_himpunan(hp_kasus_pertama, hp_kasus_kedua) if gunakan_irisan else rapikan_himpunan_interval(hp_kasus_pertama + hp_kasus_kedua)
    simbol_penggabungan = "∩" if gunakan_irisan else "∪"
    langkah_penyelesaian.append(f"• Gabungkan menggunakan operasi {simbol_penggabungan}): {format_himpunan_penyelesaian(hp_kasus_pertama)} {simbol_penggabungan} {format_himpunan_penyelesaian(hp_kasus_kedua)} = {format_himpunan_penyelesaian(hp)}")
    return hp, langkah_penyelesaian


# --- 5. Membuat visualisasi grafik dan garis bilangan ---

def buat_grafik_dan_garis_bilangan(data_soal: DataSoal, hp: HimpunanPenyelesaian) -> Figure:
    """Membuat grafik Kartesius dan garis bilangan dari hasil HP."""
    batas_himpunan = ambil_batas_himpunan(hp)
    titik_acuan_grafik = [float(titik_batas) for titik_batas, _ in batas_himpunan] + ([float(-data_soal.konstanta / data_soal.koefisien_x)] if data_soal.koefisien_x != 0 else [])
    batas_x_minimum, batas_x_maksimum = (min(titik_acuan_grafik) - 4.0, max(titik_acuan_grafik) + 4.0) if titik_acuan_grafik else (-6.0, 6.0)
    if batas_x_maksimum - batas_x_minimum < 8.0:
        titik_tengah = (batas_x_minimum + batas_x_maksimum) / 2.0
        batas_x_minimum, batas_x_maksimum = titik_tengah - 4.0, titik_tengah + 4.0

    daftar_nilai_x = [batas_x_minimum + indeks * (batas_x_maksimum - batas_x_minimum) / 200.0 for indeks in range(201)]
    if data_soal.jenis_soal == "abs" and data_soal.koefisien_x != 0 and batas_x_minimum < float(-data_soal.konstanta / data_soal.koefisien_x) < batas_x_maksimum:
        daftar_nilai_x = sorted(daftar_nilai_x + [float(-data_soal.konstanta / data_soal.koefisien_x)])
    koefisien_x_desimal, konstanta_desimal, pembanding_desimal, koefisien_ruas_kanan_desimal = float(data_soal.koefisien_x), float(data_soal.konstanta), float(data_soal.nilai_pembanding), float(data_soal.koefisien_x_ruas_kanan)
    nilai_y_ruas_kiri = [abs(koefisien_x_desimal * x + konstanta_desimal) if data_soal.jenis_soal == "abs" else (koefisien_x_desimal + koefisien_ruas_kanan_desimal) * x + konstanta_desimal for x in daftar_nilai_x]
    nilai_y_ruas_kanan = [koefisien_ruas_kanan_desimal * x + pembanding_desimal for x in daftar_nilai_x]

    gambar, (sumbu_grafik, sumbu_garis_bilangan) = plt.subplots(2, 1, figsize=(9.2, 6.4), gridspec_kw={"height_ratios": [3, 1.3]})
    gambar.suptitle(f"{data_soal.teks_soal}   →   HP = {format_himpunan_penyelesaian(hp)}", fontsize=13, fontweight="bold")

    # Grafik fungsi + sumbu-x memenuhi
    sumbu_grafik.grid(True, linestyle=":", color="#cbd5e1")
    sumbu_grafik.axhline(0, color="#475569", lw=1.1)
    sumbu_grafik.axvline(0, color="#94a3b8", lw=0.9, ls="--")
    sumbu_grafik.plot(daftar_nilai_x, nilai_y_ruas_kiri, color="#2563eb", lw=2.2, label=f"y = |{format_bentuk_linear(data_soal.koefisien_x, data_soal.konstanta)}|" if data_soal.jenis_soal == "abs" else f"y = {format_bentuk_linear(data_soal.koefisien_x + data_soal.koefisien_x_ruas_kanan, data_soal.konstanta)}")
    sumbu_grafik.plot(daftar_nilai_x, nilai_y_ruas_kanan, color="#dc2626", lw=2.0, ls="--", label=f"y = {format_bentuk_linear(data_soal.koefisien_x_ruas_kanan, data_soal.nilai_pembanding)}")

    def gambar_titik_batas(sumbu, ukuran_titik: int, tampilkan_label_angka: bool = False) -> None:
        """Menggambar titik batas penuh atau kosong pada visualisasi."""
        for nilai_batas, termasuk_batas in batas_himpunan:
            posisi_x_titik = float(nilai_batas)
            sumbu.scatter([posisi_x_titik], [0], s=ukuran_titik, facecolor="#16a34a" if termasuk_batas else "white",
                       edgecolor="#14532d" if termasuk_batas else "#16a34a", lw=2.2, zorder=7)
            if tampilkan_label_angka:
                sumbu.text(posisi_x_titik, -0.45, format_angka(nilai_batas), ha="center", va="top", fontsize=9.5, fontweight="bold")

    if hp == SELURUH_BILANGAN_REAL:
        sumbu_grafik.axvspan(batas_x_minimum, batas_x_maksimum, color="#22c55e", alpha=0.14)
        sumbu_grafik.plot([batas_x_minimum, batas_x_maksimum], [0, 0], color="#16a34a", lw=5.0, label="Sumbu-x memenuhi (ℝ)")
    elif not hp:
        sumbu_grafik.text(0.5, 0.88, "HP = ∅ (Tidak ada bagian sumbu-x yang memenuhi)", transform=sumbu_grafik.transAxes,
                  ha="center", color="#991b1b", fontweight="bold",
                  bbox=dict(boxstyle="round,pad=0.3", facecolor="#fee2e2", edgecolor="#ef4444"))
    else:
        for indeks, (batas_bawah, _, batas_atas, _) in enumerate(hp):
            batas_awal, batas_akhir = (batas_x_minimum if batas_bawah is None else float(batas_bawah)), (batas_x_maksimum if batas_atas is None else float(batas_atas))
            sumbu_grafik.axvspan(batas_awal, batas_akhir, color="#22c55e", alpha=0.14)
            sumbu_grafik.plot([batas_awal, batas_akhir], [0, 0], color="#16a34a", lw=5.0, solid_capstyle="butt",
                      label="Daerah memenuhi pada sumbu-x" if indeks == 0 else None)
        gambar_titik_batas(sumbu_grafik, 85)
    sumbu_grafik.set(xlim=(batas_x_minimum, batas_x_maksimum), xlabel="x", ylabel="y", title="Grafik Fungsi dan Daerah Penyelesaian pada Sumbu-x")
    sumbu_grafik.legend(loc="best", fontsize=9)

    # Garis bilangan (ax.plot + ax.scatter + arsiran)
    rentang_x = batas_x_maksimum - batas_x_minimum
    sumbu_garis_bilangan.plot([batas_x_minimum, batas_x_maksimum], [0, 0], color="#334155", lw=2.0, zorder=2)
    if hp == SELURUH_BILANGAN_REAL:
        sumbu_garis_bilangan.plot([batas_x_minimum, batas_x_maksimum], [0, 0], color="#16a34a", lw=5.5, zorder=3)
        sumbu_garis_bilangan.fill_between([batas_x_minimum + 0.015 * rentang_x, batas_x_maksimum - 0.015 * rentang_x], -0.25, 0.25,
                          facecolor="#86efac", alpha=0.5, hatch="///", edgecolor="#15803d", zorder=1)
    elif not hp:
        sumbu_garis_bilangan.text(0.5, 0.68, "HP = ∅ (Tidak ada daerah diarsir)", transform=sumbu_garis_bilangan.transAxes,
                  ha="center", color="#991b1b", fontweight="bold")
    else:
        for batas_bawah, _, batas_atas, _ in hp:
            batas_awal, batas_akhir = (batas_x_minimum if batas_bawah is None else float(batas_bawah)), (batas_x_maksimum if batas_atas is None else float(batas_atas))
            sumbu_garis_bilangan.plot([batas_awal, batas_akhir], [0, 0], color="#16a34a", lw=5.5, solid_capstyle="butt", zorder=3)
            awal_arsiran, akhir_arsiran = batas_awal + (0.015 * rentang_x if batas_bawah is None else 0), batas_akhir - (0.015 * rentang_x if batas_atas is None else 0)
            if akhir_arsiran > awal_arsiran:
                sumbu_garis_bilangan.fill_between([awal_arsiran, akhir_arsiran], -0.25, 0.25, facecolor="#86efac", alpha=0.5,
                                  hatch="///", edgecolor="#15803d", zorder=1)
            if batas_bawah is None:
                sumbu_garis_bilangan.annotate("", xy=(batas_x_minimum, 0), xytext=(batas_x_minimum + 0.04 * rentang_x, 0),
                              arrowprops=dict(arrowstyle="-|>", color="#16a34a", lw=2.5), zorder=6)
            if batas_atas is None:
                sumbu_garis_bilangan.annotate("", xy=(batas_x_maksimum, 0), xytext=(batas_x_maksimum - 0.04 * rentang_x, 0),
                              arrowprops=dict(arrowstyle="-|>", color="#16a34a", lw=2.5), zorder=6)
        gambar_titik_batas(sumbu_garis_bilangan, 130, tampilkan_label_angka=True)

    sumbu_garis_bilangan.set(xlim=(batas_x_minimum, batas_x_maksimum), ylim=(-0.9, 0.85), yticks=[], title="Garis Bilangan dan Daerah Penyelesaian")
    for nama_sisi in ("left", "right", "top"):
        sumbu_garis_bilangan.spines[nama_sisi].set_visible(False)
    sumbu_garis_bilangan.legend(
        handles=[
            Line2D([0], [0], marker="o", color="none", markerfacecolor="#16a34a", markeredgecolor="#14532d", ms=8, label="Titik penuh: batas termasuk dalam jawaban (≤, ≥)"),
            Line2D([0], [0], marker="o", color="none", markerfacecolor="white", markeredgecolor="#16a34a", mew=2, ms=8, label="Titik kosong: batas tidak termasuk dalam jawaban (<, >)"),
            Patch(facecolor="#86efac", edgecolor="#15803d", hatch="///", alpha=0.5, label="Daerah penyelesaian"),
        ],
        loc="upper right", ncol=3, fontsize=8,
    )
    gambar.tight_layout(rect=[0, 0, 1, 0.94])
    return gambar


# --- 6. Menjalankan aplikasi melalui terminal dan menguji contoh soal ---

def proses_dan_tampilkan_hasil(teks_soal: str, tampilkan_grafik: bool = True, lokasi_simpan: Optional[str] = None) -> bool:
    """Menjalankan perhitungan dan menampilkan langkah serta hasilnya."""
    try:
        data_soal = baca_pertidaksamaan(teks_soal)
        hp, langkah_penyelesaian = selesaikan_soal(data_soal)
    except ValueError as kesalahan:
        print(f"\n[Soal tidak dapat diproses] {kesalahan}\n")
        return False

    print("\n" + "=" * 60 + f"\nSoal yang dimasukkan: {data_soal.teks_soal}\nLangkah-langkah penyelesaian:")
    for nama_sisi in langkah_penyelesaian:
        print(f"  {nama_sisi}")
    print(f"\nHimpunan Penyelesaian (HP): {format_himpunan_penyelesaian(hp)}\nGaris bilangan (ringkasan teks di terminal):")
    print(buat_garis_bilangan_teks(hp) + "\n" + "=" * 60 + "\n")

    if lokasi_simpan:
        gambar = buat_grafik_dan_garis_bilangan(data_soal, hp)
        gambar.savefig(lokasi_simpan, dpi=140, bbox_inches="tight")
        plt.close(gambar)
        print(f"[✓] Grafik berhasil disimpan di: {lokasi_simpan}\n")
    if tampilkan_grafik:
        gambar = buat_grafik_dan_garis_bilangan(data_soal, hp)
        plt.show()
        plt.close(gambar)
    return True


def jalankan_uji_mandiri() -> bool:
    """Menguji program dengan enam contoh soal wajib."""
    print("\n=== PENGUJIAN ENAM CONTOH SOAL WAJIB ===")
    semua_sesuai = True
    for soal_langsung, hasil_yang_diharapkan in CONTOH_UJI_WAJIB:
        hp, _ = selesaikan_soal(baca_pertidaksamaan(soal_langsung))
        hasil_diperoleh = format_himpunan_penyelesaian(hp)
        sesuai = hasil_diperoleh == hasil_yang_diharapkan
        semua_sesuai &= sesuai
        print(f"  [{'LULUS' if sesuai else 'GAGAL'}] {soal_langsung:16s} -> {hasil_diperoleh} (harapan: {hasil_yang_diharapkan})")
    print()
    return semua_sesuai


def program_utama(daftar_argumen: Optional[list[str]] = None) -> int:
    """Menampilkan menu dan menerima input atau perintah dari pengguna."""
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    pengurai_argumen = argparse.ArgumentParser(description="Intervly: aplikasi pertidaksamaan linear dan nilai mutlak.")
    pengurai_argumen.add_argument("soal_langsung", nargs="?", help="Soal pertidaksamaan yang ingin dihitung langsung.")
    pengurai_argumen.add_argument("--no-plot", dest="nonaktifkan_grafik", action="store_true", help="Jangan tampilkan jendela grafik secara otomatis.")
    pengurai_argumen.add_argument("--save", dest="lokasi_simpan", help="Simpan grafik dan garis bilangan ke berkas PNG.")
    pengurai_argumen.add_argument("--uji", dest="jalankan_pengujian", action="store_true", help="Jalankan pengujian enam contoh soal wajib.")
    argumen = pengurai_argumen.parse_args(daftar_argumen)

    if argumen.jalankan_pengujian:
        return 0 if jalankan_uji_mandiri() else 1
    if argumen.soal_langsung:
        return 0 if proses_dan_tampilkan_hasil(argumen.soal_langsung, tampilkan_grafik=not argumen.nonaktifkan_grafik, lokasi_simpan=argumen.lokasi_simpan) else 1

    grafik_otomatis, soal_terakhir = not argumen.nonaktifkan_grafik, None
    print("=" * 60)
    print("  INTERVLY (Versi Sederhana) — Linear & Harga Mutlak")
    print("  Contoh soal: 3x - 2 >= 4 | |x - 2| < 3 | |2x + 1| >= 5")
    print("  Batasan: Tidak menerima input kuadrat, akar, atau pecahan.")
    print("  Perintah: contoh | uji | grafik on | grafik off | simpan [nama_file] | keluar")
    print("=" * 60)

    while True:
        try:
            perintah = input("intervly> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSampai jumpa!")
            break
        if not perintah:
            continue
        perintah_huruf_kecil = perintah.lower().lstrip(":")
        if perintah_huruf_kecil in ("keluar", "exit", "quit", "q"):
            print("Sampai jumpa!")
            break
        if perintah_huruf_kecil == "uji":
            jalankan_uji_mandiri()
        elif perintah_huruf_kecil == "contoh":
            for indeks, (soal_contoh, hasil_yang_diharapkan) in enumerate(CONTOH_UJI_WAJIB, 1):
                print(f"  [{indeks}] {soal_contoh:16s} (HP: {hasil_yang_diharapkan})")
        elif perintah_huruf_kecil in ("grafik on", "grafik off"):
            grafik_otomatis = perintah_huruf_kecil.endswith("on")
            print(f"Tampilan grafik otomatis {'diaktifkan' if grafik_otomatis else 'dimatikan'}.")
        elif perintah_huruf_kecil.startswith("simpan"):
            if not soal_terakhir:
                print("Belum ada soal yang dihitung. Masukkan soal terlebih dahulu.")
            else:
                nama_berkas = perintah.split(maxsplit=1)[1].strip() if len(perintah.split(maxsplit=1)) == 2 else "hasil_intervly.png"
                proses_dan_tampilkan_hasil(soal_terakhir, tampilkan_grafik=False, lokasi_simpan=nama_berkas)
        elif proses_dan_tampilkan_hasil(perintah, tampilkan_grafik=grafik_otomatis):
            soal_terakhir = perintah
    return 0


if __name__ == "__main__":
    sys.exit(program_utama())