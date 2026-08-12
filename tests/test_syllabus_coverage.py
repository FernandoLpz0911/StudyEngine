"""The Exam P concept graph against the SOA syllabus, in both directions.

Checked once by hand is worth little — the graph drifts. This pins it:

  * every lettered learning outcome has at least one live concept behind it, so a
    topic cannot be silently dropped;
  * every live concept answers to some outcome, so material that cannot be
    examined cannot silently creep back in and start consuming study days.

Source: SOA Exam P syllabus (May 2026), plus the official sample questions and
solutions. Where the two disagree with intuition, they win — lognormal, Pareto and
Weibull appear in neither, and chi-square and moment generating functions are
excluded by name.
"""
from __future__ import annotations

import pytest

import engine.subjects  # noqa: F401  (registers the generators)
from engine.db import dao

#: Learning outcome -> the concepts that answer it. Lettered exactly as the
#: syllabus letters them, so a future syllabus diff maps straight onto this table.
OUTCOMES: dict[str, list[str]] = {
    "1a set functions, Venn diagrams, sample space, axioms": ["gp.set_theory",
                                                              "gp.axioms"],
    "1b combinatorics": ["gp.combinatorics", "gp.counting_prob"],
    "1c independence": ["gp.independence"],
    "1d mutually exclusive events": ["gp.axioms"],
    "1e addition and multiplication rules": ["gp.axioms"],
    "1f conditional probability": ["gp.conditional"],
    "1g Bayes and the law of total probability": ["gp.bayes"],
    "2a probability, random variables, pdf, cdf": ["uv.rv_basics"],
    "2b conditional probabilities": ["gp.conditional"],
    "2c expected values and moments": ["uv.expectation", "uv.moments"],
    "2c mode": ["uv.mode"],
    "2c median and percentiles": ["uv.percentiles"],
    "2d variance and standard deviation": ["uv.variance"],
    "2d coefficient of variation": ["uv.coefficient_of_variation"],
    "2e insurance payment: deductible, coinsurance, limits, inflation": [
        "uv.deductible", "uv.policy_limit", "uv.coinsurance_inflation",
    ],
    "2f moments of the loss and the payment variable": ["uv.deductible"],
    "3a joint pmf and joint cdf (discrete)": ["mv.joint"],
    "3b conditional and marginal (discrete)": ["mv.marginal", "mv.conditional_dist"],
    "3c moments of joint, conditional, marginal": ["mv.expectation_joint",
                                                   "mv.conditional_expectation"],
    "3d variance and sd, conditional and marginal": ["mv.double_expectation_variance"],
    "3e covariance and correlation": ["mv.covariance", "mv.correlation"],
    "3f order statistics": ["mv.order_statistics"],
    "3g probabilities for linear combinations": ["mv.sums"],
    "3h moments of linear combinations": ["mv.sums"],
    "3i Central Limit Theorem": ["mv.clt"],
}

#: Named in the Topic 2 learning objective, keyed by generator kind.
SYLLABUS_DISTRIBUTIONS = {
    "binomial", "geometric", "hypergeometric", "negbinomial", "poisson",
    "discrete_uniform", "beta", "exponential", "gamma", "normal",
    "continuous_uniform",
}

#: Live concepts that support the outcomes without being one themselves.
SUPPORTING = {
    "uv.bernoulli",          # never a question topic; the indicator-variable
                             # technique the official solutions lean on throughout
    "uv.transformations",    # not named in the outcomes, but "Y = " appears 34
                             # times in the sample questions
    "mv.independence_rv",    # independence in the multivariate setting, used by 3b/3e
}

#: Zero-weighted and suspended: absent from the outcomes and from every official
#: sample question, or excluded by name. Kept in the graph because Exam FAM/STAM
#: does test them.
OFF_SYLLABUS = {
    "uv.chisquare",              # syllabus: "Chapter 3 (exclude Chi-Square)"
    "uv.mgf",                    # syllabus: "exclude moment generating functions"
    "uv.lognormal",              # 0 in syllabus, 0 in questions, 0 in solutions
    "uv.pareto",
    "uv.weibull",
    "mv.moment_inequalities",    # Chebyshev / Markov: 0 outcomes, 0 questions
    "mv.transformations_multi",  # Jacobian: 0 outcomes, 0 questions
}


def _live() -> dict[str, object]:
    return {c.id: c for c in dao.get_concepts("examp") if c.exam_weight > 0}


class TestEverySyllabusOutcomeIsCovered:
    @pytest.mark.parametrize("outcome", sorted(OUTCOMES))
    def test_outcome_has_a_live_concept(self, db, outcome):
        live = _live()
        missing = [c for c in OUTCOMES[outcome] if c not in live]
        assert not missing, f"{outcome} — missing or zero-weighted: {missing}"

    def test_every_syllabus_distribution_is_generated(self, db):
        kinds = {c.generator["kind"] for c in _live().values() if c.generator}
        assert SYLLABUS_DISTRIBUTIONS <= kinds


class TestOnlySyllabusMaterialIsLive:
    def test_no_live_concept_is_unaccounted_for(self, db):
        """The other direction. Material that cannot be examined costs study days
        and returns no marks, so it must not drift back in unnoticed.

        Three things legitimately account for a concept: a lettered outcome, the
        Topic 2 objective paragraph that names the distributions, or the
        supporting list below.
        """
        live = _live()
        named = {
            i for i, c in live.items()
            if c.generator and c.generator["kind"] in SYLLABUS_DISTRIBUTIONS
        }
        mapped = {c for ids in OUTCOMES.values() for c in ids} | SUPPORTING | named
        stray = sorted(set(live) - mapped)
        assert not stray, (
            f"live concepts answering to no learning outcome: {stray}. "
            "Either map them to an outcome or zero-weight them."
        )

    @pytest.mark.parametrize("concept_id", sorted(OFF_SYLLABUS))
    def test_off_syllabus_concepts_carry_no_weight(self, db, concept_id):
        concept = dao.get_concept(concept_id)
        if concept is None:
            pytest.skip(f"{concept_id} no longer in the graph")
        assert concept.exam_weight == 0

    def test_the_continuous_joint_generator_is_wired_to_nothing(self, db):
        """`joint_basics` builds continuous joint densities and double integrals.
        The code is kept — Exam FAM/STAM genuinely wants it — but no Exam P
        concept may point at it, or the topic silently reverts."""
        kinds = {c.generator["kind"] for c in dao.get_concepts("examp") if c.generator}
        assert "joint_basics" not in kinds

    def test_the_multivariate_topic_is_discrete(self, db):
        """Outcome 3(a) says *discrete*, the text references exclude continuous
        multivariate distributions, and the sample set has 23 "joint probability
        function" questions against zero "joint density" ones."""
        from engine.generation.base import generate

        concept = dao.get_concept("mv.joint")
        for ask in concept.generator["params"]["ask"]:
            stmt = generate(concept.generator["kind"], ask,
                            concept.generator["params"], 1).statement.lower()
            assert "density" not in stmt and "pdf" not in stmt


class TestExamFormat:
    """Constants the projection is built on, against the syllabus text."""

    def test_thirty_questions(self):
        from engine.config import EXAM_QUESTIONS
        assert EXAM_QUESTIONS == 30  # "consists of 30 multiple-choice questions"

    def test_five_answer_choices(self):
        from engine.config import EXAM_GUESS_P
        # "five answer choices identified by the letters A, B, C, D, and E"
        assert EXAM_GUESS_P == pytest.approx(0.2)
