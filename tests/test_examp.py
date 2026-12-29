"""Port sanity for Exam P: every generator's answer is in its choices and has a
worked solution, across many seeds. Drives directly off the seeded concept graph.
"""
import json
import re
from pathlib import Path

import pytest

import engine.subjects  # noqa: F401  (registers Exam P generators + solvers)
from engine.feedback.solve import worked_solution
from engine.generation.base import generate
from engine.subjects.examp.solve import solve as _solved

GRAPH = json.loads(
    Path("data/subjects/examp/concept_graph.seed.json").read_text()
)
CASES = [
    (c["generator"]["kind"], ask, c["generator"]["params"])
    for c in GRAPH["concepts"]
    for ask in c["generator"]["params"]["ask"]
]


def _owns_its_solution(kind: str, ask: str, params: dict) -> bool:
    """Whether this (kind, ask) builds its own worked solution."""
    return bool(generate(kind, ask, params, 0).explain)


def test_all_concepts_are_generators():
    assert len(GRAPH["concepts"]) >= 44
    assert all("generator" in c for c in GRAPH["concepts"])


@pytest.mark.parametrize("kind,ask,params", CASES)
def test_answer_in_choices_and_has_worked_solution(kind, ask, params):
    for seed in range(12):
        problem = generate(kind, ask, params, seed)
        if problem.choices is not None:
            assert f"{problem.correct_answer:.3f}" in problem.choices
        assert problem.explain or worked_solution(kind, ask, problem.params), (
            f"{kind}:{ask} has neither its own solution nor a registry entry"
        )


# "Find P(X = 3)" is fine, but "Find Var(X) = E[X²] − (E[X])²" gives the method away. Only a
# right-hand side made of symbols counts.
LEAKS = re.compile(
    r"\busing\b|\bvia\b|\brecall\b|\bverify\b|note that|\bhint\b|\bformula\b"
    r"|\bi\.e\.\b|\bstandardize\b|\bmemoryless\b|\btower\b|law of total"
    r"|change-of-variables|CDF method|\bBayes\b|Chebyshev|Markov|\bCLT\b"
    r"|triangular|=\s*(E\[|Var\(|Cov\(|S\(|M'|C\(|P\(\d|θ/|1 - \[|αθ)",
    re.I,
)


@pytest.mark.parametrize("kind,ask,params", CASES)
def test_statement_gives_no_method_away(kind, ask, params):
    """A question says what is given and what to find, not how to find it."""
    for seed in range(6):
        statement = generate(kind, ask, params, seed).statement
        found = LEAKS.search(statement)
        assert not found, f"{kind}:{ask} hands over '{found.group()}'; {statement}"


@pytest.mark.parametrize("kind,ask,params", CASES)
def test_solver_answer_matches_the_graded_key(kind, ask, params):
    """The worked solution must reach the same number as the graded answer."""
    if _owns_its_solution(kind, ask, params):
        pytest.skip("owns its worked solution; nothing to diverge from")
    for seed in range(12):
        problem = generate(kind, ask, params, seed)
        solved = _solved(kind, ask, problem.params)
        assert solved.answer == pytest.approx(problem.correct_answer, rel=1e-3, abs=1e-3), (
            f"{kind}:{ask} seed={seed}; solver says {solved.answer}, "
            f"key is {problem.correct_answer}"
        )
