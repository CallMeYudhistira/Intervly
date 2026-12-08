"""Intervly — program utama CLI. Jalankan dengan: python main.py"""

import matplotlib.pyplot as plt

from format_teks import ubah_himpunan_ke_teks
from pembaca_soal import baca_soal_pertidaksamaan
from penyelesaian import hitung_soal_pertidaksamaan
from visualisasi import buat_grafik_dan_garis_bilangan


def jalankan_program() -> None:
    print("=" * 58)
    print("  INTERVLY — Pertidaksamaan Linear & Harga Mutlak")
    print("  Contoh : 3x - 2 >= 4 | |x - 2| < 3 | |2x + 1| >= 5")
    print("  Ketik 'keluar' untuk mengakhiri program.")
    print("=" * 58)

    while True:
        perintah = input("intervly> ").strip()
        if not perintah:
            continue
        if perintah.lower() in ("keluar", "exit", "quit", "q"):
            print("Sampai jumpa!")
            break

        try:
            data_soal = baca_soal_pertidaksamaan(perintah)
        except ValueError as galat:
            print(f"Input tidak valid: {galat}\n")
            continue
        himpunan, daftar_langkah = hitung_soal_pertidaksamaan(data_soal)

        print("\n" + "=" * 58)
        print(f"Soal: {data_soal.teks_awal}\nLangkah Penyelesaian:")
        for baris in daftar_langkah:
            print(f"  {baris}")
        print(f"\nHimpunan Penyelesaian (HP): {ubah_himpunan_ke_teks(himpunan)}")
        print("=" * 58 + "\n")

        gambar = buat_grafik_dan_garis_bilangan(data_soal, himpunan)
        plt.show()
        plt.close(gambar)


if __name__ == "__main__":
    jalankan_program()
