"""Problem generators:

the Problem dataclass, the registry, and helpers for multiple choice options.
"""
from __future__ import annotations

import re
import secrets
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np


def asked_decimals(statement: str) -> int | None:
    """The number of decimals the question asks for, if it says."""
    asked = re.search(r"[Rr]ound to (\d) decimal", statement)
    return int(asked[1]) if asked else None


class Choices(list):
    """The options, plus the ones that come from a known wrong method."""

    mistakes: tuple[float, ...] = ()


@dataclass
class Problem:
    """A generated problem.

    `params` holds every number needed to rebuild it, and `explain` its worked solution.
    """

    kind: str
    ask: str
    statement: str
    correct_answer: float
    choices: list[str] | None  # None for free-response numeric
    tolerance: float = 1e-3
    params: dict = field(default_factory=dict)
    seed: int = 0
    explain: list[str] = field(default_factory=list)

    @property
    def mistakes(self) -> tuple[float, ...]:
        """What the wrong methods for this question give, where rounding can tell them apart."""
        asked = asked_decimals(self.statement)
        gap = 1.5 * 10.0 ** -(3 if asked is None else asked)
        wrongs = getattr(self.choices, "mistakes", ())
        return tuple(w for w in wrongs if abs(w - self.correct_answer) > gap)


_generators: dict[str, Callable] = {}


def register(kind: str) -> Callable:
    """Decorator registering a generator under `kind`. Raises if the kind is already taken."""
    def decorator(fn: Callable) -> Callable:
        existing = _generators.get(kind)
        if existing is not None and existing is not fn:
            raise ValueError(
                f"generator kind '{kind}' is already registered by "
                f"{existing.__module__}; kinds are global, so pick a distinct name "
                f"(tried to register {fn.__module__})"
            )
        _generators[kind] = fn
        return fn
    return decorator


_ASKS_PROBABILITY = re.compile(r"(Find|Calculate) (P\([^)]*[A-Z<>≤≥]|the probability)")


def _too_obvious(problem: Problem) -> bool:
    asks_probability = _ASKS_PROBABILITY.search(problem.statement)
    return bool(asks_probability) and not 0.005 <= problem.correct_answer <= 0.995


def generate(kind: str, ask: str, params: dict, seed: int) -> Problem:
    """Run the generator registered for `kind`, and attach a derivation if it did not build its
    own.
    """
    fn = _generators.get(kind)
    if fn is None:
        raise ValueError(f"No generator registered for kind '{kind}'")
    problem = fn(ask, params, seed)
    # Random numbers can make an event nearly certain or nearly impossible, and then every wrong
    # method rounds to the right answer. The new seeds come from the old one, so the same seed
    # still rebuilds the same question.
    for attempt in range(1, 40):
        if not _too_obvious(problem):
            break
        problem = fn(ask, params, seed + attempt * 2**32)
    problem.seed = seed
    if not problem.explain:
        from engine.feedback.derive import DERIVATIONS
        problem.explain = DERIVATIONS.steps(
            kind, problem.ask, problem.params, problem.correct_answer
        )
    return problem


def pick_ask(ask_list: list[str]) -> str:
    """Pick an ask type uniformly at random; the choice is logged via the kind."""
    return str(np.random.default_rng().choice(ask_list))


def make_mc_choices(
    correct: float,
    wrongs: list[float],
    rng: np.random.Generator,
    decimals: int = 3,
) -> list[str]:
    """Combine the correct answer with up to 3 distinct distractors into 4 shuffled choices."""
    def fmt(x: float) -> str:
        return f"{x:.{decimals}f}"

    target = fmt(correct)
    candidates: list[str] = []
    for w in wrongs:
        s = fmt(w)
        if s != target and s not in candidates:
            candidates.append(s)
        if len(candidates) == 3:
            break

    scale = max(abs(correct), 0.1)
    attempts = 0
    while len(candidates) < 3 and attempts < 200:
        perturbed = correct + rng.uniform(-0.6, 0.6) * scale
        s = fmt(perturbed)
        if s != target and s not in candidates:
            candidates.append(s)
        attempts += 1

    options = [target, *candidates[:3]]
    order = rng.permutation(len(options))
    choices = Choices(options[i] for i in order)
    choices.mistakes = tuple(float(w) for w in wrongs if fmt(w) != target)
    return choices


def make_int_choices(
    correct: int,
    rng: np.random.Generator,
    lo: int = 0,
    hi: int = 8,
    prefer: tuple[int, ...] = (),
) -> list[str]:
    """Four different whole-number options (including `correct`), formatted like the answer."""
    options = [correct]
    for wrong in prefer:
        if wrong not in options and len(options) < 4:
            options.append(wrong)
    guard = 0
    while len(options) < 4 and guard < 300:
        guard += 1
        candidate = int(rng.integers(lo, hi + 1))
        if candidate not in options:
            options.append(candidate)
    rng.shuffle(options)
    choices = Choices(f"{value:.3f}" for value in options)
    choices.mistakes = tuple(float(wrong) for wrong in prefer if wrong != correct)
    return choices


def random_seed() -> int:
    return secrets.randbelow(2**31)
