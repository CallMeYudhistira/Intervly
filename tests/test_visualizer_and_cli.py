"""Pengujian unit untuk visualisasi Matplotlib, pemformatan, dan CLI."""

from pathlib import Path
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pytest

from intervly.cli import main, run_interactive_cli
from intervly.formatter import format_ascii_number_line
from intervly.parser import parse_inequality
from intervly.solver import solve_inequality
from intervly.visualizer import build_solution_figure, save_solution_plot


@pytest.mark.parametrize(
    "expr",
    [
        "3x - 2 >= 4",
        "|x - 2| < 3",
        "|2x + 1| >= 5",
        "|x + 1| < -2",
        "|x + 1| >= -2",
        "|x - 2| <= 0",
        "(x + 1)/(x - 2) >= 0",
        "sqrt(2x - 1) >= x - 2",
        "akar(x - 1, 3) <= 2",
        "1 <= |x - 2| < 4",
    ],
)
def test_save_plot_generates_png_without_error(tmp_path: Path, expr: str):
    result = solve_inequality(parse_inequality(expr))
    out_file = tmp_path / "plot.png"
    saved = save_solution_plot(result, out_file)
    assert saved.exists()
    assert saved.stat().st_size > 5_000


def test_open_circle_has_white_facecolor():
    # Pastikan bulatan kosong pada garis bilangan memakai facecolor='white'
    result = solve_inequality(parse_inequality("|x - 2| < 3"))
    fig = build_solution_figure(result)
    try:
        ax_line = fig.axes[1]
        scatter_collections = ax_line.collections
        # Harus ada koleksi scatter untuk 2 titik batas (-1 dan 5)
        white_circles = [
            col
            for col in scatter_collections
            if len(col.get_offsets()) > 0
            and col.get_facecolor().shape[0] > 0
            and np.allclose(col.get_facecolor()[0][:3], [1.0, 1.0, 1.0])
        ]
        assert len(white_circles) >= 2
    finally:
        plt.close(fig)


def test_ascii_number_line_markers():
    closed = format_ascii_number_line(solve_inequality(parse_inequality("3x - 2 >= 4")).solution_set)
    assert "●" in closed
    assert "═" in closed

    opened = format_ascii_number_line(solve_inequality(parse_inequality("|x - 2| < 3")).solution_set)
    assert "○" in opened
    assert "═" in opened

    empty = format_ascii_number_line(solve_inequality(parse_inequality("|x + 1| < -2")).solution_set)
    assert "∅" in empty

    reals = format_ascii_number_line(solve_inequality(parse_inequality("|x + 1| >= -2")).solution_set)
    assert "ℝ" in reals


def test_cli_self_test_and_single_shot(tmp_path: Path, capsys):
    assert main(["--self-test"]) == 0
    out_path = tmp_path / "cli_out.png"
    code = main(["|2x + 1| >= 5", "--no-plot", "--save", str(out_path)])
    assert code == 0
    assert out_path.exists()
    captured = capsys.readouterr().out
    assert "(-∞, -3] ∪ [2, ∞)" in captured


def test_cli_interactive_commands_and_guided_builder(monkeypatch, capsys):
    # Simulasi sesi interaktif lengkap termasuk mode :panduan dan :keluar
    inputs = iter(
        [
            ":bantuan",
            ":simbol",
            ":contoh 1",
            ":uji",
            ":panduan",
            "2",      # Harga mutlak |ax + b| <op> c
            "2",      # a = 2
            "1",      # b = 1
            "4",      # >=
            "5",      # c = 5
            ":riwayat",
            "!1",
            ":keluar",
        ]
    )
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(inputs))
    run_interactive_cli(auto_plot=False)
    output = capsys.readouterr().out
    assert "[2, ∞)" in output
    assert "(-∞, -3] ∪ [2, ∞)" in output
    assert "RIWAYAT SESI INI" in output
