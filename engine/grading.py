"""Checks an answer, then works out the FSRS grade from correctness and response time."""
from __future__ import annotations

import re
from collections.abc import Iterable

from engine.config import GRADE_FAST_MS, GRADE_SLOW_MS

#: Below this, the usual tolerance of 0.001 is too wide: 0 would be right for 0.0004.
SMALL_ANSWER = 0.01
SMALL_REL_TOLERANCE = 0.05

EXACT_TOLERANCE = 1e-3

_THOUSANDS = re.compile(r"-?\d{1,3}(,\d{3})+(\.\d*)?")
_FRACTION = re.compile(r"(-?\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)")


def format_answer(value: float) -> str:
    """The answer with at least three decimals, and up to six when the generator gives more."""
    whole, decimals = f"{value:.6f}".split(".")
    return f"{whole}.{decimals.rstrip('0').ljust(3, '0')}"


def typed_tolerance(correct: str, tolerance: float, relative: float, rounded: bool = True) -> float:
    """How far a typed number may be from the key.

    With `rounded` False the question did not ask for rounding, so a whole number is a count
    and has to match.
    """
    try:
        size = abs(float(correct))
    except ValueError:
        return tolerance
    if not rounded and size.is_integer():
        return min(tolerance, EXACT_TOLERANCE)
    if 0 < size < SMALL_ANSWER:
        last_digit = 10.0 ** -len(correct.partition(".")[2])
        return max(size * SMALL_REL_TOLERANCE, last_digit / 2)
    return max(tolerance, size * relative)


def typed_values(text: str) -> list[float]:
    """The numbers a typed answer could mean, with 1,234.5, $20, 3/8 and 37.5% understood.

    A percent gives two values, because some questions ask for 0.375 and some for 37.5.
    """
    text = text.strip().replace("−", "-").replace("$", "")
    percent = text.endswith("%")
    text = text.removesuffix("%").strip()
    if _THOUSANDS.fullmatch(text):
        text = text.replace(",", "")
    try:
        if fraction := _FRACTION.fullmatch(text):
            value = float(fraction[1]) / float(fraction[2])
        else:
            value = float(text)
    except (ValueError, ZeroDivisionError):
        return []
    return [value / 100, value] if percent else [value]


def grade_answer(
    user_answer: str,
    correct_answer: str,
    tolerance: float = 1e-5,
    mistakes: Iterable[float] = (),
) -> bool:
    """True when the user's answer matches: exact string, or numeric within tolerance.

    A number that is closer to a known mistake than to the key is wrong, however close it is.
    """
    if user_answer.strip() == correct_answer.strip():
        return True
    try:
        correct = float(correct_answer)
    except ValueError:
        return False
    for value in typed_values(user_answer):
        off = abs(value - correct)
        if off <= tolerance and all(off <= abs(value - wrong) for wrong in mistakes):
            return True
    return False


def derive_grade(
    is_correct: bool,
    elapsed_ms: int,
    fast_ms: int = GRADE_FAST_MS,
    slow_ms: int = GRADE_SLOW_MS,
) -> int:
    """Turn correctness and time into an FSRS rating (1 Again, 2 Hard, 3 Good, 4 Easy)."""
    if not is_correct:
        return 1
    if elapsed_ms > 0 and elapsed_ms <= fast_ms:
        return 4
    if elapsed_ms >= slow_ms:
        return 2
    return 3
