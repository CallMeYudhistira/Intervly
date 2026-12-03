# Kasus B: Pertidaksamaan dan Harga Mutlak

- **Materi:** Sistem bilangan real dan harga mutlak

## Deskripsi Aplikasi
Aplikasi ini bertujuan untuk menyelesaikan pertidaksamaan linear dan pertidaksamaan harga mutlak. Hasil penyelesaian ditampilkan dalam tiga bentuk visualisasi dan notasi, yaitu **himpunan penyelesaian (HP)**, **grafik**, dan **garis bilangan**.

---

## Fitur Wajib
1. **Input Pertidaksamaan:** Mendukung input pertidaksamaan linear $ax + b \text{ (tanda } <, \le, >, \text{ atau } \ge\text{) } c$, serta pertidaksamaan harga mutlak $|ax + b| \text{ (tanda) } c$.
2. **Langkah Penyelesaian:** Menampilkan tahapan perhitungan secara runtut. Khusus untuk pertidaksamaan harga mutlak, wajib menampilkan pemecahan dua kasus: $ax + b$ dan $-(ax + b)$.
3. **Tiga Bentuk Hasil:** Menampilkan output dalam tiga format sesuai rincian tabel di bawah.
4. **Penanganan Kasus Khusus (Edge Cases):** Mampu menangani dan menampilkan hasil untuk kasus **himpunan kosong** ($\emptyset$) maupun **seluruh bilangan real** ($\mathbb{R}$ atau $(-\infty, \infty)$).

---

## Tiga Bentuk Hasil

| Bentuk | Isi yang Ditampilkan |
| :--- | :--- |
| **Himpunan penyelesaian (HP)** | Notasi interval atau himpunan, misalnya $[2, \infty)$, $(-\infty, -3] \cup [2, \infty)$, atau $\emptyset$. |
| **Grafik** | Plot garis $y = |ax + b|$ (atau fungsi linear) dan garis $y = c$, dengan bagian pada sumbu-$x$ yang memenuhi pertidaksamaan ditandai secara jelas. |
| **Garis bilangan** | Menggunakan **bulatan penuh** untuk tanda $\le$ dan $\ge$, serta **bulatan kosong** untuk tanda $<$ dan $>$. Daerah penyelesaian wajib diarsir. |

---

## Contoh Input dan Hasil

| Input | Himpunan Penyelesaian (HP) | Keterangan |
| :--- | :--- | :--- |
| $3x - 2 \ge 4$ | $[2, \infty)$ | Bulatan penuh di $x = 2$ |
| $|x - 2| < 3$ | $(-1, 5)$ | Dua kasus digabung dengan irisan |
| $|2x + 1| \ge 5$ | $(-\infty, -3] \cup [2, \infty)$ | Dua kasus digabung dengan gabungan |
| $|x + 1| < -2$ | $\emptyset$ | Harga mutlak tidak pernah negatif |

---

## Kasus Uji Wajib (Test Cases)
Pastikan aplikasi lolos pengujian berikut:
- $|x + 1| < -2$ menghasilkan $\emptyset$, sedangkan $|x + 1| \ge -2$ menghasilkan seluruh bilangan real.
- $-2x + 4 > 0$ menghasilkan $(-\infty, 2)$ (memastikan tanda pertidaksamaan berbalik arah saat dibagi bilangan negatif).

---

## Catatan Teknis & Tips Implementasi
- Lakukan validasi perhitungan secara manual terlebih dahulu sebelum dan sesudah menulis kode untuk memastikan akurasi logika matematika.
- Untuk visualisasi grafik dan garis bilangan, gunakan library `matplotlib`:
  - Gunakan `ax.plot` untuk menggambar garis fungsi dan garis bilangan.
  - Gunakan `ax.scatter` untuk menggambar titik batas (bulatan).
  - Untuk **bulatan kosong**, atur warna isiannya menjadi putih (`facecolor='white'`) dengan garis tepi berwarna (`edgecolor`).