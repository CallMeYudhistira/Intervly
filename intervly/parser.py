"""
Parser ekspresi matematika untuk pertidaksamaan CLI Intervly.

Modul ini mengubah teks masukan pengguna (termasuk pecahan, pangkat, akar,
nilai mutlak ``|...|``, perkalian implisit, dan pertidaksamaan berantai)
menjadi pohon ekspresi (AST) yang eksak sebelum disederhanakan.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Optional

import sympy as sp


class ParseError(ValueError):
    """Kesalahan saat membaca atau memvalidasi masukan pertidaksamaan."""


# ============================================================================
# Definisi Node AST (Abstract Syntax Tree)
# ============================================================================

class ExprNode:
    """Kelas dasar untuk seluruh node ekspresi matematika."""


@dataclass(frozen=True)
class NumberNode(ExprNode):
    """Konstanta bilangan rasional eksak (integer atau desimal)."""

    value: sp.Rational
    raw: str = ""


@dataclass(frozen=True)
class ConstNode(ExprNode):
    """Konstanta matematika terkenal seperti ``pi`` atau ``e``."""

    name: str


@dataclass(frozen=True)
class VarNode(ExprNode):
    """Variabel bebas tunggal dalam pertidaksamaan (umumnya ``x``)."""

    name: str


@dataclass(frozen=True)
class UnaryNode(ExprNode):
    """Operasi unary (``+u`` atau ``-u``)."""

    op: str
    operand: ExprNode


@dataclass(frozen=True)
class BinOpNode(ExprNode):
    """Operasi biner (``+``, ``-``, ``*``, ``/``, ``^``)."""

    op: str
    left: ExprNode
    right: ExprNode


@dataclass(frozen=True)
class AbsNode(ExprNode):
    """Operasi nilai mutlak ``|inner|``."""

    inner: ExprNode


@dataclass(frozen=True)
class RootNode(ExprNode):
    """Operasi akar pangkat-n nyata ``akar_n(radicand)``."""

    radicand: ExprNode
    degree: int = 2


@dataclass(frozen=True)
class ParsedInequality:
    """
    Representasi pertidaksamaan yang sudah diparsing.

    Untuk pertidaksamaan biasa ``A < B``, ``expressions = [A, B]`` dan
    ``operators = ['<']``.
    Untuk pertidaksamaan berantai ``A < B <= C``, ``expressions = [A, B, C]``
    dan ``operators = ['<', '<=']``.
    """

    expressions: list[ExprNode]
    operators: list[str]
    var_name: str
    raw_text: str


# ============================================================================
# Normalisasi Teks Masukan (Pecahan, Pangkat, Akar, Simbol Unicode)
# ============================================================================

_SUPERSCRIPT_MAP = {
    "⁰": "0",
    "¹": "1",
    "²": "2",
    "³": "3",
    "⁴": "4",
    "⁵": "5",
    "⁶": "6",
    "⁷": "7",
    "⁸": "8",
    "⁹": "9",
    "⁻": "-",
    "⁺": "+",
}

_SUPERSCRIPT_PATTERN = re.compile(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+")
_UNICODE_ROOT_CALL_PATTERN = re.compile(r"([√∛∜])\s*\(")
_UNICODE_ROOT_ATOM_PATTERN = re.compile(
    r"([√∛∜])\s*([0-9]+(?:\.[0-9]+)?|[A-Za-z_][A-Za-z0-9_]*)"
)

_RESERVED_CONSTANTS = {"pi", "e"}
_KNOWN_FUNCTIONS = {
    "sqrt",
    "akar",
    "cbrt",
    "akar3",
    "root",
    "abs",
    "mutlak",
    "frac",
    "pecahan",
    "pangkat",
}


def normalize_input_text(text: str) -> str:
    """
    Menormalisasi simbol Unicode dan notasi alternatif agar mudah diparsing.

    Contoh:
    - ``≤``, ``≥`` -> ``<=``, ``>=``
    - ``x²`` -> ``x^(2)``
    - ``√x``, ``√(x+1)`` -> ``sqrt(x)``, ``sqrt(x+1)``
    - ``∛x`` -> ``cbrt(x)``
    """
    cleaned = text.strip()
    if not cleaned:
        return cleaned

    # Normalisasi tanda pertidaksamaan dan operator aritmetika Unicode
    replacements = {
        "≤": "<=",
        "≥": ">=",
        "＜": "<",
        "＞": ">",
        "−": "-",
        "–": "-",
        "—": "-",
        "×": "*",
        "·": "*",
        "⋅": "*",
        "÷": "/",
        "π": "pi",
        "**": "^",
    }
    for src, dst in replacements.items():
        cleaned = cleaned.replace(src, dst)

    # Ubah pangkat superskrip Unicode (misal x² atau x⁻¹) menjadi ^(eksponen)
    def _replace_sup(match: re.Match[str]) -> str:
        raw_sup = match.group(0)
        ascii_exp = "".join(_SUPERSCRIPT_MAP[ch] for ch in raw_sup)
        return f"^({ascii_exp})"

    cleaned = _SUPERSCRIPT_PATTERN.sub(_replace_sup, cleaned)

    # Ubah simbol akar Unicode: √, ∛, ∜
    # 1) √(...) -> sqrt(...) agar kurung bersarang seperti √(2(x+1)) aman
    # 2) √x atau √2 -> sqrt(x) atau sqrt(2)
    root_fn_map = {"√": "sqrt", "∛": "cbrt", "∜": "root4"}
    cleaned = _UNICODE_ROOT_CALL_PATTERN.sub(
        lambda m: f"{root_fn_map[m.group(1)]}(",
        cleaned,
    )
    cleaned = _UNICODE_ROOT_ATOM_PATTERN.sub(
        lambda m: f"{root_fn_map[m.group(1)]}({m.group(2)})",
        cleaned,
    )
    for sym in root_fn_map:
        if sym in cleaned:
            raise ParseError(
                f"Simbol akar '{sym}' harus diikuti angka, variabel, atau tanda kurung, "
                f"contoh: {sym}(x + 1) atau {sym}2."
            )

    return cleaned


# ============================================================================
# Pemisahan Ruas Pertidaksamaan
# ============================================================================

def split_inequality_parts(normalized: str) -> tuple[list[str], list[str]]:
    """
    Memisahkan string pertidaksamaan menjadi daftar ruas dan operator relasi.

    Mendukung: ``<``, ``<=``, ``>``, ``>=`` (termasuk berantai seperti
    ``-3 < 2x + 1 <= 7``).
    """
    parts: list[str] = []
    operators: list[str] = []
    buf: list[str] = []

    i = 0
    n = len(normalized)
    paren_depth = 0

    while i < n:
        ch = normalized[i]
        if ch == "(":
            paren_depth += 1
            buf.append(ch)
            i += 1
            continue
        if ch == ")":
            paren_depth = max(0, paren_depth - 1)
            buf.append(ch)
            i += 1
            continue

        # Deteksi operator relasi pada level teratas
        if paren_depth == 0:
            two_char = normalized[i : i + 2]
            if two_char in ("<=", ">="):
                parts.append("".join(buf).strip())
                operators.append(two_char)
                buf.clear()
                i += 2
                continue
            if two_char in ("=<", "=>"):
                suggestion = "<=" if two_char == "=<" else ">="
                raise ParseError(
                    f"Penulisan tanda '{two_char}' tidak baku. Gunakan '{suggestion}'."
                )
            if ch in ("<", ">"):
                parts.append("".join(buf).strip())
                operators.append(ch)
                buf.clear()
                i += 1
                continue
            if ch == "=":
                raise ParseError(
                    "Input menggunakan tanda '=' (persamaan), bukan pertidaksamaan. "
                    "Gunakan salah satu tanda: <, <= (≤), >, atau >= (≥)."
                )

        buf.append(ch)
        i += 1

    parts.append("".join(buf).strip())

    if not operators:
        raise ParseError(
            "Tidak ditemukan tanda pertidaksamaan (<, <=, >, >=). "
            "Contoh yang benar: 3x - 2 >= 4 atau |x - 2| < 3."
        )

    for idx, part in enumerate(parts):
        if not part:
            raise ParseError(
                f"Ruas pertidaksamaan ke-{idx + 1} kosong. "
                "Pastikan ada ekspresi di kedua sisi tanda pertidaksamaan."
            )

    return parts, operators


# ============================================================================
# Tokenizer & Disambiguasi Tanda Nilai Mutlak '|'
# ============================================================================

@dataclass(frozen=True)
class Token:
    """Satuan token leksikal dari sebuah ekspresi matematika."""

    kind: str  # NUMBER, IDENT, OP, LPAREN, RPAREN, PIPE, ABS_OPEN, ABS_CLOSE, COMMA
    value: str
    pos: int


def tokenize_expression(text: str) -> list[Token]:
    """Mengubah ekspresi satu ruas menjadi daftar token."""
    tokens: list[Token] = []
    i = 0
    n = len(text)

    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
            continue

        # Angka (integer atau desimal)
        if ch.isdigit() or (ch == "." and i + 1 < n and text[i + 1].isdigit()):
            start = i
            has_dot = ch == "."
            i += 1
            while i < n and (text[i].isdigit() or (text[i] == "." and not has_dot)):
                if text[i] == ".":
                    has_dot = True
                i += 1
            tokens.append(Token("NUMBER", text[start:i], start))
            continue

        # Pengenal: fungsi, konstanta, atau variabel
        if ch.isalpha() or ch == "_":
            start = i
            i += 1
            while i < n and (text[i].isalnum() or text[i] == "_"):
                i += 1
            word = text[start:i]
            tokens.extend(_split_identifier_if_needed(word, start))
            continue

        if ch in "+-*/^":
            tokens.append(Token("OP", ch, i))
            i += 1
            continue
        if ch == "(":
            tokens.append(Token("LPAREN", ch, i))
            i += 1
            continue
        if ch == ")":
            tokens.append(Token("RPAREN", ch, i))
            i += 1
            continue
        if ch == "|":
            tokens.append(Token("PIPE", ch, i))
            i += 1
            continue
        if ch == ",":
            tokens.append(Token("COMMA", ch, i))
            i += 1
            continue

        raise ParseError(
            f"Karakter '{ch}' pada posisi {i + 1} tidak dikenali dalam ekspresi '{text}'."
        )

    return tokens


def _split_identifier_if_needed(word: str, start_pos: int) -> list[Token]:
    """
    Memecah kata seperti ``x`` atau fungsi ``sqrt`` dengan tepat.

    Jika pengguna menulis nama fungsi terkenal atau konstanta ``pi``, pertahankan
    utuh. Namun jika pengguna menulis misal ``ax`` atau ``xy``, biarkan apa adanya
    agar validator variabel dapat memberi pesan yang jelas (atau memisah bila
    berawal dengan konstanta tidak ambigu seperti ``pix`` -> tidak dipecah agar
    tidak salah tafsir).
    """
    lowered = word.lower()
    if lowered in _KNOWN_FUNCTIONS or lowered in _RESERVED_CONSTANTS or lowered == "root4":
        return [Token("IDENT", lowered, start_pos)]

    # Kasus umum: variabel tunggal seperti x, t, p
    if len(word) == 1:
        return [Token("IDENT", word, start_pos)]

    # Contoh kasus pengguna menulis '2sqrt' sudah dipisah oleh angka di tokenizer;
    # kasus seperti 'xsqrt' jarang terjadi, namun pisahkan jika diakhiri nama fungsi
    for fn in sorted(_KNOWN_FUNCTIONS, key=len, reverse=True):
        if lowered.endswith(fn) and len(word) > len(fn):
            prefix = word[: len(word) - len(fn)]
            return [
                Token("IDENT", prefix, start_pos),
                Token("IDENT", fn, start_pos + len(prefix)),
            ]

    return [Token("IDENT", word, start_pos)]


def _is_value_end_token(tok: Optional[Token]) -> bool:
    """True jika token dapat mengakhiri sebuah nilai/sub-ekspresi."""
    if tok is None:
        return False
    if tok.kind in ("NUMBER", "RPAREN", "ABS_CLOSE"):
        return True
    if tok.kind == "IDENT":
        return tok.value not in _KNOWN_FUNCTIONS and tok.value != "root4"
    return False


def _is_value_start_token(tok: Optional[Token]) -> bool:
    """True jika token dapat memulai sebuah nilai/sub-ekspresi."""
    if tok is None:
        return False
    return tok.kind in ("NUMBER", "IDENT", "LPAREN", "ABS_OPEN", "PIPE")


def resolve_absolute_pipes(tokens: list[Token]) -> list[Token]:
    """
    Mengubah setiap token ``|`` menjadi ``ABS_OPEN`` atau ``ABS_CLOSE``.

    Mampu menangani harga mutlak majemuk (``|x - 1| + |x + 2|``), bersarang
    (``||x - 2| - 3|``), perkalian implisit (``2|x - 1|``, ``|2|x + 1| - 4|``),
    dan mutlak bersebelahan (``|x - 1||x + 2|``).
    """
    pipe_indices = [idx for idx, tok in enumerate(tokens) if tok.kind == "PIPE"]
    if not pipe_indices:
        return tokens

    if len(pipe_indices) % 2 != 0:
        raise ParseError(
            "Tanda nilai mutlak '|' tidak berpasangan (jumlah '|' ganjil). "
            "Periksa kembali tanda '|' pembuka dan penutup."
        )

    roles: list[str] = [tok.kind for tok in tokens]

    def backtrack(pos: int, open_depth: int) -> bool:
        if pos == len(tokens):
            return open_depth == 0

        tok = tokens[pos]
        if tok.kind != "PIPE":
            return backtrack(pos + 1, open_depth)

        prev_tok = Token(roles[pos - 1], tokens[pos - 1].value, tokens[pos - 1].pos) if pos > 0 else None
        next_tok = tokens[pos + 1] if pos + 1 < len(tokens) else None

        prev_is_val = _is_value_end_token(prev_tok)

        # Tentukan urutan kandidat peran (OPEN vs CLOSE) secara alami
        candidates: list[str] = []

        can_open = (
            prev_tok is None
            or prev_tok.kind in ("OP", "LPAREN", "ABS_OPEN", "COMMA")
            or prev_is_val  # perkalian implisit seperti 2|x| atau |x||y|
        )
        can_close = (
            open_depth > 0
            and prev_tok is not None
            and prev_tok.kind not in ("OP", "LPAREN", "ABS_OPEN", "COMMA")
        )

        # Jika sebelumnya bukan nilai (misal awal kalimat atau setelah '+', '('),
        # maka '|' hanya boleh menjadi pembuka.
        if not prev_is_val:
            if can_open:
                candidates = ["ABS_OPEN"]
        else:
            # Sebelumnya adalah nilai (misal angka atau ')' atau 'x').
            # Jika sesudahnya adalah operator biner (+, -, *, /, ^), ')', ',', atau akhir ekspresi,
            # maka '|' harus menutup mutlak yang sedang terbuka.
            next_stops_term = (
                next_tok is None
                or next_tok.kind in ("OP", "RPAREN", "COMMA")
            )
            if next_stops_term:
                if can_close:
                    candidates.append("ABS_CLOSE")
            elif next_tok is not None and next_tok.kind == "PIPE":
                # Contoh: |x||y| atau |x - |y|| -> tutup dulu bila terbuka, baru buka jika perlu
                if can_close:
                    candidates.append("ABS_CLOSE")
                if can_open:
                    candidates.append("ABS_OPEN")
            else:
                # Sesudah '|' adalah nilai atau '(' (misal |2|x + 1| - 4|).
                # Prioritaskan ABS_OPEN (perkalian implisit 2 * |...|), baru ABS_CLOSE sebagai cadangan.
                if can_open:
                    candidates.append("ABS_OPEN")
                if can_close:
                    candidates.append("ABS_CLOSE")

        for role in candidates:
            roles[pos] = role
            next_depth = open_depth + 1 if role == "ABS_OPEN" else open_depth - 1
            if backtrack(pos + 1, next_depth):
                return True

        roles[pos] = "PIPE"
        return False

    if not backtrack(0, 0):
        raise ParseError(
            "Susunan tanda nilai mutlak '|' tidak valid. "
            "Tips: gunakan tanda kurung atau tulis mutlak(...) jika ragu."
        )

    return [Token(roles[i], tok.value, tok.pos) for i, tok in enumerate(tokens)]


# ============================================================================
# Recursive-Descent Parser
# ============================================================================

class _ExpressionParser:
    """Parser rekursif menurun dengan prioritas operator matematika baku."""

    def __init__(self, tokens: list[Token], raw_expr: str) -> None:
        self.tokens = tokens
        self.raw_expr = raw_expr
        self.pos = 0

    def current(self) -> Optional[Token]:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def consume(self, expected_kind: Optional[str] = None) -> Token:
        tok = self.current()
        if tok is None:
            raise ParseError(f"Ekspresi '{self.raw_expr}' berakhir tidak lengkap.")
        if expected_kind is not None and tok.kind != expected_kind:
            raise ParseError(
                f"Diharapkan '{expected_kind}' tetapi ditemukan '{tok.value}' "
                f"dalam '{self.raw_expr}'."
            )
        self.pos += 1
        return tok

    def parse(self) -> ExprNode:
        node = self._parse_additive()
        if self.current() is not None:
            tok = self.current()
            raise ParseError(
                f"Token tak terduga '{tok.value}' pada posisi {tok.pos + 1} "
                f"dalam ekspresi '{self.raw_expr}'."
            )
        return node

    def _parse_additive(self) -> ExprNode:
        node = self._parse_multiplicative()
        while (tok := self.current()) is not None and tok.kind == "OP" and tok.value in ("+", "-"):
            self.consume()
            right = self._parse_multiplicative()
            node = BinOpNode(tok.value, node, right)
        return node

    def _parse_multiplicative(self) -> ExprNode:
        node = self._parse_unary()
        while (tok := self.current()) is not None:
            if tok.kind == "OP" and tok.value in ("*", "/"):
                self.consume()
                right = self._parse_unary()
                node = BinOpNode(tok.value, node, right)
            elif _is_value_start_token(tok):
                # Perkalian implisit: misal 3x, 2(x+1), (1/2)x, 2|x-1|, 3sqrt(2)
                right = self._parse_unary()
                node = BinOpNode("*", node, right)
            else:
                break
        return node

    def _parse_unary(self) -> ExprNode:
        tok = self.current()
        if tok is not None and tok.kind == "OP" and tok.value in ("+", "-"):
            self.consume()
            operand = self._parse_unary()
            return UnaryNode(tok.value, operand)
        return self._parse_power()

    def _parse_power(self) -> ExprNode:
        base = self._parse_primary()
        tok = self.current()
        if tok is not None and tok.kind == "OP" and tok.value == "^":
            self.consume()
            # Pangkat bersifat asosiatif kanan dan mengizinkan minus unary: 2^-1, x^2^3
            exponent = self._parse_unary()
            return BinOpNode("^", base, exponent)
        return base

    def _parse_primary(self) -> ExprNode:
        tok = self.current()
        if tok is None:
            raise ParseError(f"Diharapkan angka, variabel, atau kurung dalam '{self.raw_expr}'.")

        if tok.kind == "NUMBER":
            self.consume()
            return NumberNode(sp.Rational(tok.value), tok.value)

        if tok.kind == "LPAREN":
            self.consume("LPAREN")
            inner = self._parse_additive()
            if self.current() is None or self.current().kind != "RPAREN":
                raise ParseError(f"Tanda kurung '(' tidak ditutup dengan ')' pada '{self.raw_expr}'.")
            self.consume("RPAREN")
            return inner

        if tok.kind == "ABS_OPEN":
            self.consume("ABS_OPEN")
            inner = self._parse_additive()
            if self.current() is None or self.current().kind != "ABS_CLOSE":
                raise ParseError(f"Tanda nilai mutlak '|' tidak ditutup dengan benar pada '{self.raw_expr}'.")
            self.consume("ABS_CLOSE")
            return AbsNode(inner)

        if tok.kind == "IDENT":
            ident = tok.value
            next_tok = self.tokens[self.pos + 1] if self.pos + 1 < len(self.tokens) else None

            # Pemanggilan fungsi: sqrt(...), akar(...), frac(...), abs(...), dll.
            if ident in _KNOWN_FUNCTIONS or ident == "root4":
                if next_tok is None or next_tok.kind != "LPAREN":
                    raise ParseError(
                        f"Fungsi '{ident}' harus diikuti tanda kurung, contoh: {ident}(x + 1)."
                    )
                self.consume("IDENT")
                return self._parse_function_call(ident)

            if ident in _RESERVED_CONSTANTS:
                self.consume("IDENT")
                return ConstNode(ident)

            self.consume("IDENT")
            return VarNode(ident)

        raise ParseError(
            f"Token '{tok.value}' tidak dapat dipahami pada posisi {tok.pos + 1} "
            f"dalam '{self.raw_expr}'."
        )

    def _parse_function_call(self, fn_name: str) -> ExprNode:
        self.consume("LPAREN")
        args: list[ExprNode] = []

        if self.current() is not None and self.current().kind != "RPAREN":
            args.append(self._parse_additive())
            while self.current() is not None and self.current().kind == "COMMA":
                self.consume("COMMA")
                args.append(self._parse_additive())

        if self.current() is None or self.current().kind != "RPAREN":
            raise ParseError(f"Kurung fungsi '{fn_name}(...)' belum ditutup dengan ')'.")
        self.consume("RPAREN")

        if fn_name in ("sqrt",):
            _ensure_arg_count(fn_name, args, 1)
            return RootNode(args[0], 2)

        if fn_name in ("cbrt", "akar3"):
            _ensure_arg_count(fn_name, args, 1)
            return RootNode(args[0], 3)

        if fn_name == "root4":
            _ensure_arg_count("∜", args, 1)
            return RootNode(args[0], 4)

        if fn_name == "akar":
            if len(args) == 1:
                return RootNode(args[0], 2)
            if len(args) == 2:
                degree = _extract_root_degree(args[1], fn_name)
                return RootNode(args[0], degree)
            raise ParseError("Fungsi akar(...) menerima 1 argumen (akar kuadrat) atau 2 argumen akar(ekspresi, n).")

        if fn_name == "root":
            _ensure_arg_count("root", args, 2)
            degree = _extract_root_degree(args[1], fn_name)
            return RootNode(args[0], degree)

        if fn_name in ("abs", "mutlak"):
            _ensure_arg_count(fn_name, args, 1)
            return AbsNode(args[0])

        if fn_name in ("frac", "pecahan"):
            _ensure_arg_count(fn_name, args, 2)
            return BinOpNode("/", args[0], args[1])

        if fn_name == "pangkat":
            _ensure_arg_count(fn_name, args, 2)
            return BinOpNode("^", args[0], args[1])

        raise ParseError(f"Fungsi '{fn_name}' tidak dikenal.")


def _ensure_arg_count(fn_name: str, args: list[ExprNode], expected: int) -> None:
    if len(args) != expected:
        raise ParseError(
            f"Fungsi '{fn_name}' memerlukan {expected} argumen, tetapi menerima {len(args)}."
        )


def _extract_root_degree(node: ExprNode, fn_name: str) -> int:
    if isinstance(node, NumberNode) and node.value.is_Integer and int(node.value) >= 2:
        return int(node.value)
    raise ParseError(
        f"Derajat akar pada '{fn_name}(ekspresi, n)' harus berupa bilangan bulat >= 2."
    )


# ============================================================================
# Utilitas AST & Entry Point Parsing
# ============================================================================

def collect_variables(node: ExprNode) -> set[str]:
    """Mengumpulkan seluruh nama variabel yang muncul pada AST."""
    if isinstance(node, VarNode):
        return {node.name}
    if isinstance(node, UnaryNode):
        return collect_variables(node.operand)
    if isinstance(node, BinOpNode):
        return collect_variables(node.left) | collect_variables(node.right)
    if isinstance(node, AbsNode):
        return collect_variables(node.inner)
    if isinstance(node, RootNode):
        return collect_variables(node.radicand)
    return set()


def parse_expression(raw_expr: str) -> ExprNode:
    """Memparsing satu sisi ekspresi matematika menjadi ``ExprNode``."""
    normalized = normalize_input_text(raw_expr)
    tokens = tokenize_expression(normalized)
    resolved_tokens = resolve_absolute_pipes(tokens)
    parser = _ExpressionParser(resolved_tokens, raw_expr)
    return parser.parse()


def parse_inequality(raw_text: str) -> ParsedInequality:
    """
    Memparsing string pertidaksamaan lengkap (tunggal atau berantai).

    Contoh masukan valid:
    - ``3x - 2 >= 4``
    - ``|x - 2| < 3``
    - ``(1/2)x + sqrt(2) <= 3^2``
    - ``-3 < 2x + 1 <= 7``
    """
    if not raw_text or not raw_text.strip():
        raise ParseError("Masukan pertidaksamaan masih kosong.")

    normalized = normalize_input_text(raw_text)
    raw_parts, operators = split_inequality_parts(normalized)

    expressions: list[ExprNode] = []
    all_vars: set[str] = set()
    for part in raw_parts:
        tokens = tokenize_expression(part)
        resolved = resolve_absolute_pipes(tokens)
        node = _ExpressionParser(resolved, part).parse()
        expressions.append(node)
        all_vars |= collect_variables(node)

    if len(all_vars) > 1:
        var_list = ", ".join(sorted(all_vars))
        raise ParseError(
            f"Ditemukan lebih dari satu variabel ({var_list}). "
            "Aplikasi ini menyelesaikan pertidaksamaan satu variabel pada bilangan real."
        )

    var_name = next(iter(all_vars)) if all_vars else "x"
    return ParsedInequality(
        expressions=expressions,
        operators=operators,
        var_name=var_name,
        raw_text=raw_text.strip(),
    )
