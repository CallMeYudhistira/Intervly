# Dokumen Manual Aplikasi Intervly

**Mata Kuliah:** Matematika Dasar (RL118) — Quiz 3  
**Studi Kasus:** Kasus B — Pertidaksamaan dan Harga Mutlak (Sistem Bilangan Real dan Harga Mutlak)  
**Nama Aplikasi:** Intervly (Versi CLI Sederhana Satu File)  
**Berkas Program:** `main.py`  
**Kelompok / Anggota:** *(Isi Nama & NIM anggota kelompok sebelum dikumpulkan)*  

---

## 1. Deskripsi Singkat Aplikasi

**Intervly** adalah aplikasi berbasis Command Line Interface (CLI) berbahasa Python untuk menyelesaikan pertidaksamaan linear satu variabel berbentuk $ax + b \text{ (tanda) } c$ dan pertidaksamaan harga mutlak berbentuk $|ax + b| \text{ (tanda) } c$ pada himpunan bilangan real ($\mathbb{R}$).

Aplikasi menerima input yang dapat diubah-ubah secara bebas oleh pengguna, melakukan perhitungan secara eksak menggunakan bilangan rasional (`fractions.Fraction`), dan menyajikan hasil dalam **tiga bentuk**:
1. **Himpunan Penyelesaian (HP)** dalam notasi interval.
2. **Grafik fungsi** $y = ax + b$ atau $y = |ax + b|$ bersama garis $y = c$ dengan bagian sumbu-$x$ yang memenuhi pertidaksamaan ditandai secara jelas.
3. **Garis bilangan** lengkap dengan **bulatan penuh** ($\le, \ge$), **bulatan kosong** ($<, >$), serta **daerah penyelesaian yang diarsir**.

> **Batasan Versi Sederhana:** Aplikasi ini berfokus pada bentuk linear dan harga mutlak dasar, sehingga secara sengaja menolak masukan berupa kuadrat/pangkat (`^`, `²`, `x*x`), akar (`sqrt`, `√`, `akar`), dan pecahan (`/`).

---

## 2. Cara Menjalankan Aplikasi

### A. Prasyarat & Instalasi Dependensi
Pastikan **Python 3.10+** sudah terpasang di perangkat, lalu pasang pustaka yang tercantum pada `requirements.txt`:

```powershell
pip install -r requirements.txt
```

Isi dependensi utama:
- `matplotlib>=3.8.0` (untuk visualisasi grafik fungsi dan garis bilangan).

### B. Menjalankan Mode Interaktif (CLI)
Jalankan perintah berikut di folder proyek:

```powershell
python main.py
```

Setelah prompt `intervly>` muncul, ketik langsung soal pertidaksamaan (misalnya `2x-7 > 3` atau `|x + 3| <= 5`), lalu tekan **Enter**. Jendela grafik dan garis bilangan Matplotlib akan terbuka (tutup jendela grafik untuk kembali ke prompt).

**Daftar Perintah di Mode Interaktif:**
| Perintah | Fungsi |
| :--- | :--- |
| `<soal pertidaksamaan>` | Menyelesaikan soal dan menampilkan HP, langkah, serta grafik/garis bilangan. |
| `contoh` | Menampilkan daftar contoh soal bawaan beserta HP harapannya. |
| `uji` | Menjalankan pengujian otomatis terhadap kasus uji wajib spesifikasi. |
| `grafik off` / `grafik on` | Mematikan atau mengaktifkan kemunculan jendela grafik Matplotlib otomatis. |
| `simpan <nama_file.png>` | Menyimpan grafik dan garis bilangan dari soal terakhir ke file gambar PNG. |
| `keluar` | Keluar dari aplikasi. |

### C. Menjalankan Langsung dari Terminal (Argumen CLI)
```powershell
# Menyelesaikan satu soal beserta tampilan grafik Matplotlib
python main.py "| x + 4 | < 7"

# Menyelesaikan soal tanpa membuka jendela grafik (hanya teks & garis bilangan CLI)
python main.py "2x-7 > 3" --no-plot

# Menyelesaikan soal dan langsung menyimpan grafik + garis bilangan ke file PNG
python main.py "| x - 1 | > 3" --no-plot --save hasil_grafik.png

# Menjalankan uji otomatis kasus uji wajib spesifikasi
python main.py --uji
```

---

## 3. Daftar Fitur Aplikasi

1. **Input Pertidaksamaan Fleksibel & Validasi Ketat (`parse_inequality`)**
   - Mendukung pertidaksamaan linear dengan tanda `<`, `<=` (`≤`), `>`, `>=` (`≥`), termasuk variabel di kedua ruas (misalnya `3x < 4-x`).
   - Mendukung pertidaksamaan harga mutlak `|ax + b| (tanda) c` (termasuk spasi di dalam tanda mutlak seperti `| x + 4 | < 7` atau posisi terbalik seperti `5 > |x - 1|`).
   - Menolak masukan kuadrat/pangkat, akar, pecahan, maupun tanda persamaan `=` dengan pesan penolakan yang informatif.
2. **Langkah Penyelesaian Runtut (`solve_linear`, `solve_problem`)**
   - Menampilkan tahapan pemindahan konstanta dan pembagian koefisien langkah demi langkah.
   - Secara otomatis **membalik arah tanda pertidaksamaan** apabila kedua ruas dibagi bilangan negatif, disertai keterangan eksplisit.
   - Khusus pertidaksamaan harga mutlak, wajib menampilkan **pemecahan dua kasus**: $+(ax + b)$ dan $-(ax + b)$, lalu menggabungkannya dengan **irisan ($\cap$)** untuk tanda $<, \le$ atau **gabungan ($\cup$)** untuk tanda $>, \ge$.
3. **Penanganan Kasus Khusus (Edge Cases)**
   - Menangani **himpunan kosong ($\emptyset$)**, misalnya `|x + 1| < -2` atau pertidaksamaan konstan salah seperti `0x + 1 > 5`.
   - Menangani **seluruh bilangan real ($\mathbb{R}$ / $(-\infty, \infty)$)**, misalnya `|x + 1| >= -2` atau pertidaksamaan konstan benar seperti `0x + 5 > 2`.
   - Menangani titik tunggal $\{a\}$ (misalnya `|x - 2| <= 0`) serta garis bilangan berlubang (misalnya `|x - 2| > 0`).
4. **Tiga Bentuk Visualisasi & Notasi Hasil (`fmt_hp`, `ascii_line`, `build_figure`)**
   - **Himpunan Penyelesaian (HP):** notasi interval eksak (`(5, ∞)`, `[-8, 2]`, `(-∞, -2) ∪ (4, ∞)`, `∅`, `(-∞, ∞)  (ℝ)`).
   - **Grafik Fungsi (Matplotlib):** menggambar kurva $y = ax + b$ / $y = |ax + b|$ dan garis $y = c$, menandai bagian sumbu-$x$ yang memenuhi pertidaksamaan dengan warna hijau dan titik batas.
   - **Garis Bilangan (Matplotlib + Ringkasan Teks CLI):** memakai **bulatan penuh** (`●`) untuk $\le$ dan $\ge$, **bulatan kosong** (`○`, isian putih `facecolor='white'`) untuk $<$ dan $>$, serta daerah penyelesaian **diarsir** (`///`).

---

## 4. Ringkasan Konsep Matematika yang Digunakan

1. **Pertidaksamaan Linear ($ax + b \text{ (tanda) } c$):**
   - Konstanta dipindahkan ke ruas kanan: $ax \text{ (tanda) } c - b$.
   - Jika $a > 0$, kedua ruas dibagi $a$ dengan tanda pertidaksamaan **tetap**.
   - Jika $a < 0$, kedua ruas dibagi $a$ dengan tanda pertidaksamaan **berbalik arah** ($<$ menjadi $>$, $\le$ menjadi $\ge$, dan sebaliknya).
   - Jika $a = 0$, diperiksa kebenaran pertidaksamaan konstanta $0 \text{ (tanda) } c - b$ (menghasilkan $\mathbb{R}$ jika benar, atau $\emptyset$ jika salah).
2. **Pertidaksamaan Harga Mutlak ($|ax + b| \text{ (tanda) } c$):**
   - Berdasarkan sifat $|u| \ge 0$ untuk semua $u \in \mathbb{R}$, bila $c < 0$ maka $|ax + b| < c$ (atau $\le c$) menghasilkan $\emptyset$, sedangkan $|ax + b| > c$ (atau $\ge c$) menghasilkan $(-\infty, \infty)$ ($\mathbb{R}$).
   - Untuk pemecahan dua kasus ($+(ax + b)$ dan $-(ax + b)$):
     - Tanda $<$ atau $\le$: kedua kasus digabung dengan **irisan ($\cap$)**, karena $|u| < c \iff u < c \text{ dan } -u < c$.
     - Tanda $>$ atau $\ge$: kedua kasus digabung dengan **gabungan ($\cup$)**, karena $|u| > c \iff u > c \text{ atau } -u > c$.

---

## 5. Hasil Pengujian & Perbandingan Perhitungan Manual vs Aplikasi

### A. Pengujian 5 Kasus Uji Utama (dari `Dokumen Uji Coba Quiz 3 Matdas - Sheet1.csv`)

| No | Input Soal | Perhitungan Manual (HP) | Perhitungan Aplikasi (HP) | Garis Bilangan & Keterangan | Status |
| :---: | :--- | :--- | :--- | :--- | :---: |
| **1** | `2x-7 > 3` | `(5, ∞)` | `(5, ∞)` | Bulatan kosong di `5`, arsiran ke kanan | **Sesuai (LULUS)** |
| **2** | `3x < 4-x` | `(-∞, 1)` | `(-∞, 1)` | Bulatan kosong di `1`, arsiran ke kiri | **Sesuai (LULUS)** |
| **3** | `\| x + 4 \| < 7` | `(-11, 3)` | `(-11, 3)` | Bulatan kosong di `-11` dan `3`, arsiran di tengah (irisan) | **Sesuai (LULUS)** |
| **4** | `\| x + 3 \| <= 5` | `[-8, 2]` | `[-8, 2]` | Bulatan penuh di `-8` dan `2`, arsiran di tengah (irisan) | **Sesuai (LULUS)** |
| **5** | `\| x - 1 \| > 3` | `(-∞, -2) ∪ (4, ∞)` | `(-∞, -2) ∪ (4, ∞)` | Bulatan kosong di `-2` dan `4`, arsiran ke kiri & kanan (gabungan) | **Sesuai (LULUS)** |

#### Rincian Perhitungan Manual 5 Soal Uji

1. **Soal 1: `2x - 7 > 3`**
   - Pindahkan konstanta: $2x > 3 + 7 \implies 2x > 10$.
   - Bagi kedua ruas dengan $2 > 0$ (tanda tetap): $x > 5$.
   - **HP:** $(5, \infty)$.

2. **Soal 2: `3x < 4 - x`**
   - Kumpulkan suku $x$ ke ruas kiri: $3x + x < 4 \implies 4x < 4$.
   - Bagi kedua ruas dengan $4 > 0$ (tanda tetap): $x < 1$.
   - **HP:** $(-\infty, 1)$.

3. **Soal 3: `|x + 4| < 7`**
   - Tanda $<$, dua kasus digabung dengan **irisan ($\cap$)**:
     - **Kasus 1** ($+(x + 4)$): $x + 4 < 7 \implies x < 3 \implies \text{HP}_1 = (-\infty, 3)$.
     - **Kasus 2** ($-(x + 4)$): $-(x + 4) < 7 \implies -x - 4 < 7 \implies -x < 11 \implies x > -11 \implies \text{HP}_2 = (-11, \infty)$.
   - Gabung dengan irisan: $(-\infty, 3) \cap (-11, \infty) = (-11, 3)$.
   - **HP:** $(-11, 3)$.

4. **Soal 4: `|x + 3| <= 5`**
   - Tanda $\le$, dua kasus digabung dengan **irisan ($\cap$)**:
     - **Kasus 1** ($+(x + 3)$): $x + 3 \le 5 \implies x \le 2 \implies \text{HP}_1 = (-\infty, 2]$.
     - **Kasus 2** ($-(x + 3)$): $-(x + 3) \le 5 \implies -x - 3 \le 5 \implies -x \le 8 \implies x \ge -8 \implies \text{HP}_2 = [-8, \infty)$.
   - Gabung dengan irisan: $(-\infty, 2] \cap [-8, \infty) = [-8, 2]$.
   - **HP:** $[-8, 2]$.

5. **Soal 5: `|x - 1| > 3`**
   - Tanda $>$, dua kasus digabung dengan **gabungan ($\cup$)**:
     - **Kasus 1** ($+(x - 1)$): $x - 1 > 3 \implies x > 4 \implies \text{HP}_1 = (4, \infty)$.
     - **Kasus 2** ($-(x - 1)$): $-(x - 1) > 3 \implies -x + 1 > 3 \implies -x > 2 \implies x < -2 \implies \text{HP}_2 = (-\infty, -2)$.
   - Gabung dengan gabungan: $(-\infty, -2) \cup (4, \infty)$.
   - **HP:** $(-\infty, -2) \cup (4, \infty)$.

### B. Verifikasi Kasus Uji Wajib Spesifikasi (`python main.py --uji`)

Selain 5 soal utama di atas, aplikasi juga lolos seluruh kasus uji wajib dan kasus khusus dari `specification.md`:

| No | Input Soal | Hasil Manual (HP) | Hasil Aplikasi (HP) | Keterangan | Status |
| :---: | :--- | :--- | :--- | :--- | :---: |
| **1** | `3x - 2 >= 4` | `[2, ∞)` | `[2, ∞)` | Bulatan penuh di $x = 2$ | **LULUS** |
| **2** | `\|x - 2\| < 3` | `(-1, 5)` | `(-1, 5)` | Irisan dua kasus | **LULUS** |
| **3** | `\|2x + 1\| >= 5` | `(-∞, -3] ∪ [2, ∞)` | `(-∞, -3] ∪ [2, ∞)` | Gabungan dua kasus | **LULUS** |
| **4** | `\|x + 1\| < -2` | `∅` | `∅` | Kasus khusus himpunan kosong (harga mutlak $\ge 0$) | **LULUS** |
| **5** | `\|x + 1\| >= -2` | `(-∞, ∞)  (ℝ)` | `(-∞, ∞)  (ℝ)` | Kasus khusus seluruh bilangan real | **LULUS** |
| **6** | `-2x + 4 > 0` | `(-∞, 2)` | `(-∞, 2)` | Pembalikan tanda saat dibagi bilangan negatif ($-2$) | **LULUS** |

---

## 6. Pernyataan Penggunaan Kecerdasan Buatan (AI)

Dalam penyusunan aplikasi dan dokumentasi ini, kelompok kami menggunakan perangkat kecerdasan buatan (AI) sebagai alat bantu dengan rincian berikut:

- **Nama Perangkat AI:** Antigravity (model **Gemini 4 Hydrogen**)
- **Tujuan Penggunaan:**
  1. Membantu merancang struktur dan penulisan kode Python satu file (`main.py`), termasuk parser input linear/harga mutlak serta logika operasi interval eksak (`Fraction`).
  2. Membantu membangun visualisasi grafik fungsi dan garis bilangan menggunakan pustaka `matplotlib` (bulatan penuh, bulatan kosong `facecolor='white'`, dan arsiran daerah penyelesaian).
  3. Membantu menyusun dokumen penjelasan kode (`explanation.md`) serta dokumen manual aplikasi (`MANUAL.md`) beserta verifikasi silang perhitungan manual dengan keluaran aplikasi.

Seluruh anggota kelompok telah memeriksa, memahami alur logika kode serta konsep matematikanya, melakukan pengujian ulang secara mandiri, dan **bertanggung jawab penuh** atas ketepatan konsep matematika, kebenaran hasil perhitungan, serta fungsionalitas aplikasi yang dikumpulkan.
