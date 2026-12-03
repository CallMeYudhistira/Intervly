"""
Antarmuka CLI interaktif untuk Intervly.

Menyediakan mode ketik langsung maupun mode panduan interaktif (:panduan)
agar pengguna nyaman memasukkan pecahan, pangkat, akar, harga mutlak,
serta pertidaksamaan berantai.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Optional

from colorama import Fore, Style, just_fix_windows_console
import sympy as sp

from intervly.formatter import (
    format_ascii_number_line,
    format_decimal_hint,
    format_interval_set,
    format_parsed_inequality,
)
from intervly.parser import ParseError, parse_expression, parse_inequality
from intervly.solver import SolveError, SolutionResult, solve_inequality
from intervly.visualizer import save_solution_plot, show_solution_plot


def _ensure_utf8_console() -> None:
    """Memastikan terminal Windows mendukung warna ANSI dan simbol matematika UTF-8."""
    try:
        just_fix_windows_console()
    except Exception:
        pass
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:
                pass


# ============================================================================
# Katalog Contoh Soal & Kasus Uji Wajib
# ============================================================================

@dataclass(frozen=True)
class ExampleItem:
    expr: str
    note: str


CURATED_EXAMPLES: list[ExampleItem] = [
    ExampleItem("3x - 2 >= 4", "Linear dasar (bulatan penuh di x = 2)"),
    ExampleItem("-2x + 4 > 0", "Linear dengan pembagian negatif (tanda berbalik)"),
    ExampleItem("|x - 2| < 3", "Harga mutlak < (dua kasus digabung irisan)"),
    ExampleItem("|2x + 1| >= 5", "Harga mutlak >= (dua kasus digabung gabungan)"),
    ExampleItem("|x + 1| < -2", "Kasus khusus himpunan kosong (∅)"),
    ExampleItem("|x + 1| >= -2", "Kasus khusus seluruh bilangan real (ℝ)"),
    ExampleItem("|x - 1| + |x + 2| < 5", "Harga mutlak majemuk (2 tanda mutlak)"),
    ExampleItem("||x - 2| - 3| <= 1", "Harga mutlak bersarang"),
    ExampleItem("(1/2)x - 3/4 <= (2/3)x + 1", "Pertidaksamaan dengan koefisien pecahan"),
    ExampleItem("(x + 1)/(x - 2) >= 0", "Pertidaksamaan pecahan rasional (domain x ≠ 2)"),
    ExampleItem("sqrt(2x - 1) >= x - 2", "Pertidaksamaan akar kuadrat"),
    ExampleItem("akar(x - 1, 3) <= 2", "Pertidaksamaan akar pangkat tiga"),
    ExampleItem("x^2 - 5x + 6 > 0", "Pertidaksamaan kuadrat"),
    ExampleItem("1 <= |x - 2| < 4", "Pertidaksamaan berantai + harga mutlak"),
]

MANDATORY_SPEC_TESTS: list[tuple[str, str]] = [
    ("3x - 2 >= 4", "[2, ∞)"),
    ("|x - 2| < 3", "(-1, 5)"),
    ("|2x + 1| >= 5", "(-∞, -3] ∪ [2, ∞)"),
    ("|x + 1| < -2", "∅"),
    ("|x + 1| >= -2", "(-∞, ∞)  (ℝ / seluruh bilangan real)"),
    ("-2x + 4 > 0", "(-∞, 2)"),
]


# ============================================================================
# Tampilan Hasil & Banner Terminal
# ============================================================================

def _c(color: str, text: str) -> str:
    return f"{color}{text}{Style.RESET_ALL}"


def print_banner(auto_plot: bool) -> None:
    line = "═" * 70
    print(_c(Fore.CYAN + Style.BRIGHT, line))
    print(_c(Fore.CYAN + Style.BRIGHT, "  INTERVLY  —  Penyelesai Pertidaksamaan & Harga Mutlak (CLI)"))
    print(_c(Fore.CYAN, line))
    print("  Ketik langsung soal pertidaksamaan, contoh:")
    print(f"    • Linear & Mutlak : {_c(Fore.YELLOW, '3x - 2 >= 4')}   atau   {_c(Fore.YELLOW, '|2x + 1| >= 5')}")
    print(f"    • Pecahan         : {_c(Fore.YELLOW, '(1/2)x + 3/4 <= 5')}   atau   {_c(Fore.YELLOW, 'frac(x+1, x-2) >= 0')}")
    print(f"    • Pangkat & Akar  : {_c(Fore.YELLOW, 'x^2 - 5x + 6 > 0')}   atau   {_c(Fore.YELLOW, 'sqrt(2x - 1) >= x - 2')}")
    print(f"    • Akar pangkat-n  : {_c(Fore.YELLOW, 'akar(x - 1, 3) <= 2')}   atau   {_c(Fore.YELLOW, 'x^(1/3) < 2')}")
    print()
    print("  Perintah cepat:")
    print(
        f"    {_c(Fore.GREEN, ':panduan')} (builder pecahan/pangkat/akar)  "
        f"{_c(Fore.GREEN, ':contoh')} (daftar soal)  "
        f"{_c(Fore.GREEN, ':simbol')} (cara ketik)"
    )
    print(
        f"    {_c(Fore.GREEN, ':simpan [file.png]')} (ekspor grafik)     "
        f"{_c(Fore.GREEN, ':grafik on/off')} (saat ini: {'ON' if auto_plot else 'OFF'})"
    )
    print(
        f"    {_c(Fore.GREEN, ':uji')} (tes spesifikasi)  "
        f"{_c(Fore.GREEN, ':riwayat')}  "
        f"{_c(Fore.GREEN, ':bantuan')}  "
        f"{_c(Fore.GREEN, ':keluar')}"
    )
    print(_c(Fore.CYAN, "─" * 70))


def print_help() -> None:
    print()
    print(_c(Fore.CYAN + Style.BRIGHT, "=== PANDUAN SINTAKS INPUT INTERVLY ==="))
    print("1. Tanda Pertidaksamaan:")
    print("   Gunakan <, <= (atau ≤), >, >= (atau ≥).")
    print("   Mendukung pertidaksamaan berantai, misal: -3 < 2x + 1 <= 7")
    print()
    print("2. Pecahan:")
    print("   • Pecahan bilangan/koefisien : 1/2 x, (3/4)x - 1/5 <= 2")
    print("   • Pecahan aljabar            : (x + 1)/(x - 2) >= 0")
    print("   • Fungsi pembantu (anti salah kurung): frac(x + 1, x - 2) atau pecahan(x + 1, x - 2)")
    print()
    print("3. Pangkat:")
    print("   • Tanda ^ atau **            : x^2 - 4 >= 0, (x - 1)^3 < 8, 2^(x+1) > 4")
    print("   • Superskrip Unicode         : x² - 5x + 6 > 0, x³ <= 27")
    print("   • Fungsi pembantu            : pangkat(x - 1, 2)")
    print()
    print("4. Akar:")
    print("   • Akar kuadrat               : sqrt(2x - 1), akar(2x - 1), √(2x - 1), √2")
    print("   • Akar pangkat tiga / ke-n   : cbrt(x - 1), akar(x - 1, 3), root(x, 4), (x - 1)^(1/3)")
    print()
    print("5. Harga Mutlak:")
    print("   • Garis tegak |...|          : |x - 2| < 3, |x - 1| + |x + 2| < 5, ||x - 2| - 3| <= 1")
    print("   • Fungsi pembantu            : abs(x - 2) atau mutlak(x - 2)")
    print()


def print_symbol_cheatsheet() -> None:
    print()
    print(_c(Fore.CYAN + Style.BRIGHT, "=== CONTOH CEPAT PECAHAN, PANGKAT, AKAR & MUTLAK ==="))
    rows = [
        ("Pecahan biasa", "(1/2)x - 3/4 <= 5/2  atau  pecahan(1, 2)x - pecahan(3, 4) <= 5/2"),
        ("Pecahan rasional", "(2x - 1)/(x + 3) < 1  atau  frac(2x - 1, x + 3) < 1"),
        ("Pangkat", "x^2 - 5x + 6 > 0   |   (x - 1)^3 <= 8   |   x² - 2 >= 0"),
        ("Pangkat pecahan", "(x + 1)^(1/2) < 3  |   x^(1/3) >= -2"),
        ("Akar kuadrat", "sqrt(x + 2) < 3    |   akar(2x - 1) >= x - 2  |  √(x + 2) < 3"),
        ("Akar pangkat-n", "akar(x - 1, 3) <= 2  |  cbrt(x - 1) >= -2    |  root(x + 1, 4) < 2"),
        ("Mutlak tunggal", "|x - 2| < 3        |   |2x + 1| >= 5          |  2|3x - 1| - 4 < 6"),
        ("Mutlak kompleks", "|x - 1| + |x + 2| < 5   |  ||x - 2| - 3| <= 1 |  |(x-1)/(x+2)| <= 3"),
        ("Berantai", "-3 < 2x + 1 <= 7   |   1 <= |x - 2| < 4"),
    ]
    for label, ex in rows:
        print(f"  {label:18s}: {_c(Fore.YELLOW, ex)}")
    print()


def print_examples() -> None:
    print()
    print(_c(Fore.CYAN + Style.BRIGHT, "=== DAFTAR CONTOH SOAL ==="))
    for idx, item in enumerate(CURATED_EXAMPLES, start=1):
        print(f"  [{idx:2d}] {_c(Fore.YELLOW, f'{item.expr:30s}')} — {item.note}")
    print("  Ketik ':contoh <nomor>' (misal ':contoh 3') untuk langsung menyelesaikan soal tersebut.")
    print()


def display_solution(result: SolutionResult) -> None:
    """Menampilkan hasil lengkap di CLI: interpretasi, langkah, HP, dan garis bilangan teks."""
    print()
    print(_c(Fore.CYAN + Style.BRIGHT, "┌─ HASIL PENYELESAIAN " + "─" * 48))
    print(f"  Kategori soal   : {_c(Fore.MAGENTA + Style.BRIGHT, result.category)}")
    print(f"  Soal terbaca    : {_c(Fore.YELLOW + Style.BRIGHT, format_parsed_inequality(result.parsed))}")
    if result.domain_set != sp.S.Reals:
        print(f"  Domain real (D) : {format_interval_set(result.domain_set)}")
    print(_c(Fore.CYAN, "├──────────────────────────────────────────────────────────────────────"))
    print(_c(Fore.CYAN + Style.BRIGHT, "  Langkah Penyelesaian:"))
    for step in result.steps:
        if not step:
            print()
            continue
        if "tanda pertidaksamaan berbalik" in step or "berbalik arah" in step:
            print(f"  {_c(Fore.YELLOW, step)}")
        elif "[Kasus" in step or "Daerah " in step:
            print(f"  {_c(Fore.CYAN, step)}")
        else:
            print(f"  {step}")

    print(_c(Fore.CYAN, "├──────────────────────────────────────────────────────────────────────"))
    hp_color = Fore.RED if result.hp_interval == "∅" else Fore.GREEN
    print(f"  {_c(Style.BRIGHT, 'Himpunan Penyelesaian (HP)')}")
    print(f"    Notasi Interval : {_c(hp_color + Style.BRIGHT, result.hp_interval)}")
    print(f"    Notasi Himpunan : {_c(hp_color, result.hp_set_builder)}")

    hint = format_decimal_hint(result.solution_set)
    if hint:
        print(f"    Nilai Pendekatan: {hint}")

    print(_c(Fore.CYAN, "├──────────────────────────────────────────────────────────────────────"))
    print(_c(Fore.CYAN + Style.BRIGHT, "  Garis Bilangan (Ringkasan CLI):"))
    print(format_ascii_number_line(result.solution_set))
    print(_c(Fore.CYAN, "  Keterangan: ● = bulatan penuh (≤, ≥) | ○ = bulatan kosong (<, >) | ═ = diarsir"))
    print(_c(Fore.CYAN + Style.BRIGHT, "└" + "─" * 69))
    print()


# ============================================================================
# Mode Panduan Interaktif (Builder Pecahan, Pangkat, Akar, Mutlak)
# ============================================================================

def _prompt_nonempty(prompt: str) -> Optional[str]:
    try:
        val = input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        return None
    if not val or val.lower() in (":batal", "batal", "cancel"):
        return None
    return val


def _build_expression_interactively(side_label: str) -> Optional[str]:
    """
    Membantu pengguna menyusun satu ruas ekspresi yang memuat pecahan, pangkat,
    akar, atau nilai mutlak secara bertahap tanpa khawatir kesalahan kurung.
    """
    print()
    print(_c(Fore.CYAN + Style.BRIGHT, f"  --- Penyusun Ekspresi {side_label} ---"))
    print("  Anda dapat mengetik langsung atau menyisipkan blok pecahan/pangkat/akar/mutlak.")

    parts: list[str] = []
    while True:
        current_preview = " ".join(parts) if parts else "(kosong)"
        print(f"  Ekspresi saat ini: {_c(Fore.YELLOW, current_preview)}")
        print("  Pilih aksi:")
        print("    [1] Ketik suku/ekspresi langsung (misal: 3x - 2)")
        print("    [2] Sisipkan Pecahan  (pembilang / penyebut)")
        print("    [3] Sisipkan Pangkat  (basis ^ eksponen)")
        print("    [4] Sisipkan Akar     (√isi atau akar pangkat-n)")
        print("    [5] Sisipkan Mutlak   (|isi|)")
        print("    [6] Selesai menyusun ruas ini")
        print("    [0] Batal")

        choice = _prompt_nonempty("  Pilihan [1-6/0]: ")
        if choice is None or choice == "0":
            return None
        if choice == "6":
            if not parts:
                print(_c(Fore.RED, "  Ruas ekspresi masih kosong! Tambahkan minimal satu suku."))
                continue
            combined = " ".join(parts)
            try:
                parse_expression(combined)
                return combined
            except ParseError as exc:
                print(_c(Fore.RED, f"  Ekspresi belum valid: {exc}"))
                continue

        chunk: Optional[str] = None
        if choice == "1":
            chunk = _prompt_nonempty("  Masukkan suku/ekspresi: ")
        elif choice == "2":
            num = _prompt_nonempty("  Pembilang (atas): ")
            if num is None:
                continue
            den = _prompt_nonempty("  Penyebut (bawah): ")
            if den is None:
                continue
            chunk = f"(({num})/({den}))"
        elif choice == "3":
            base = _prompt_nonempty("  Basis (bilangan/ekspresi pokok): ")
            if base is None:
                continue
            exp = _prompt_nonempty("  Eksponen/pangkat (boleh pecahan, misal 2 atau 1/3): ")
            if exp is None:
                continue
            chunk = f"(({base})^({exp}))"
        elif choice == "4":
            rad = _prompt_nonempty("  Isi di dalam tanda akar: ")
            if rad is None:
                continue
            deg = input("  Derajat akar [Enter untuk akar kuadrat 2, atau ketik 3, 4, ...]: ").strip()
            if not deg or deg == "2":
                chunk = f"sqrt({rad})"
            else:
                chunk = f"akar({rad}, {deg})"
        elif choice == "5":
            inner = _prompt_nonempty("  Isi di dalam tanda mutlak |...|: ")
            if inner is None:
                continue
            chunk = f"|{inner}|"
        else:
            print(_c(Fore.RED, "  Pilihan tidak dikenal."))
            continue

        if chunk is None:
            continue

        if not parts:
            parts.append(chunk)
        else:
            op = _prompt_nonempty("  Hubungkan dengan operator (+, -, *, /) [default +]: ") or "+"
            if op not in ("+", "-", "*", "/"):
                print(_c(Fore.RED, "  Operator penghubung harus +, -, *, atau /."))
                continue
            parts.append(f"{op} {chunk}")


def run_guided_builder() -> Optional[str]:
    """Menjalankan wizard panduan untuk menyusun soal pertidaksamaan."""
    print()
    print(_c(Fore.CYAN + Style.BRIGHT, "=== MODE PANDUAN INPUT PERTIDAKSAMAAN ==="))
    print("  [1] Pertidaksamaan Linear          : ax + b <op> c")
    print("  [2] Pertidaksamaan Harga Mutlak    : |ax + b| <op> c")
    print("  [3] Penyusun Ekspresi Kompleks     : bebas pecahan, pangkat, akar, mutlak")
    print("  [0] Kembali")

    mode = _prompt_nonempty("  Pilih mode [1/2/3/0]: ")
    if mode is None or mode == "0":
        return None

    op_map = {"1": "<", "2": "<=", "3": ">", "4": ">="}

    if mode in ("1", "2"):
        print("  (Anda dapat memasukkan angka bulat, pecahan seperti 1/2, atau akar seperti sqrt(2))")
        a = _prompt_nonempty("  Koefisien a (di depan x): ")
        b = _prompt_nonempty("  Konstanta b: ")
        if a is None or b is None:
            return None
        print("  Pilih tanda: [1] <   [2] ≤ (<=)   [3] >   [4] ≥ (>=)")
        op_choice = _prompt_nonempty("  Pilihan tanda [1-4]: ")
        if op_choice not in op_map:
            print(_c(Fore.RED, "  Pilihan tanda tidak valid."))
            return None
        c = _prompt_nonempty("  Nilai ruas kanan c: ")
        if c is None:
            return None

        lhs_inner = f"({a})*x + ({b})"
        lhs = lhs_inner if mode == "1" else f"|{lhs_inner}|"
        return f"{lhs} {op_map[op_choice]} ({c})"

    if mode == "3":
        lhs = _build_expression_interactively("Ruas Kiri")
        if lhs is None:
            return None
        print("  Pilih tanda: [1] <   [2] ≤ (<=)   [3] >   [4] ≥ (>=)")
        op_choice = _prompt_nonempty("  Pilihan tanda [1-4]: ")
        if op_choice not in op_map:
            print(_c(Fore.RED, "  Pilihan tanda tidak valid."))
            return None
        rhs = _build_expression_interactively("Ruas Kanan")
        if rhs is None:
            return None
        return f"{lhs} {op_map[op_choice]} {rhs}"

    print(_c(Fore.RED, "  Pilihan tidak dikenal."))
    return None


# ============================================================================
# Pengujian Mandiri Kasus Uji Wajib Spesifikasi
# ============================================================================

def run_spec_self_test() -> bool:
    """Menguji semua contoh dan kasus uji wajib di specification.md."""
    print()
    print(_c(Fore.CYAN + Style.BRIGHT, "=== PENGUJIAN KASUS UJI WAJIB SPESIFIKASI ==="))
    all_ok = True
    for expr, expected_hp in MANDATORY_SPEC_TESTS:
        res = solve_inequality(parse_inequality(expr))
        passed = res.hp_interval == expected_hp
        all_ok = all_ok and passed
        badge = _c(Fore.GREEN + Style.BRIGHT, "LULUS") if passed else _c(Fore.RED + Style.BRIGHT, "GAGAL")
        print(f"  [{badge}] {expr:18s} → {res.hp_interval} (harapan: {expected_hp})")
    print()
    return all_ok


# ============================================================================
# Loop Utama CLI Interaktif & Mode Sekali Jalan
# ============================================================================

def solve_and_present(
    raw_input: str,
    show_plot: bool = True,
    save_path: Optional[str] = None,
) -> Optional[SolutionResult]:
    """Memparsing, menyelesaikan, mencetak hasil, dan menampilkan/menyimpan plot."""
    try:
        parsed = parse_inequality(raw_input)
        result = solve_inequality(parsed)
    except (ParseError, SolveError) as exc:
        print(_c(Fore.RED + Style.BRIGHT, f"\n[Kesalahan Input/Matematika] {exc}"))
        print(_c(Fore.YELLOW, "Tips: Ketik ':simbol' untuk melihat contoh penulisan pecahan, pangkat, akar, dan mutlak.\n"))
        return None
    except Exception as exc:
        print(_c(Fore.RED + Style.BRIGHT, f"\n[Galat Tak Terduga] {exc}\n"))
        return None

    display_solution(result)

    if save_path:
        saved = save_solution_plot(result, save_path)
        print(_c(Fore.GREEN, f"  [✓] Grafik dan garis bilangan disimpan ke: {saved}\n"))

    if show_plot:
        print(_c(Fore.CYAN, "  Membuka jendela grafik & garis bilangan Matplotlib (tutup jendela untuk lanjut)..."))
        try:
            show_solution_plot(result)
        except Exception as exc:
            print(_c(Fore.YELLOW, f"  [Info] Tidak dapat membuka jendela grafik GUI ({exc}). Gunakan ':simpan hasil.png' untuk menyimpan gambar.\n"))

    return result


def run_interactive_cli(auto_plot: bool = True) -> None:
    """Menjalankan sesi CLI interaktif hingga pengguna keluar."""
    _ensure_utf8_console()
    print_banner(auto_plot=auto_plot)

    history: list[SolutionResult] = []
    last_result: Optional[SolutionResult] = None

    while True:
        try:
            raw = input(_c(Fore.GREEN + Style.BRIGHT, "intervly> ")).strip()
        except (EOFError, KeyboardInterrupt):
            print("\nTerima kasih telah menggunakan Intervly!")
            break

        if not raw:
            continue

        lowered = raw.lower()
        if lowered in (":keluar", ":exit", ":quit", "keluar", "exit", "quit", ":q"):
            print("Terima kasih telah menggunakan Intervly!")
            break

        if lowered in (":bantuan", ":help", "help", "?"):
            print_help()
            continue

        if lowered in (":simbol", ":syntax", ":sintaks"):
            print_symbol_cheatsheet()
            continue

        if lowered.startswith(":contoh"):
            parts = raw.split(maxsplit=1)
            if len(parts) == 2 and parts[1].isdigit():
                idx = int(parts[1]) - 1
                if 0 <= idx < len(CURATED_EXAMPLES):
                    chosen = CURATED_EXAMPLES[idx].expr
                    print(_c(Fore.CYAN, f"  Menjalankan contoh #{idx + 1}: {chosen}"))
                    res = solve_and_present(chosen, show_plot=auto_plot)
                    if res is not None:
                        last_result = res
                        history.append(res)
                else:
                    print(_c(Fore.RED, f"  Nomor contoh harus antara 1 sampai {len(CURATED_EXAMPLES)}."))
            else:
                print_examples()
            continue

        if lowered == ":uji":
            run_spec_self_test()
            continue

        if lowered == ":panduan":
            built = run_guided_builder()
            if built:
                print(_c(Fore.CYAN, f"  Menyelesaikan hasil panduan: {built}"))
                res = solve_and_present(built, show_plot=auto_plot)
                if res is not None:
                    last_result = res
                    history.append(res)
            continue

        if lowered.startswith(":grafik"):
            parts = lowered.split()
            if len(parts) == 2 and parts[1] in ("on", "aktif", "nyala"):
                auto_plot = True
                print(_c(Fore.GREEN, "  [✓] Tampilan jendela grafik otomatis: ON\n"))
            elif len(parts) == 2 and parts[1] in ("off", "mati", "nonaktif"):
                auto_plot = False
                print(_c(Fore.YELLOW, "  [✓] Tampilan jendela grafik otomatis: OFF (mode teks cepat)\n"))
            else:
                if last_result is None:
                    print(_c(Fore.YELLOW, "  Belum ada soal yang diselesaikan. Gunakan ':grafik on' atau ':grafik off'.\n"))
                else:
                    show_solution_plot(last_result)
            continue

        if lowered.startswith(":simpan"):
            if last_result is None:
                print(_c(Fore.YELLOW, "  Belum ada soal yang diselesaikan untuk disimpan.\n"))
                continue
            parts = raw.split(maxsplit=1)
            target = parts[1].strip() if len(parts) == 2 else "output/intervly_grafik.png"
            saved = save_solution_plot(last_result, target)
            print(_c(Fore.GREEN, f"  [✓] Visualisasi tersimpan di: {saved.resolve()}\n"))
            continue

        if lowered == ":riwayat":
            if not history:
                print(_c(Fore.YELLOW, "  Riwayat sesi masih kosong.\n"))
            else:
                print()
                print(_c(Fore.CYAN + Style.BRIGHT, "=== RIWAYAT SESI INI ==="))
                for idx, item in enumerate(history, start=1):
                    print(f"  !{idx:<2d} | {format_parsed_inequality(item.parsed):28s} → HP = {item.hp_interval}")
                print("  Ketik '!<nomor>' (misal '!1') untuk membuka kembali.\n")
            continue

        if raw.startswith("!") and raw[1:].isdigit():
            idx = int(raw[1:]) - 1
            if 0 <= idx < len(history):
                res = solve_and_present(history[idx].parsed.raw_text, show_plot=auto_plot)
                if res is not None:
                    last_result = res
            else:
                print(_c(Fore.RED, f"  Nomor riwayat !{idx + 1} tidak ditemukan.\n"))
            continue

        if raw.startswith(":"):
            print(_c(Fore.RED, f"  Perintah '{raw}' tidak dikenali. Ketik ':bantuan' untuk daftar perintah.\n"))
            continue

        res = solve_and_present(raw, show_plot=auto_plot)
        if res is not None:
            last_result = res
            history.append(res)


def main(argv: Optional[list[str]] = None) -> int:
    """Entry point utama aplikasi CLI Intervly."""
    _ensure_utf8_console()

    parser = argparse.ArgumentParser(
        prog="intervly",
        description="Intervly — Aplikasi CLI penyelesai pertidaksamaan linear, harga mutlak, pecahan, pangkat, dan akar.",
    )
    parser.add_argument(
        "expression",
        nargs="?",
        help="Ekspresi pertidaksamaan yang langsung diselesaikan (opsional; kosongkan untuk mode interaktif).",
    )
    parser.add_argument(
        "--no-plot",
        action="store_true",
        help="Nonaktifkan jendela grafik Matplotlib otomatis.",
    )
    parser.add_argument(
        "--save",
        metavar="FILE",
        help="Simpan grafik dan garis bilangan ke file gambar (misal hasil.png).",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Jalankan verifikasi seluruh kasus uji wajib dari specification.md.",
    )

    args = parser.parse_args(argv)

    if args.self_test:
        ok = run_spec_self_test()
        return 0 if ok else 1

    if args.expression:
        res = solve_and_present(
            args.expression,
            show_plot=not args.no_plot,
            save_path=args.save,
        )
        return 0 if res is not None else 1

    run_interactive_cli(auto_plot=not args.no_plot)
    return 0
