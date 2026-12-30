"""Turns the generators' plain text math into LaTeX for the web page."""
from __future__ import annotations

import re

# Multi-/single-char -> LaTeX, applied inside a math run only (after tokenising, so
# the inserted spaces can't break word boundaries).
_SYMBOLS = {
    "·": r"\cdot ",
    "*": r"\cdot ",
    "%": r"\%",
    "×": r"\times ",
    "÷": r"\div ",
    "∩": r"\cap ",
    "∪": r"\cup ",
    "≤": r"\le ",
    "≥": r"\ge ",
    "≠": r"\ne ",
    "≈": r"\approx ",
    "∞": r"\infty ",
    "√": r"\sqrt ",
    "∈": r"\in ",
    "∉": r"\notin ",
    "⊆": r"\subseteq ",
    "→": r"\to ",
    "∑": r"\sum ",
    "∏": r"\prod ",
    "λ": r"\lambda ",
    "μ": r"\mu ",
    "σ": r"\sigma ",
    "π": r"\pi ",
    "ρ": r"\rho ",
    "θ": r"\theta ",
    "Φ": r"\Phi ",
    "α": r"\alpha ",
    "β": r"\beta ",
}

# A token with one of these characters is math. `+` and `-` are left out so hyphenated words are
# not treated as minus signs.
_OPS = set("*/^·×÷∩∪√∈∉⊆=≤≥≠<>")
_OPERATOR_ONLY = {"+", "-", "−", "=", "*", "/", "<", ">"}
_COMPARES = {"=", "<", ">", "≤", "≥", "≠", "≈"}
# A run is only wrapped if it actually contains an operator/grouping; a lone
# number or word is left as plain text rather than rendered as italic math.
_WRAP_TRIGGER = re.compile(r"[_=+\-*/^·×÷∩∪√∈∉⊆≤≥≠<>()]")
_SCRIPTED = re.compile(r"^[A-Za-z]_[\w(]")      # a_n, s_(n−k)
_PRIME = re.compile(r"^[A-Za-z]+'$")          # y', f'
_HYPHENATED = re.compile(r"^\d+-(\d+|[A-Za-z]+)$")  # 2-year, years 1-4
_WORD = re.compile(r"(?<![A-Za-z\\])([A-Za-z][a-z]{2,}|PMT|ln)(?![A-Za-z])")
_LONG_SCRIPT = re.compile(r"([\^_])(\d[\d.]+|[A-Za-z]{2,}|\d+[A-Za-z]+)")
_FUNC = re.compile(r"^[A-Za-z]+'?\([^)]*\)$")  # y(t), P(A), f'(x), μ(2)


# In "6!" and "(n−k)!" the mark is a factorial.
_TRAILING_PUNCT = re.compile(r"(?:[.,;:?]|(?<![\d)])!)+$")


def _core(tok: str) -> str:
    return _TRAILING_PUNCT.sub("", tok.strip()).lstrip(".,;:?!")


def _is_math(tok: str) -> bool:
    c = _core(tok)
    if not c or _HYPHENATED.match(c):
        return False
    if c in _OPERATOR_ONLY:
        return True
    if any(ch.isdigit() for ch in c):
        return True
    if any(ch in _OPS for ch in c):
        return True
    if _SCRIPTED.match(c) or _PRIME.match(c) or _FUNC.match(c):
        return True
    return False


def _to_latex(expr: str) -> str:
    # Escape set braces first, because KaTeX reads bare ones as grouping and hides them.
    expr = expr.replace("{", r"\{").replace("}", r"\}")
    expr = re.sub(r"([\^_])\(([^()]*)\)", r"\1{\2}", expr)  # e^(-0.32·t) -> e^{-0.32·t}
    expr = _LONG_SCRIPT.sub(r"\1{\2}", expr)  # v^10 -> v^{10}, or only the 1 is raised
    expr = _WORD.sub(r"\\mathrm{\1}", expr)
    for sym, rep in _SYMBOLS.items():
        expr = expr.replace(sym, rep)
    return re.sub(r"\s+", " ", expr).strip()


_OPENERS = "([{"
_CLOSERS = ")]}"


def _join_bracketed(tokens: list[str]) -> list[str]:
    """Join tokens that sit inside an unclosed bracket, such as P(A ∩ B)."""
    out: list[str] = []
    buf: list[str] = []
    depth = 0
    for tok in tokens:
        depth += sum(tok.count(c) for c in _OPENERS)
        depth -= sum(tok.count(c) for c in _CLOSERS)
        if buf or depth > 0:
            buf.append(tok)
            if depth <= 0:
                out.append(" ".join(buf))
                buf.clear()
                depth = 0
        else:
            out.append(tok)
    out.extend(buf)  # never closed: leave the tokens untouched
    return out


def latexify(text: str) -> str:
    """Wrap the math fragments of a mixed prose/math string in ``$...$`` LaTeX."""
    if not text:
        return text
    text = re.sub(r"\$(?=\d)", r"\\$", text)  # keep currency literal, not a delimiter

    tokens = _join_bracketed(text.split(" "))
    out: list[str] = []
    buf: list[str] = []

    def flush() -> None:
        if not buf:
            return
        raw = " ".join(_core(t) for t in buf)
        # A single bare number/word with no operator: leave it untouched as text.
        if len(buf) == 1 and not _WRAP_TRIGGER.search(raw):
            out.append(buf[0])
            buf.clear()
            return
        m = _TRAILING_PUNCT.search(buf[-1])
        trail = m.group(0) if m else ""
        body = _to_latex(raw)
        out.append(f"${body}${trail}" if body else trail)
        buf.clear()

    for i, tok in enumerate(tokens):
        # In "x > 0", x belongs to the formula.
        following = tokens[i + 1] if i + 1 < len(tokens) else ""
        names_value = len(tok) == 1 and tok.isalpha() and following in _COMPARES
        if names_value or _is_math(tok):
            buf.append(tok)
            # Punctuation ends a piece of math. Otherwise "P(X=1) = 0.2, P(X=2) = 0.4" becomes
            # one run and loses its comma.
            if _TRAILING_PUNCT.search(tok):
                flush()
        else:
            flush()
            out.append(tok)
    flush()
    return " ".join(out)
