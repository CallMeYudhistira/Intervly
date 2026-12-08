# Dokumen Manual Aplikasi Intervly

**Mata Kuliah:** Matematika Dasar (RL118) — Quiz 3  
**Studi Kasus:** Kasus B — Pertidaksamaan dan Harga Mutlak (Sistem Bilangan Real dan Harga Mutlak)  
**Nama Aplikasi:** Intervly (Versi Web Streamlit & CLI)  
**Berkas Program:** `app.py` (Web Streamlit), `main.py` (CLI), dan modul inti (`model.py`, `pembaca_soal.py`, `penyelesaian.py`, `interval.py`, `format_teks.py`, `visualisasi.py`)  
**Kelompok / Anggota:** *(Isi Nama & NIM anggota kelompok sebelum dikumpulkan)*  

---

## 1. Deskripsi Singkat Aplikasi & Struktur Berkas

**Intervly** adalah aplikasi berbasis Python untuk menyelesaikan pertidaksamaan linear satu variabel berbentuk $ax + b \text{ (tanda) } c$ dan pertidaksamaan harga mutlak berbentuk $|ax + b| \text{ (tanda) } c$ pada himpunan bilangan real ($\mathbb{R}$). Aplikasi tersedia dalam dua antarmuka yang memakai mesin perhitungan yang sama: **antarmuka web interaktif (Streamlit)** lewat `app.py` dan **antarmuka terminal (CLI)** lewat `main.py`.

Aplikasi menerima input yang dapat diubah-ubah secara bebas oleh pengguna, melakukan perhitungan secara eksak menggunakan bilangan rasional (`fractions.Fraction`), dan menyajikan hasil dalam **tiga bentuk**:
1. **Himpunan Penyelesaian (HP)** dalam notasi interval.
2. **Grafik fungsi** $y = ax + b$ atau $y = |ax + b|$ bersama garis $y = c$ dengan bagian sumbu-$x$ yang memenuhi pertidaksamaan ditandai secara jelas.
3. **Garis bilangan** lengkap dengan **bulatan penuh** ($\le, \ge$), **bulatan kosong** ($<, >$), serta **daerah penyelesaian yang diarsir**.

> **Batasan Input:** Aplikasi ini berfokus pada bentuk linear dan harga mutlak dasar, sehingga secara sengaja menolak masukan berupa kuadrat/pangkat (`^`, `²`, `x*x`), akar (`sqrt`, `√`, `akar`), dan pecahan (`/`).

### Struktur Berkas Proyek
| Berkas | Peran |
| :--- | :--- |
| `app.py` | Antarmuka web interaktif menggunakan **Streamlit** |
| `main.py` | Antarmuka baris perintah (**CLI**) lewat terminal |
| `model.py` | Definisi tipe data (`DataPertidaksamaan`, `Interval`, `DaftarInterval`) dan konstanta |
| `pembaca_soal.py` | Validasi dan parser input teks menjadi struktur soal (`baca_soal_pertidaksamaan`) |
| `penyelesaian.py` | Perhitungan pertidaksamaan linear & pemecahan 2 kasus harga mutlak (`hitung_soal_pertidaksamaan`) |
| `interval.py` | Operasi irisan (`cari_irisan_interval`), gabungan (`gabungkan_interval`), dan titik batas |
| `format_teks.py` | Pemformatan angka, ekspresi linear, dan notasi HP (`ubah_himpunan_ke_teks`) |
| `visualisasi.py` | Pembuatan grafik fungsi & garis bilangan dengan Matplotlib (`buat_grafik_dan_garis_bilangan`) |

---

## 2. Cara Menjalankan Aplikasi

### A. Prasyarat & Instalasi Dependensi
Pastikan **Python 3.10+** sudah terpasang di perangkat, lalu pasang pustaka yang tercantum pada `requirements.txt`:

```powershell
pip install -r requirements.txt
```

Isi `requirements.txt`:
- `streamlit` (untuk menjalankan antarmuka web di `app.py`).
- `matplotlib` (untuk visualisasi grafik fungsi dan garis bilangan).

### B. Menjalankan Versi Web (Streamlit — `app.py`) *(Direkomendasikan)*
Jalankan perintah berikut di folder proyek:

```powershell
streamlit run app.py
```

1. Browser akan terbuka otomatis menuju aplikasi web **Intervly** (umumnya di alamat lokal `http://localhost:8501`).
2. Masukkan soal pertidaksamaan pada kolom **"Masukkan pertidaksamaan"** (misalnya `2x-7 > 3` atau `|x + 3| <= 5`), lalu tekan **Enter** atau klik tombol **"Selesaikan"**.
3. Halaman web langsung menampilkan **Langkah Penyelesaian**, **Himpunan Penyelesaian (HP)**, serta gambar **Grafik & Garis Bilangan**.
4. Jika input tidak valid, pesan kesalahan (`Input tidak valid: ...`) tampil di kotak peringatan merah.

### C. Menjalankan Versi Terminal (CLI — `main.py`)
Jalankan perintah berikut di folder proyek:

```powershell
python main.py
```

Setelah prompt `intervly>` muncul:
1. Ketik langsung soal pertidaksamaan, lalu tekan **Enter**.
2. Aplikasi mencetak langkah penyelesaian dan Himpunan Penyelesaian (HP) di terminal, lalu **otomatis membuka jendela grafik dan garis bilangan Matplotlib**.
3. Tutup jendela grafik Matplotlib untuk kembali ke prompt `intervly>` dan memasukkan soal berikutnya.

**Perintah yang Tersedia di CLI:**
| Perintah | Fungsi |
| :--- | :--- |
| `<soal pertidaksamaan>` | Menyelesaikan soal, menampilkan langkah & HP, serta otomatis menampilkan grafik dan garis bilangan. |
| `keluar` *(atau `exit`, `quit`, `q`)* | Keluar dari aplikasi CLI. |

---

## 3. Daftar Fitur Aplikasi

1. **Dua Antarmuka Berbagi Mesin Inti (`app.py` dan `main.py`)**
   - Pengguna dapat memilih tampilan web modern berbasis Streamlit (`app.py`) maupun terminal CLI (`main.py`) dengan hasil perhitungan dan grafik yang identik.
2. **Input Pertidaksamaan & Validasi Bentuk (`pembaca_soal.py`: `baca_soal_pertidaksamaan`, `baca_bentuk_linear`)**
   - Mendukung pertidaksamaan linear dengan tanda `<`, `<=` (`≤`), `>`, `>=` (`≥`), termasuk variabel di kedua ruas (misalnya `3x < 4-x`).
   - Mendukung pertidaksamaan harga mutlak `|ax + b| (tanda) c` (termasuk spasi di dalam tanda mutlak seperti `| x + 4 | < 7` atau posisi terbalik seperti `5 > |x - 1|`).
   - Menolak masukan kuadrat/pangkat, akar, pecahan, tanda kurung, maupun tanda persamaan `=` dengan pesan penolakan yang jelas.
3. **Langkah Penyelesaian Runtut (`penyelesaian.py`: `hitung_pertidaksamaan_linear`, `hitung_soal_pertidaksamaan`)**
   - Menampilkan tahapan pemindahan konstanta dan pembagian koefisien langkah demi langkah.
   - Secara otomatis **membalik arah tanda pertidaksamaan** apabila kedua ruas dibagi bilangan negatif, disertai keterangan eksplisit.
   - Khusus pertidaksamaan harga mutlak, wajib menampilkan **pemecahan dua kasus**: $+(ax + b)$ dan $-(ax + b)$, lalu menggabungkannya dengan **irisan ($\cap$)** (`cari_irisan_interval`) untuk tanda $<, \le$ atau **gabungan ($\cup$)** (`gabungkan_interval`) untuk tanda $>, \ge$.
4. **Penanganan Kasus Khusus (Edge Cases)**
   - Menangani **himpunan kosong ($\emptyset$)** (`HIMPUNAN_KOSONG`), misalnya `|x + 1| < -2` atau pertidaksamaan konstan salah seperti `0x + 1 > 5`.
   - Menangani **seluruh bilangan real ($\mathbb{R}$ / $(-\infty, \infty)$)** (`SEMUA_BILANGAN_REAL`), misalnya `|x + 1| >= -2` atau pertidaksamaan konstan benar seperti `0x + 5 > 2`.
   - Menangani titik tunggal $\{a\}$ (misalnya `|x - 2| <= 0`) serta interval berlubang (misalnya `|x - 2| > 0`).
5. **Tiga Bentuk Visualisasi & Notasi Hasil (`format_teks.py`, `visualisasi.py`)**
   - **Himpunan Penyelesaian (HP):** notasi interval eksak (`ubah_himpunan_ke_teks`), seperti `(5, ∞)`, `[-8, 2]`, `(-∞, -2) ∪ (4, ∞)`, `∅`, dan `(-∞, ∞)  (ℝ)`.
   - **Grafik Fungsi (Matplotlib — `buat_grafik_dan_garis_bilangan`):** menggambar kurva $y = ax + b$ atau $y = |ax + b|$ bersama garis $y = c$, dengan bagian sumbu-$x$ yang memenuhi pertidaksamaan ditandai secara jelas.
   - **Garis Bilangan (Matplotlib):** memakai **bulatan penuh** untuk $\le$ dan $\ge$, **bulatan kosong** (isian putih `facecolor='white'` dengan `edgecolor` berwarna) untuk $<$ dan $>$, serta daerah penyelesaian **diarsir** (`///`).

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

### B. Verifikasi Kasus Uji Wajib Spesifikasi (`specification.md`)

Selain 5 soal utama di atas, aplikasi (baik versi web Streamlit `app.py` maupun CLI `main.py`) juga diuji untuk seluruh kasus uji wajib dan kasus khusus dari `specification.md`:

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
  1. Membantu merancang dan merapikan struktur modul aplikasi Python (`model.py`, `pembaca_soal.py`, `penyelesaian.py`, `interval.py`, `format_teks.py`, `visualisasi.py`), antarmuka CLI (`main.py`), dan antarmuka web Streamlit (`app.py`).
  2. Membantu membangun visualisasi grafik fungsi dan garis bilangan menggunakan pustaka `matplotlib` (bulatan penuh, bulatan kosong `facecolor='white'`, dan arsiran daerah penyelesaian).
  3. Membantu menyusun serta memperbarui dokumen manual aplikasi (`MANUAL.md`) beserta verifikasi silang perhitungan manual dengan keluaran aplikasi.

Seluruh anggota kelompok telah memeriksa, memahami alur logika kode serta konsep matematikanya, melakukan pengujian ulang secara mandiri, dan **bertanggung jawab penuh** atas ketepatan konsep matematika, kebenaran hasil perhitungan, serta fungsionalitas aplikasi yang dikumpulkan.