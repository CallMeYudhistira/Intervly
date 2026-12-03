# Script Video Demo Aplikasi Intervly (Tim 3 Orang)

**Mata Kuliah:** Matematika Dasar (RL118) — Quiz 3  
**Studi Kasus:** Kasus B — Pertidaksamaan dan Harga Mutlak  
**Target Durasi:** ±5 menit 30 detik *(batas maksimal ketentuan: 7 menit)*  
**Berkas Acuan:** `main.py`, `MANUAL.md`, `Dokumen Uji Coba Quiz 3 Matdas - Sheet1.csv`

---

## 1. Pembagian Peran & Ringkasan Konsep Tiap Anggota

Agar sesuai dengan ketentuan (*setiap anggota menjelaskan satu konsep matematika, alur perhitungan, serta kontribusinya*), pembagian tugas tim adalah sebagai berikut:

| Anggota | Kontribusi di Aplikasi | Konsep Matematika & Alur yang Dijelaskan | Soal yang Didemokan |
| :--- | :--- | :--- | :--- |
| **Anggota 1** *(Isi Nama)* | Input CLI, parser & validasi input (`parse_inequality`, `_validate_allowed`) | **Pertidaksamaan Linear** ($ax + b \text{ (tanda) } c$), aturan pindah ruas, dan **pembalikan tanda** saat dibagi bilangan negatif | `2x-7 > 3`, `3x < 4-x`, `-2x + 4 > 0`, serta uji tolak `x^2 > 4` |
| **Anggota 2** *(Isi Nama)* | Pemecahan kasus harga mutlak & visualisasi Matplotlib (`solve_problem`, `build_figure`) | **Pertidaksamaan Harga Mutlak** ($|ax + b| \text{ (tanda) } c$), pemecahan **dua kasus** ($+(ax+b)$ dan $-(ax+b)$), **irisan ($\cap$)** vs **gabungan ($\cup$)**, serta aturan bulatan penuh/kosong | `| x + 4 | < 7`, `| x + 3 | <= 5`, `| x - 1 | > 3` |
| **Anggota 3** *(Isi Nama)* | Logika interval eksak (`Fraction`, `intersect_sets`, `normalize_set`) & pengujian (`run_self_test`) | **Kasus Khusus Harga Mutlak** ($\emptyset$ dan $\mathbb{R}$) dari sifat $|u| \ge 0$, alur perhitungan eksak, dan verifikasi kasus uji wajib | `|x + 1| < -2`, `|x + 1| >= -2`, serta perintah `uji` |

---

## 2. Persiapan Sebelum Rekaman & Cheat Sheet Ketikan

1. Buka folder proyek `Intervly` di terminal (VS Code Terminal / PowerShell) dengan ukuran font besar agar teks mudah dibaca di video.
2. Pastikan sudah terinstal `matplotlib` (`pip install -r requirements.txt`).
3. Mulai aplikasi dengan `python main.py`. *(Catatan: setiap kali jendela grafik Matplotlib muncul, arahkan kursor untuk menunjukkan 3 bagian hasil, lalu tutup jendela `X` agar terminal lanjut menerima input berikutnya).*
4. **Daftar input siap ketik/copy-paste saat rekaman:**
   - `2x-7 > 3`
   - `3x < 4-x`
   - `-2x + 4 > 0`
   - `x^2 > 4`
   - `| x + 4 | < 7`
   - `| x + 3 | <= 5`
   - `| x - 1 | > 3`
   - `|x + 1| < -2`
   - `|x + 1| >= -2`
   - `uji`
   - `keluar`

---

## 3. Timeline Durasi Video (±5 Menit 30 Detik)

| Waktu | Pembicara | Segmen |
| :---: | :--- | :--- |
| `00:00 – 00:40` | Anggota 1 | Pembukaan, perkenalan tim, tujuan aplikasi, dan menjalankan `python main.py` |
| `00:40 – 02:05` | Anggota 1 | Penjelasan konsep linear + demo `2x-7 > 3`, `3x < 4-x`, `-2x + 4 > 0`, dan validasi input |
| `02:05 – 04:00` | Anggota 2 | Penjelasan rumus 2 kasus mutlak + demo `| x + 4 | < 7`, `| x + 3 | <= 5`, `| x - 1 | > 3` dan visualisasi 3 bentuk hasil |
| `04:00 – 05:15` | Anggota 3 | Penjelasan kasus khusus ($\emptyset$ & $\mathbb{R}$), alur `Fraction`/interval, serta demo `uji` |
| `05:15 – 05:35` | Anggota 3 / Semua | Ringkasan dan penutup |

---

## 4. Naskah Lengkap Video Demo

### Bagian 1 — Pembukaan & Pertidaksamaan Linear (`00:00 – 02:05`) — **Anggota 1**

**[LAYAR]** *Tampilkan layar terminal di folder `Intervly` (atau tampilan awal slide pembuka berisi nama tim lalu berpindah ke terminal).*

> **Anggota 1:**  
> "Halo semuanya, selamat pagi/siang/malam. Kami dari kelompok *(sebutkan nomor/nama kelompok)* yang beranggotakan saya *(Nama Anggota 1)*, lalu *(Nama Anggota 2)*, dan *(Nama Anggota 3)*.  
> Pada Quiz 3 Matematika Dasar ini, kami mengambil **Studi Kasus B: Pertidaksamaan dan Harga Mutlak** dan membangun aplikasi CLI Python bernama **Intervly**.  
> Aplikasi ini dibuat untuk menyelesaikan pertidaksamaan linear $ax + b \text{ (tanda) } c$ dan harga mutlak $|ax + b| \text{ (tanda) } c$, lalu langsung menampilkan hasilnya dalam **tiga bentuk**: himpunan penyelesaian (HP), grafik fungsi, dan garis bilangan."

**[LAYAR]** *Anggota 1 menjalankan perintah di terminal:*
```powershell
python main.py
```
*Banner `INTERVLY (Versi Sederhana) — Linear & Harga Mutlak` tampil di layar.*

> **Anggota 1:**  
> "Untuk kontribusi saya di aplikasi, saya menangani bagian input CLI, parser ekspresi, serta konsep **pertidaksamaan linear**.  
> Secara konsep matematika, pertidaksamaan linear bentuk $ax + b \text{ (tanda) } c$ diselesaikan dengan memindahkan konstanta $b$ ke ruas kanan menjadi $ax \text{ (tanda) } c - b$, lalu membagi kedua ruas dengan koefisien $a$.  
> Poin pentingnya ada dua: jika $a$ **positif**, arah tanda pertidaksamaan tetap; tetapi jika $a$ **negatif**, arah tanda pertidaksamaan wajib **berbalik arah**."

**[LAYAR]** *Ketik soal pertama dari CSV:*
```text
2x-7 > 3
```
*Tekan Enter. Tunjukkan output langkah & HP di terminal, lalu arahkan kursor ke jendela grafik Matplotlib yang muncul, kemudian tutup jendela grafik.*

> **Anggota 1:**  
> "Kita coba soal uji pertama dari dokumen pengujian kami: `2x - 7 > 3`.  
> Bisa dilihat aplikasi langsung menampilkan langkahnya: $-7$ pindah ke kanan menjadi $2x > 10$, dibagi $2$ karena positif tandanya tetap, sehingga diperoleh **HP = $(5, \infty)$**.  
> Pada grafik, kurva biru $y = 2x - 7$ berada di atas garis merah $y = 3$ untuk $x > 5$. Dan pada garis bilangan di bawah, titik $5$ memakai **bulatan kosong** karena tandanya `>` dan daerah ke kanan diarsir."

**[LAYAR]** *Ketik soal kedua dari CSV untuk membuktikan input bebas diubah (termasuk variabel di dua ruas):*
```text
3x < 4-x
```
*Tekan Enter, perlihatkan HP `(-∞, 1)` dan tutup grafik.*

> **Anggota 1:**  
> "Aplikasi ini tidak menampilkan jawaban statis—input bisa diubah bebas. Misalnya soal kedua: `3x < 4 - x` dengan variabel $x$ di kedua ruas. Parser otomatis menyederhanakannya menjadi $4x < 4$, lalu menghasilkan **HP = $(-\infty, 1)$** dengan bulatan kosong di $1$ dan arsiran ke kiri."

**[LAYAR]** *Ketik soal pembalikan tanda negatif:*
```text
-2x + 4 > 0
```
*Tekan Enter, sorot baris langkah pembagian `-2` di terminal, tutup grafik.*

> **Anggota 1:**  
> "Sekarang kita uji kasus pembalikan tanda: `-2x + 4 > 0`. Saat `-2x > -4` dibagi $-2$, aplikasi mendeteksi pembagi negatif sehingga tanda berbalik dari `>` menjadi `<`, dan menghasilkan **HP = $(-\infty, 2)$**."

**[LAYAR]** *Ketik input terlarang untuk menunjukkan validasi:*
```text
x^2 > 4
```

> **Anggota 1:**  
> "Sesuai batasan versi sederhana kami yang fokus pada linear dan harga mutlak, jika pengguna memasukkan kuadrat, akar, atau pecahan—misalnya `x^2 > 4`—aplikasi langsung menolaknya dengan pesan yang jelas.  
> Selanjutnya bagian harga mutlak akan dijelaskan oleh *(Nama Anggota 2)*."

---

### Bagian 2 — Pertidaksamaan Harga Mutlak & 3 Bentuk Visualisasi (`02:05 – 04:00`) — **Anggota 2**

> **Anggota 2:**  
> "Terima kasih *(Nama Anggota 1)*. Saya *(Nama Anggota 2)*, dan di proyek ini saya berfokus pada logika pemecahan **pertidaksamaan harga mutlak** serta **visualisasi 3 bentuk hasil** menggunakan Matplotlib.  
> Secara rumus matematika, harga mutlak $|ax + b|$ selalu punya dua cabang definisi, yaitu $+(ax + b)$ dan $-(ax + b)$.  
> Saat menyelesaikan $|ax + b| \text{ (tanda) } c$:
> - Jika tandanya `$<$` atau `$<=$`, kedua kasus digabung dengan **irisan ($\cap$)**, karena jaraknya harus kurang dari $c$ sekaligus di sisi positif maupun negatif.
> - Jika tandanya `$>$` atau `$>=$`, kedua kasus digabung dengan **gabungan ($\cup$)**."

**[LAYAR]** *Ketik soal ketiga dari CSV:*
```text
| x + 4 | < 7
```
*Tekan Enter. Sorot output terminal bagian `[Kasus 1]` dan `[Kasus 2]`, lalu arahkan kursor ke jendela Matplotlib.*

> **Anggota 2:**  
> "Kita uji soal ke-3 dari dokumen CSV: `| x + 4 | < 7`.  
> Di terminal terlihat aplikasi wajib memecah dua kasus: Kasus 1 mengambil `+(x + 4) < 7` menghasilkan $(-\infty, 3)$, dan Kasus 2 mengambil `-(x + 4) < 7` yang setelah dibagi $-1$ berbalik arah menjadi `x > -11` atau $(-11, \infty)$.  
> Karena tandanya `<`, keduanya diiriskan sehingga **HP = $(-11, 3)$**.  
> Pada jendela Matplotlib, tiga bentuk hasil tampil sekaligus: HP pada judul, grafik huruf V $y = |x + 4|$ di bawah garis $y = 7$ pada sumbu-$x$ yang ditandai hijau, dan garis bilangan dengan **bulatan kosong** berisian putih di $-11$ dan $3$ serta arsiran di antara keduanya."

**[LAYAR]** *Tutup grafik, lalu ketik soal keempat dari CSV:*
```text
| x + 3 | <= 5
```
*Tekan Enter, perlihatkan output & grafik sebentar, lalu tutup grafik.*

> **Anggota 2:**  
> "Lanjut soal ke-4: `| x + 3 | <= 5`.  
> Alurnya sama menggunakan irisan dua kasus sehingga menghasilkan **HP = $[-8, 2]$**. Bedanya, karena tandanya `<=`, pada garis bilangan titik batas $-8$ dan $2$ digambar dengan **bulatan penuh**."

**[LAYAR]** *Ketik soal kelima dari CSV:*
```text
| x - 1 | > 3
```
*Tekan Enter, tunjukkan terminal & jendela grafik Matplotlib.*

> **Anggota 2:**  
> "Kemudian soal ke-5 dari CSV: `| x - 1 | > 3`.  
> Karena tandanya `>`, Kasus 1 memberi $(4, \infty)$ dan Kasus 2 memberi $(-\infty, -2)$, lalu digabung dengan **gabungan ($\cup$)** sehingga **HP = $(-\infty, -2) \cup (4, \infty)$**. Di garis bilangan terlihat bulatan kosong di $-2$ dan $4$ dengan arsiran mengarah ke kiri dan ke kanan.  
> Selanjutnya bagian kasus khusus dan alur perhitungan eksak akan dijelaskan oleh *(Nama Anggota 3)*."

---

### Bagian 3 — Kasus Khusus, Alur Perhitungan, Uji Otomatis & Penutup (`04:00 – 05:35`) — **Anggota 3**

> **Anggota 3:**  
> "Terima kasih *(Nama Anggota 2)*. Saya *(Nama Anggota 3)*, dan bagian saya mencakup **penanganan kasus khusus**, operasi himpunan interval di balik perhitungan, serta pengujian otomatis aplikasi.  
> Secara konsep, nilai harga mutlak $|ax + b|$ tidak pernah negatif—nilainya selalu $\ge 0$. Dari sifat ini muncul dua kasus khusus saat ruas kanan bernilai negatif:"

**[LAYAR]** *Ketik kasus khusus pertama:*
```text
|x + 1| < -2
```
*Tekan Enter, tunjukkan output `HP = ∅` dan grafik di mana V tidak menyentuh `y = -2`, lalu tutup grafik.*

> **Anggota 3:**  
> "Pertama, `|x + 1| < -2`. Karena nilai mutlak tidak pernah negatif, mustahil kurang dari $-2$. Aplikasi mendeteksi kondisi ini, tetap memverifikasi dua kasusnya, dan menyimpulkan **HP = $\emptyset$ (himpunan kosong)**. Di grafik juga tampak jelas kurva $y = |x + 1|$ selalu berada di atas garis $y = -2$, dan garis bilangan tidak memiliki arsiran."

**[LAYAR]** *Ketik kasus khusus kedua:*
```text
|x + 1| >= -2
```
*Tekan Enter, tunjukkan output `HP = (-∞, ∞)  (ℝ)` dan seluruh garis bilangan diarsir, lalu tutup grafik.*

> **Anggota 3:**  
> "Sebaliknya, untuk `|x + 1| >= -2`, karena $|x + 1| \ge 0$ pasti selalu $\ge -2$, pertidaksamaan bernilai benar untuk semua bilangan real, sehingga **HP = $(-\infty, \infty)$ atau $\mathbb{R}$**, dan seluruh garis bilangan diarsir penuh.  
> Untuk alur perhitungannya di kode `main.py`, seluruh angka batas dihitung menggunakan tipe `Fraction` agar pembagian seperti `5/2` tetap eksak tanpa pembulatan desimal, lalu hasilnya digabung atau diiriskan oleh fungsi `intersect_sets` dan `normalize_set`."

**[LAYAR]** *Ketik perintah pengujian otomatis di prompt `intervly>`, lalu keluar:*
```text
uji
keluar
```
*Pastikan semua 6 baris `[LULUS]` terlihat jelas di layar terminal.*

> **Anggota 3:**  
> "Terakhir, kita jalankan perintah `uji` untuk memverifikasi seluruh kasus uji wajib dari spesifikasi aplikasi—dan seluruhnya berstatus **LULUS**.  
> Demikian demonstrasi aplikasi **Intervly** dari kelompok kami. Terima kasih atas perhatiannya!"

---

## 5. Checklist Cepat Sebelum Upload Video

- [ ] Durasi total rekaman **di bawah 7 menit**.
- [ ] Ketiga anggota berbicara dengan jelas dan masing-masing menjelaskan **1 konsep matematika + alur/kontribusinya**.
- [ ] Aplikasi terlihat berjalan **live** menerima input yang berubah-ubah (termasuk semua 5 soal dari `Dokumen Uji Coba Quiz 3 Matdas - Sheet1.csv`).
- [ ] Ketiga bentuk hasil (**HP**, **Grafik**, dan **Garis Bilangan** dengan bulatan penuh/kosong + arsiran) terlihat jelas di layar.
- [ ] Kasus khusus ($\emptyset$, $\mathbb{R}$, dan pembalikan tanda negatif) ikut didemokan.
