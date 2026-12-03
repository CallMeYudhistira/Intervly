# Penjelasan Lengkap Kode `main.py` — Intervly (Versi Sederhana)

Dokumen ini menjelaskan cara kerja seluruh kode di [main.py](file:///c:/Users/yushi/Desktop/KULIAH/MATEMATIKA%20DASAR/Intervly/main.py) baris demi baris agar kamu dan teman-teman bisa memahami arsitektur, logika matematika, serta implementasi visualisasinya secara menyeluruh.

---

## 1. Gambaran Umum & Alur Kerja Program

Program berjalan dalam satu file ([main.py](file:///c:/Users/yushi/Desktop/KULIAH/MATEMATIKA%20DASAR/Intervly/main.py), 503 baris) dan dibagi menjadi 6 bagian logis yang saling terhubung:

```mermaid
flowchart LR
    A["Input User (CLI)<br/>main() / run_solve()"] --> B["Validasi & Parser<br/>parse_inequality()"]
    B -->|"Linear / Mutlak valid"| C["Mesin Penyelesai<br/>solve_problem()"]
    B -->|"Kuadrat / Akar / Pecahan"| E["Tolak dengan pesan jelas<br/>(ValueError)"]
    C --> D1["1. Himpunan Penyelesaian (HP)<br/>fmt_hp() & ascii_line()"]
    C --> D2["2. Grafik Fungsi<br/>build_figure() -> ax_g"]
    C --> D3["3. Garis Bilangan<br/>build_figure() -> ax_l"]
```

Setiap satu soal pertidaksamaan melewati alur:
1. **Input & Validasi (`parse_inequality`)**: memeriksa apakah input bebas dari kuadrat/pangkat, akar, dan pecahan, lalu memecahnya menjadi objek `Problem`.
2. **Penyelesaian Matematis (`solve_problem`)**: menghitung himpunan interval solusi secara eksak sekaligus mencatat langkah-langkah perhitungan.
3. **Output Tiga Bentuk (`run_solve` & `build_figure`)**: menampilkan HP + ringkasan garis bilangan di terminal, lalu menggambar Grafik dan Garis Bilangan menggunakan `matplotlib`.

---

## 2. Penjelasan Detail Tiap Bagian Kode

### Bagian 0: Import, Tipe Data, Konstanta, dan `Problem` (Baris 11–50)

- **Pustaka yang dipakai:**
  - `fractions.Fraction`: dipakai untuk semua koefisien dan titik batas agar perhitungan pecahan hasil pembagian (misalnya `2x - 1 < 4` menghasilkan `5/2`, bukan `2.5` atau pembulatan desimal seperti `0.3333333`) tetap **100% eksak**.
  - `re`: memvalidasi dan memecah suku-suku aljabar seperti `3x - 2` atau `-2x + 4`.
  - `argparse`, `sys`, `dataclasses`, `typing`: kebutuhan CLI dan struktur data.
  - `matplotlib.pyplot`, `Figure`, `Line2D`, `Patch`: menggambar grafik fungsi, garis bilangan, titik bulatan, arsiran, dan legenda.

- **Representasi Himpunan Interval (`Interval` & `SolutionSet`, baris 24–30):**
  ```python
  Interval = tuple[Optional[Fraction], bool, Optional[Fraction], bool]
  SolutionSet = list[Interval]
  ```
  Setiap potongan interval disimpan sebagai 4 nilai: `(lo, lo_inc, hi, hi_inc)`:
  - `lo`: batas kiri (`Fraction`), atau `None` yang artinya $-\infty$.
  - `lo_inc`: `True` jika batas kiri ikut (`[`), `False` jika tidak ikut (`(`).
  - `hi`: batas kanan (`Fraction`), atau `None` yang artinya $+\infty$.
  - `hi_inc`: `True` jika batas kanan ikut (`]`), `False` jika tidak ikut (`)`).

  Contoh pemaknaannya:
  - `EMPTY = []` → himpunan kosong ($\emptyset$).
  - `REALS = [(None, False, None, False)]` → $(-\infty, \infty)$ ($\mathbb{R}$).
  - `[(Fraction(2), True, None, False)]` → $[2, \infty)$.
  - `[(None, False, Fraction(-3), True), (Fraction(2), True, None, False)]` → $(-\infty, -3] \cup [2, \infty)$.
  - `[(Fraction(2), True, Fraction(2), True)]` → titik tunggal $\{2\}$ (misal pada $|x - 2| \le 0$).

- **Konstanta Operator (`OP_SYM`, `OP_FLIP`, baris 27–28):**
  - `OP_SYM`: mengubah operator ketikan ASCII (`<=`, `>=`) menjadi simbol tampilan (`≤`, `≥`).
  - `OP_FLIP`: membalik arah tanda saat pertidaksamaan dikali/dibagi bilangan negatif (`<` menjadi `>`, `<=` menjadi `>=`, dan sebaliknya).

- **Dataclass `Problem` (baris 42–50):**
  Menyimpan hasil parsing satu soal:
  - `kind`: `"linear"` atau `"abs"`.
  - `a`, `b`, `c`: koefisien bentuk baku $ax + b \text{ (op) } c$ atau $|ax + b| \text{ (op) } c$.
  - `op`: salah satu dari `"<"`, `"<="`, `">"`, `">="`.
  - `raw`: teks asli input pengguna (dipakai untuk judul output/grafik).
  - `rhs_a`: koefisien $x$ di ruas kanan jika pengguna menulis bentuk linear dua sisi seperti `3x - 2 >= x + 4` (default `0`).

---

### Bagian 1: Pemformatan Angka, HP, dan Garis Bilangan Teks (Baris 53–128)

1. **`fmt_num(v)` (baris 55–56):**
   Mengubah `Fraction` menjadi string bersih. Jika penyebutnya `1` (bilangan bulat), cukup tampilkan pembilangnya (`2`, `-3`); jika tidak, tampilkan pecahan hasil bagi (`5/2`).
2. **`fmt_lin(a, b)` (baris 59–65):**
   Memformat ekspresi $ax + b$ agar tampil alami: `1x` ditulis `x`, `-1x` ditulis `-x`, dan konstanta `0` tidak ditulis (`2x`, bukan `2x + 0`).
3. **`fmt_hp(sol)` (baris 68–81):**
   Mengubah `SolutionSet` menjadi notasi interval standar:
   - List kosong → `∅`.
   - `REALS` → `(-∞, ∞)  (ℝ)`.
   - Jika `lo == hi` dan keduanya tertutup → `{nilai}` (titik tunggal).
   - Selainnya → digabung dengan `" ∪ "` memakai `[` / `(` dan `]` / `)`.
4. **`get_bounds(sol)` (baris 84–91):**
   Mengumpulkan seluruh titik batas berhingga beserta status terbukanya/tertutupnya (`True` = bulatan penuh, `False` = bulatan kosong), diurutkan dari kiri ke kanan. Menggunakan `pts.get(pt, False) or inc` supaya jika ada titik yang muncul sebagai batas dua interval (misal `(-∞, 2) ∪ (2, ∞)`), statusnya tetap tergabung rapi menjadi satu titik batas `(2, False)`.
5. **`ascii_line(sol)` (baris 94–128):**
   Membuat ringkasan garis bilangan langsung di terminal:
   - Membuat array karakter selebar `w = 42` berisi garis `─` dengan panah `◄` dan `►` di kedua ujung.
   - Membagi garis menjadi segmen-segmen di antara titik batas (`edges`), mengambil satu **titik sampel** (`sample`) di tengah tiap segmen, lalu mengecek `contains(sample)`. Jika segmen memenuhi pertidaksamaan, garis `─` diubah menjadi `═` (arsiran teks).
   - Menempatkan `●` (jika `inc == True`) atau `○` (jika `inc == False`) pada kolom titik batas, lalu menulis angka label tepat di bawahnya.

---

### Bagian 2: Operasi Himpunan Interval (Baris 131–166)

Digunakan terutama untuk menggabungkan hasil dua kasus pada pertidaksamaan harga mutlak.

1. **`_lo_key` dan `_hi_key` (baris 133–138):**
   Fungsi kunci pengurutan/perbandingan batas interval:
   - Untuk batas kiri (`_lo_key`): `[2` (`li=True`, rank `0`) dianggap lebih kiri/kecil daripada `(2` (`li=False`, rank `1`), dan `None` bernilai `-inf`.
   - Untuk batas kanan (`_hi_key`): `2)` (`hi_inc=False`, rank `0`) lebih kecil daripada `2]` (`hi_inc=True`, rank `1`), dan `None` bernilai `+inf`.
2. **`normalize_set(ivs)` (baris 141–155):**
   Mengurutkan daftar interval dan menggabungkan dua interval yang **saling bertumpuk** atau **bersentuhan dengan minimal satu ujung tertutup** (`lo < phi or (lo == phi and (li or phi_inc))`).
   - Contoh: `(-∞, 2]` dan `[2, ∞)` bergabung menjadi `(-∞, ∞)`.
   - Contoh: `(-∞, 2)` dan `(2, ∞)` **tidak** bergabung (karena kedua ujung di `2` sama-sama terbuka/kosong), sehingga tetap menjadi `(-∞, 2) ∪ (2, ∞)`.
3. **`intersect_sets(s1, s2)` (baris 158–166):**
   Menghitung irisan ($s_1 \cap s_2$) dengan mengambil **batas kiri terbesar** (`max` lewat `_lo_key`) dan **batas kanan terkecil** (`min` lewat `_hi_key`) dari setiap pasangan interval, lalu menyaring hanya yang masih valid (`lo < hi`, atau `lo == hi` dengan kedua ujung tertutup).

---

### Bagian 3: Parser Input & Penolakan Kuadrat, Akar, dan Pecahan (Baris 169–246)

1. **`_validate_allowed(text)` (baris 171–178):**
   Menjaga aturan versi sederhana dengan langsung menolak input terlarang sebelum diproses:
   - **Pecahan:** karakter/kata `/`, `÷`, `frac`, `pecahan`.
   - **Kuadrat/pangkat:** `^`, `**`, `pangkat`, atau angka superskrip Unicode `⁰¹²³⁴⁵⁶⁷⁸⁹`.
   - **Akar:** `√`, `∛`, `∜`, `sqrt`, `cbrt`, `akar`, `root`.
2. **`parse_linear(text)` (baris 181–207):**
   Mengubah string ekspresi linear (misal `"3x - 2"` atau `"-2x + 4"`) menjadi pasangan `(a, b)`:
   - Menolak spasi memisah angka/variabel (misal `"3 2x"`), tanda kurung `(` / `)`, dan memastikan teks hanya terdiri atas rangkaian suku yang cocok dengan pola `term_re = r"[+-]?(?:\d+(?:\.\d+)?\*?[xX]|\d+(?:\.\d+)?|[xX])"`.
   - Jika ada perkalian dengan `x` yang tidak cocok (misal `x*x`), muncul pesan khusus bahwa input kuadrat/perkalian variabel tidak diizinkan.
   - Setiap suku yang berakhiran `x` dijumlahkan ke koefisien `a` (`+x` → `+1`, `-x` → `-1`, `3x` → `+3`), sedangkan suku angka dijumlahkan ke konstanta `b`.
3. **`parse_inequality(raw)` (baris 210–246):**
   - Menormalisasi simbol Unicode (`≤`, `≥`, `−`, `–`, `×`, `·`).
   - Memanggil `_validate_allowed(text)`.
   - Menolak penulisan salah seperti `=<`, `=>`, atau tanda persamaan `=` tanpa `<`/`>`.
   - Memastikan tepat ada **satu** tanda pertidaksamaan (`<`, `<=`, `>`, `>=`) dan kedua ruas tidak kosong.
   - Jika tanda mutlak `|...|` berada di ruas kanan (misal `3 > |x - 2|`), posisinya dibalik memakai `OP_FLIP` menjadi `|x - 2| < 3`.
   - Jika ada `|`, memvalidasi harus tepat satu blok `|ax + b|` dengan ruas kanan konstanta (`ca == 0`), lalu mengembalikan `Problem("abs", ...)`.
   - Jika tidak ada `|`, memparsing kedua ruas dan mengembalikan `Problem("linear", a1 - a2, b1, op, b2, ..., rhs_a=a2)`.

---

### Bagian 4: Mesin Penyelesaian & Langkah Perhitungan (Baris 249–307)

1. **`solve_linear(a, b, op, c, indent)` (baris 251–270):**
   Menyelesaikan $ax + b \text{ (op) } c$ secara runtut:
   - Memindahkan konstanta `b` ke ruas kanan (`rhs = c - b`).
   - **Kasus `a == 0`:** mengevaluasi pernyataan konstan `0 (op) rhs`. Jika benar menghasilkan `REALS`, jika salah menghasilkan `EMPTY`.
   - **Kasus `a > 0`:** membagi dengan `a` (`bound = rhs / a`) dengan tanda pertidaksamaan **tetap**.
   - **Kasus `a < 0`:** membagi dengan `a` dan **membalik tanda** lewat `OP_FLIP[op]` (contoh pada `-2x + 4 > 0`: `-2x > -4` dibagi `-2` berbalik arah menjadi `x < 2` → `(-∞, 2)`).
2. **`solve_problem(prob)` (baris 273–307):**
   - Jika `prob.kind == "linear"`, langsung memanggil `solve_linear`.
   - Jika `prob.kind == "abs"` (`|ax + b| (op) c`):
     - Menentukan penggabungan berdasarkan tanda: `<` atau `<=` menggunakan **IRISAN (`∩`)**, sedangkan `>` atau `>=` menggunakan **GABUNGAN (`∪`)**.
     - **Kasus khusus `c < 0`:** menjelaskan sifat dasar harga mutlak ($|ax + b| \ge 0$ tidak pernah negatif) sekaligus tetap menampilkan verifikasi dua kasus (`+(ax + b)` dan `-(ax + b)`). Jika `<`/`<=`, hasilnya `∅`; jika `>`/`>=`, hasilnya `(-∞, ∞) (ℝ)`.
     - **Kasus `c >= 0`:** memecah secara eksplisit menjadi:
       - **Kasus 1:** memanggil `solve_linear(a, b, op, c)` untuk `+(ax + b)` → `HP₁`.
       - **Kasus 2:** memanggil `solve_linear(-a, -b, op, c)` untuk `-(ax + b)` → `HP₂`.
       - Menggabungkan `HP₁` dan `HP₂` dengan `intersect_sets` (bila `<`/`<=`) atau `normalize_set(hp1 + hp2)` (bila `>`/`>=`).

---

### Bagian 5: Visualisasi Matplotlib (Baris 310–400)

Fungsi `build_figure(prob, sol)` membangun sebuah `Figure` berisi 2 subplot vertikal (`ax_g` di atas dan `ax_l` di bawah):

1. **Penentuan Rentang & Kurva (baris 313–326):**
   - Menghitung batas tampilan `x_min..x_max` agar mencakup semua titik batas HP dan titik puncak mutlak `-b/a` dengan margin minimal lebar `8.0`.
   - Membuat daftar titik `xs` sebanyak 201 titik; khusus harga mutlak, titik puncak `-b/a` ikut disisipkan agar sudut huruf V pada grafik $y = |ax + b|$ terlihat tajam.
2. **Helper `_plot_dots(ax, size, label_text)` (baris 337–343):**
   - Menggunakan `ax.scatter` untuk menggambar titik batas pada `y = 0`:
     - Jika `inc == True` (`≤`, `≥`, atau titik tunggal): **bulatan penuh** (`facecolor="#16a34a"`, `edgecolor="#14532d"`).
     - Jika `inc == False` (`<` atau `>`): **bulatan kosong** (`facecolor="white"`, `edgecolor="#16a34a"`), sesuai catatan teknis di [specification.md](file:///c:/Users/yushi/Desktop/KULIAH/MATEMATIKA%20DASAR/Intervly/specification.md).
3. **Panel Atas — Grafik Fungsi `ax_g` (baris 331–360):**
   - Menggambar kurva ruas kiri (biru solid) dan ruas kanan (merah putus-putus) memakai `ax_g.plot`.
   - Menandai daerah sumbu-$x$ yang memenuhi pertidaksamaan dengan garis hijau tebal di `y = 0` (`ax_g.plot`), bayangan latar hijau transparan (`ax_g.axvspan`), dan titik batas dari `_plot_dots`.
   - Untuk kasus `∅`, menampilkan kotak label merah bertuliskan `HP = ∅`.
4. **Panel Bawah — Garis Bilangan `ax_l` (baris 363–400):**
   - Menggambar sumbu garis bilangan utama memakai `ax_l.plot([x_min, x_max], [0, 0], ...)`.
   - Menggambar daerah penyelesaian yang **diarsir** memakai `ax_l.fill_between(..., hatch="///")` dan garis hijau tebal di atas segmen yang memenuhi.
   - Menambahkan panah arah $\pm\infty$ (`ax_l.annotate`) apabila interval tidak terbatas, titik batas bulatan penuh/kosong + label angkanya (`_plot_dots(..., label_text=True)`), serta legenda penjelas.

---

### Bagian 6: Antarmuka CLI & Pengujian Mandiri (Baris 403–503)

1. **`run_solve(raw, show_plot, save_path)` (baris 405–428):**
   Memanggil `parse_inequality` dan `solve_problem`, mencetak soal, langkah penyelesaian, HP, serta `ascii_line` di terminal; jika diminta (`--save` / perintah `simpan`), menyimpan gambar PNG; dan jika `show_plot=True`, membuka jendela interaktif `plt.show()`.
2. **`run_self_test()` (baris 431–441):**
   Menguji otomatis 6 kasus uji di `MANDATORY_TESTS` dan mencocokkan keluaran `fmt_hp(sol)` dengan hasil yang diharapkan.
3. **`main(argv)` (baris 444–499):**
   - Menjamin terminal mendukung UTF-8 (`sys.stdout.reconfigure(encoding="utf-8")`) agar simbol `≤`, `≥`, `∞`, `∪`, `∅`, `●`, `○` tampil rapi di Windows.
   - Mendukung mode sekali jalan lewat argumen CLI (`--uji`, `--no-plot`, `--save <file>`, atau langsung `python main.py "3x - 2 >= 4"`).
   - Jika dijalankan tanpa argumen, masuk ke loop interaktif `intervly>` dengan perintah `contoh`, `uji`, `grafik on/off`, `simpan <file>`, dan `keluar`.

---

## 3. Poin Penting Saat Menjelaskan ke Orang Lain (Q&A Singkat)

- **Kenapa tidak langsung pakai `float` biasa untuk hitung batas?**
  Karena bilangan seperti `1/3` pada `float` berubah menjadi `0.3333333333333333` dan rawan salah saat dibandingkan. Memakai `Fraction` menjaga pecahan tetap eksak.
- **Bagaimana aplikasi memastikan tanda pertidaksamaan berbalik saat dibagi negatif?**
  Di `solve_linear` (baris 266–268), jika `a < 0`, operator langsung dibalik memakai kamus `OP_FLIP` dan langkah penyelesaiannya dicatat secara eksplisit.
- **Bagaimana aplikasi menangani harga mutlak yang tidak mungkin negatif (misal `|x + 1| < -2`) dan yang selalu benar (`|x + 1| >= -2`)?**
  Di `solve_problem` (baris 284–295), saat `c < 0`, program memeriksa sifat $|ax + b| \ge 0$ serta memverifikasi dua kasus `+(ax + b)` dan `-(ax + b)` sehingga menghasilkan `∅` untuk tanda `<`/`≤` dan `(-∞, ∞)  (ℝ)` untuk tanda `>`/`≥`.
- **Bagaimana cara aplikasi menolak kuadrat, akar, dan pecahan?**
  Melalui `_validate_allowed` (baris 171–178) yang memeriksa simbol/kata kunci terlarang sebelum parsing, ditambah `parse_linear` (baris 190–207) yang hanya mengizinkan suku linear `k*x` dan konstanta (sehingga `x*x` atau kurung otomatis ditolak).
- **Bagaimana cara menggambar bulatan kosong dan arsiran di Matplotlib?**
  Di `_plot_dots` (baris 340–341), bulatan kosong digambar dengan `ax.scatter(..., facecolor="white", edgecolor="#16a34a")`, sedangkan arsiran garis bilangan memakai `ax_l.fill_between(..., hatch="///")` (baris 367–379).
