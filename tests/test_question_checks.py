"""Checks run over every question type, with many seeds each."""
import json
import re
from pathlib import Path

import pytest

import engine.subjects  # noqa: F401  (registers generators + solvers)
from engine import service
from engine.config import TYPED_REL_TOLERANCE
from engine.db import dao
from engine.generation.base import asked_decimals, generate
from engine.grading import format_answer, grade_answer, typed_tolerance

SUBJECTS = Path(__file__).resolve().parents[1] / "data" / "subjects"
ASKS_PROBABILITY = re.compile(r"(find|compute|what is) (the probability|p\()", re.I)


def _question_types() -> list[tuple[str, str, dict]]:
    types = {}
    for path in SUBJECTS.glob("*/concept_graph.seed.json"):
        for value in json.loads(path.read_text()).values():
            for concept in value if isinstance(value, list) else []:
                spec = concept.get("generator")
                for ask in spec["params"]["ask"] if spec else []:
                    types[spec["kind"], ask] = spec["params"]
    return [(kind, ask, params) for (kind, ask), params in sorted(types.items())]


def _passes(typed: str, problem) -> bool:
    key = format_answer(problem.correct_answer)
    tolerance = typed_tolerance(
        key, problem.tolerance, TYPED_REL_TOLERANCE,
        rounded="round" in problem.statement.lower(),
    )
    return grade_answer(typed, key, tolerance, problem.mistakes)


@pytest.mark.parametrize("kind, ask, params", _question_types())
def test_every_question_type(kind, ask, params):
    for seed in range(40):
        problem = generate(kind, ask, params, seed)
        answer = problem.correct_answer
        if ASKS_PROBABILITY.search(problem.statement) and kind != "population":  # P(2) is a size
            assert 0 <= answer <= 1, problem.statement
        asked = asked_decimals(problem.statement)
        places = 3 if asked is None else asked
        if abs(answer) >= 0.01:  # smaller answers need more digits than three
            assert _passes(f"{answer:.{places}f}", problem), problem.statement
        for wrong in problem.mistakes:
            assert not _passes(f"{wrong:.{places + 3}f}", problem), (problem.statement, wrong)


@pytest.mark.parametrize("kind", ["set_inclusion_exclusion", "addition_rule"])
def test_a_union_is_never_certain_or_impossible(kind):
    for seed in range(1000):
        p = generate(kind, "union_prob", {"ask": ["union_prob"]}, seed).params
        assert 0.05 <= p["pab"] <= min(p["pa"], p["pb"])
        assert p["pa"] + p["pb"] - p["pab"] <= 0.981


def _steps(kind: str, ask: str, params: dict | None = None):
    problem = generate(kind, ask, {"ask": [ask], **(params or {})}, 7)
    return problem, " ".join(problem.explain)


def test_exactly_one_takes_the_overlap_away_twice():
    problem, steps = _steps("addition_rule", "either_or")
    assert f"2 × {problem.params['pab']:g}" in steps and "exclusive" not in steps


def test_neither_starts_from_the_union():
    problem, steps = _steps("set_inclusion_exclusion", "complement_prob")
    p = problem.params
    assert f"1 − {round(p['pa'] + p['pb'] - p['pab'], 4):g}" in steps


def test_b_without_a_is_explained_as_b_without_a():
    problem, steps = _steps("set_counting", "difference")
    assert "B − A" in problem.statement or "B \\ A" in problem.statement
    assert "in B and not in A" in steps


def test_monthly_payments_are_a_share_of_the_year():
    problem, steps = _steps("fm_annuity", "mthly")
    p = problem.params
    assert f"{p['pmt']:g}/{p['m']}" in steps


def test_euler_uses_the_equation_that_was_asked():
    problem, steps = _steps("euler_method", "two_step")
    p = problem.params
    assert f"{p['a']:g}x" in steps
    y1 = p["y0"] * (1 + p["h"] * p["b"])
    assert f"({round(p['b'] * p['y0'], 4):g}) = {round(y1, 4):g}" in steps


@pytest.mark.parametrize("typed, right", [("15", True), ("15.1", False), ("14.9", False)])
def test_a_count_has_to_match(typed, right):
    tolerance = typed_tolerance("15.000", 0.5, 0.01, rounded=False)
    assert grade_answer(typed, "15.000", tolerance) is right


def test_a_worked_example_is_never_the_question_itself(db):
    concept = dao.get_concept("diffeq.cauchy_euler")
    for _ in range(60):
        item = service.build_item(concept, None, stage="paired")
        assert item.example_statement != item.question


@pytest.mark.parametrize("kind,ask,params", [
    ("binomial", "cdf_ge", {"n": [5, 25], "p": [0.1, 0.9]}),
    ("poisson", "cdf_ge", {"lam": [0.5, 8.0]}),
    ("order_statistics", "min_max_prob", {"n": [2, 6]}),
])
def test_a_probability_question_is_never_nearly_certain(kind, ask, params):
    for seed in range(200):
        problem = generate(kind, ask, params, seed)
        assert 0.005 <= problem.correct_answer <= 0.995
        assert problem.seed == seed
        assert generate(kind, ask, params, seed).statement == problem.statement
