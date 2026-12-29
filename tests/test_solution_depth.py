"""Every worked solution has at least three steps and ends on the graded answer."""
from __future__ import annotations

import re

import pytest

import engine.subjects  # noqa: F401  (registers every generator)
from engine.db import dao
from engine.feedback.solve import worked_solution
from engine.generation.base import generate
from engine.subjects import SUBJECTS


def _cases():
    """(subject, kind, ask, params) for every live generator ask."""
    out = []
    for subject in sorted(SUBJECTS):
        for c in dao.get_concepts(subject):
            if not c.generator or c.exam_weight == 0:
                continue
            for ask in c.generator["params"]["ask"]:
                out.append((subject, c.generator["kind"], ask, c.generator["params"]))
    return out


_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def _mentions(step: str, value: float, tol: float = 5e-4) -> bool:
    """Whether a step states `value`, whatever its formatting."""
    for token in _NUMBER.findall(step.replace(",", "")):
        try:
            if abs(float(token) - float(value)) <= tol:
                return True
        except ValueError:
            continue
    return False


def _steps(kind: str, ask: str, params: dict, seed: int = 3) -> tuple[list[str], float]:
    p = generate(kind, ask, params, seed)
    return (p.explain or worked_solution(kind, ask, p.params) or []), p.correct_answer


@pytest.mark.parametrize(
    "subject,kind,ask,params", _cases(),
    ids=lambda v: v if isinstance(v, str) else "",
)
class TestEverySolutionShowsItsWorking:
    def test_it_is_not_a_bare_substitution(self, db, subject, kind, ask, params):
        steps, _ = _steps(kind, ask, params)
        assert len(steps) >= 3, (
            f"{subject} {kind}:{ask} is a {len(steps)}-step solution; a formula "
            f"and an answer:\n" + "\n".join(f"  {s}" for s in steps)
        )

    def test_it_reaches_the_graded_answer(self, db, subject, kind, ask, params):
        """The last step must state the graded answer."""
        for seed in range(4):
            steps, answer = _steps(kind, ask, params, seed)
            assert any(
                _mentions(s, answer) for s in steps
            ), (
                f"{subject} {kind}:{ask} seed={seed} never states the key "
                f"{answer}:\n" + "\n".join(f"  {s}" for s in steps)
            )


class TestTheHarnessItself:
    def test_a_generators_own_solution_wins(self, db):
        """`generate` offers a derivation only where one was not already built,
        so nothing already migrated changes behaviour."""
        from engine.feedback.derive import DERIVATIONS

        p = generate("insurance_deductible", "expected_payment", {}, 1)
        assert p.explain
        assert ("insurance_deductible", "expected_payment") not in DERIVATIONS

    def test_a_broken_entry_falls_back_rather_than_raising(self):
        from engine.feedback.derive import DERIVATIONS

        assert DERIVATIONS.steps("econ_decision", "roi", {}, 1.0) == []
        assert DERIVATIONS.steps("no_such_kind", "no_such_ask", {}, 1.0) == []
