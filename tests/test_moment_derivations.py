"""Mean and variance must be *derived*, not asserted.

The failure this pins: `E[X] = 1/λ = 1/2.84 = 0.3521` is a correct solution that
teaches nothing, and the app could not see the problem — a short solution is not a
wrong one, so nothing failed. The learner had to search the web mid-session to
find where 1/λ comes from.

So a moment's solution must show the integral or the sum it came from, and every
distribution the syllabus names must actually offer both moments to ask about.
"""
from __future__ import annotations

import pytest
from scipy import stats

import engine.subjects  # noqa: F401  (registers the generators)
from engine.db import dao
from engine.generation.base import generate
from engine.subjects.examp.moments import DERIVATIONS, derivation

#: Distributions the syllabus names, by generator kind.
NAMED = [
    "bernoulli", "binomial", "geometric", "negbinomial", "poisson",
    "hypergeometric", "discrete_uniform", "beta", "exponential", "gamma",
    "normal", "continuous_uniform",
]

#: Marks of an actual derivation rather than a restated formula.
WORKING = ("∫", "Σ", "parts", "E[X²]", "E[X(X−1)]", "condition", "Condition",
           "independent", "symmetric", "two-term", "X² = X", "definition",
           "normalising", "correction")


class TestEveryNamedDistributionOffersBothMoments:
    @pytest.mark.parametrize("kind", NAMED)
    def test_mean_and_variance_are_both_derivable(self, kind):
        assert (kind, "mean") in DERIVATIONS, f"{kind} has no mean derivation"
        assert (kind, "variance") in DERIVATIONS, f"{kind} has no variance derivation"

    @pytest.mark.parametrize("kind", NAMED)
    def test_the_concept_actually_asks_for_them(self, db, kind):
        """A derivation nobody can reach is not coverage. Exponential had a mean
        ask and no variance ask, so its variance was unreachable."""
        concept = next(
            (c for c in dao.get_concepts("examp")
             if c.generator and c.generator["kind"] == kind), None
        )
        if concept is None or concept.exam_weight == 0:
            pytest.skip(f"{kind} is not a live Exam P concept")
        asks = set(concept.generator["params"]["ask"])
        if kind == "normal":
            pytest.skip("mean and variance are the Normal's own parameters")
        assert {"mean", "variance"} <= asks, f"{kind} asks only {sorted(asks)}"


class TestSolutionsShowTheirWorking:
    @pytest.mark.parametrize("kind", NAMED)
    @pytest.mark.parametrize("ask", ["mean", "variance"])
    def test_the_derivation_is_more_than_a_substitution(self, db, kind, ask):
        concept = next(
            (c for c in dao.get_concepts("examp")
             if c.generator and c.generator["kind"] == kind), None
        )
        if concept is None:
            pytest.skip(f"{kind} absent")
        params = concept.generator["params"]
        if ask not in params["ask"]:
            pytest.skip(f"{kind} has no {ask} ask")
        problem = generate(kind, ask, params, 5)
        steps = problem.explain
        assert len(steps) >= 3, f"{kind}:{ask} is still a bare substitution: {steps}"
        joined = " ".join(steps)
        assert any(w in joined for w in WORKING), (
            f"{kind}:{ask} states a formula without showing where it comes from:\n"
            + "\n".join(steps)
        )

    @pytest.mark.parametrize("kind", NAMED)
    @pytest.mark.parametrize("ask", ["mean", "variance"])
    def test_the_final_step_reaches_the_graded_answer(self, db, kind, ask):
        """A derivation that ends somewhere other than the key is worse than none."""
        concept = next(
            (c for c in dao.get_concepts("examp")
             if c.generator and c.generator["kind"] == kind), None
        )
        if concept is None:
            pytest.skip(f"{kind} absent")
        params = concept.generator["params"]
        if ask not in params["ask"]:
            pytest.skip(f"{kind} has no {ask} ask")
        for seed in range(6):
            p = generate(kind, ask, params, seed)
            tail = " ".join(p.explain[-2:])
            assert str(p.correct_answer) in tail, (
                f"{kind}:{ask} seed={seed} ends on {p.explain[-1]!r}, "
                f"key is {p.correct_answer}"
            )


class TestTheAnswerIsAttachedToTheRightQuantity:
    """A derivation may end with a remark, and a remark often contains an "=".

    Patching "the last line containing =" once turned the exponential's closing
    note into `SD(X) = 1/λ = 0.124` while 0.124 was the *variance* — a solution
    that is confidently wrong about the thing the learner came to understand.
    """

    @pytest.mark.parametrize("kind", NAMED)
    @pytest.mark.parametrize("ask", ["mean", "variance"])
    def test_the_key_appears_on_a_line_naming_the_right_quantity(self, db, kind, ask):
        concept = next(
            (c for c in dao.get_concepts("examp")
             if c.generator and c.generator["kind"] == kind), None
        )
        if concept is None:
            pytest.skip(f"{kind} absent")
        params = concept.generator["params"]
        if ask not in params["ask"]:
            pytest.skip(f"{kind} has no {ask} ask")
        for seed in range(6):
            p = generate(kind, ask, params, seed)
            key = str(p.correct_answer)
            carrying = [s for s in p.explain if key in s]
            assert carrying, f"{kind}:{ask} never states {key}"
            # No line may attach the key to the *other* moment's name.
            forbidden = "SD(" if ask == "variance" else "Var("
            for line in carrying:
                assert forbidden not in line, (
                    f"{kind}:{ask} seed={seed} attaches {key} to {forbidden}: {line}"
                )

    @pytest.mark.parametrize("seed", range(10))
    def test_the_exponential_sd_note_quotes_the_sd(self, seed):
        """The specific regression."""
        p = generate("exponential", "variance", {"lam": [0.2, 3.0]}, seed)
        note = next(s for s in p.explain if "SD(X)" in s)
        sd = (1 / p.params["lam"])
        assert f"{sd:.4f}".rstrip("0").rstrip(".") in note
        assert str(p.correct_answer) not in note


class TestTheNewVarianceKeysAreRight:
    """The four asks that did not exist before, against scipy."""

    @pytest.mark.parametrize("seed", range(15))
    def test_exponential(self, seed):
        p = generate("exponential", "variance", {"lam": [0.2, 3.0]}, seed)
        assert p.correct_answer == pytest.approx(
            stats.expon(scale=1 / p.params["lam"]).var(), abs=5e-4)

    @pytest.mark.parametrize("seed", range(15))
    def test_poisson(self, seed):
        p = generate("poisson", "variance", {"lam": [0.5, 8.0]}, seed)
        assert p.correct_answer == pytest.approx(
            stats.poisson(mu=p.params["lam"]).var(), abs=5e-4)

    @pytest.mark.parametrize("seed", range(15))
    def test_beta(self, seed):
        p = generate("beta", "variance", {"alpha": [1, 5], "beta": [1, 5]}, seed)
        assert p.correct_answer == pytest.approx(
            stats.beta(a=p.params["alpha"], b=p.params["beta"]).var(), abs=5e-4)

    @pytest.mark.parametrize("seed", range(15))
    def test_hypergeometric(self, seed):
        p = generate("hypergeometric", "variance",
                     {"N": [10, 40], "K": [3, 20], "n": [2, 8]}, seed)
        q = p.params
        assert p.correct_answer == pytest.approx(
            stats.hypergeom(M=q["N"], n=q["K"], N=q["n"]).var(), abs=5e-4)


class TestDerivationsNeverBreakTheQuestion:
    def test_a_missing_parameter_falls_back_rather_than_raising(self):
        """Content bugs must not take down the item they explain — an empty
        explanation falls back to the legacy registry."""
        assert derivation("exponential", "mean", {}) == []
        assert derivation("nonsense", "mean", {"lam": 1}) == []
