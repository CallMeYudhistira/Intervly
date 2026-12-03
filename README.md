# Intervly

Aplikasi CLI berbasis Python untuk menyelesaikan **pertidaksamaan linear**, **pertidaksamaan harga mutlak**, serta **pertidaksamaan kompleks** (pecahan rasional, pangkat, akar, nilai mutlak majemuk/bersarang, dan pertidaksamaan berantai) pada himpunan bilangan real ($\mathbb{R}$).

## Fitur Utama

1. **Input Fleksibel di CLI:**
   - **Linear:** `3x - 2 >= 4`, `-2x + 4 > 0`
   - **Harga Mutlak:** `|x - 2| < 3`, `|2x + 1| >= 5`, `|x - 1| + |x + 2| < 5`, `||x - 2| - 3| <= 1`
   - **Pecahan:** `(1/2)x - 3/4 <= (2/3)x + 1`, `(x + 1)/(x - 2) >= 0`, `frac(x + 1, x - 2) >= 0`, `pecahan(1, 2)x`
   - **Pangkat:** `x^2 - 5x + 6 > 0`, `x² - 2 >= 0`, `(x - 1)^3 <= 8`
   - **Akar:** `sqrt(2x - 1) >= x - 2`, `√(x + 2) < 3`, `akar(x - 1, 3) <= 2`, `cbrt(x - 1) >= -2`, `x^(1/3) < 2`
   - **Berantai:** `-3 < 2x + 1 <= 7`, `1 <= |x - 2| < 4`
   - **Mode Panduan (`:panduan`):** Penyusun ekspresi interaktif di CLI untuk memasukkan pecahan, pangkat, akar, dan mutlak tanpa bingung tanda kurung.
2. **Langkah Penyelesaian Runtut:**
   - Penjelasan pembagian bilangan negatif yang membalik arah tanda pertidaksamaan.
   - Pemecahan **dua kasus** secara eksplisit ($+(ax + b)$ dan $-(ax + b)$) untuk pertidaksamaan harga mutlak.
   - Penentuan domain real, titik kritis, dan uji tanda pada pertidaksamaan kompleks.
3. **Tiga Bentuk Hasil:**
   - **Himpunan Penyelesaian (HP):** notasi interval dan notasi pembentuk himpunan (termasuk $\emptyset$ dan $\mathbb{R}$).
   - **Grafik (Matplotlib):** plot fungsi ruas kiri & kanan beserta penandaan jelas pada sumbu-$x$.
   - **Garis Bilangan (Matplotlib + ringkasan CLI):** bulatan penuh (`≤`, `≥`), bulatan kosong (`<`, `>`), serta daerah penyelesaian yang diarsir.

## Struktur Proyek

```text
Intervly/
├── main.py                  # Entry point CLI
├── requirements.txt         # Daftar pustaka Python
├── specification.md         # Spesifikasi modul
├── intervly/
│   ├── __init__.py
│   ├── parser.py            # Parser ekspresi matematika & AST
│   ├── formatter.py         # Pemformat hasil, interval, dan garis bilangan teks
│   ├── solver.py            # Mesin penyelesaian eksak & pembuat langkah
│   ├── visualizer.py        # Grafik fungsi & garis bilangan Matplotlib
│   └── cli.py               # Antarmuka CLI interaktif & mode panduan
└── tests/                   # Suite pengujian otomatis (pytest)
```

## Instalasi & Cara Menjalankan

```powershell
pip install -r requirements.txt
python main.py
```

Atau jalankan satu soal langsung dari terminal:

```powershell
python main.py "|2x + 1| >= 5"
python main.py "(x + 1)/(x - 2) >= 0" --no-plot --save grafik.png
python main.py --self-test
```

## Menjalankan Pengujian

```powershell
pytest -v
```
