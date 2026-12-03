# Intervly (Versi Sederhana)

Aplikasi CLI Python satu file (`main.py`) untuk menyelesaikan **pertidaksamaan linear** (`ax + b <op> c`) dan **pertidaksamaan harga mutlak** (`|ax + b| <op> c`) sesuai [specification.md](specification.md).

## Batasan Versi Sederhana

- Mendukung input linear `ax + b (<, <=, >, >=) c` dan harga mutlak `|ax + b| (<, <=, >, >=) c`.
- **Tidak mengizinkan** input kuadrat/pangkat (`^`, `²`), akar (`sqrt`, `√`, `akar`), maupun pecahan (`/`).
- Seluruh logika aplikasi ditulis ringkas dalam satu file: `main.py`.

## Tiga Bentuk Hasil

1. **Himpunan Penyelesaian (HP):** notasi interval (`[2, ∞)`, `(-∞, -3] ∪ [2, ∞)`, `∅`, `(-∞, ∞) (ℝ)`).
2. **Grafik (Matplotlib):** plot `y = ax + b` / `y = |ax + b|` dan `y = c` beserta penandaan sumbu-$x$ yang memenuhi.
3. **Garis Bilangan (Matplotlib + ringkasan CLI):** bulatan penuh untuk `≤` / `≥`, bulatan kosong (`facecolor='white'`) untuk `<` / `>`, serta daerah penyelesaian yang diarsir.

## Cara Menjalankan

```powershell
pip install -r requirements.txt
python main.py
```

Atau jalankan langsung dari terminal:

```powershell
python main.py "|2x + 1| >= 5"
python main.py "-2x + 4 > 0" --no-plot --save hasil.png
python main.py --uji
```
