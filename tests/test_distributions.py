"""Plottable distribution shapes, and where they are allowed to appear.

The curves come from the same `scipy.stats` objects the generators grade with, so
these tests check the translation from exam parameterisation to scipy's — the
place a plot could quietly disagree with the grader — and the one rule that keeps
the feature from undoing the session's work: a plot must never appear beside an
unanswered bare question.
"""
from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

import engine.subjects  # noqa: F401  (registers the problem generators)
from engine import api
from engine import distributions as dist
from engine.db import dao


def _client():
    return TestClient(api.app)


class TestCatalogue:
    def test_every_family_samples(self):
        for key in dist.FAMILIES:
            c = dist.curve(key)
            assert c.xs and len(c.xs) == len(c.ys), key
            assert all(math.isfinite(y) and y >= 0 for y in c.ys), key

    def test_families_are_keyed_by_generator_kind(self, db):
        """So a concept finds its plot from the graph it already has, with no
        second mapping table to drift out of step."""
        kinds = {
            c.generator["kind"]
            for c in dao.get_concepts("examp")
            if c.generator
        }
        assert dist.FAMILIES.keys() <= kinds

    def test_defaults_fill_in_missing_params(self):
        assert dist.curve("gamma").params == {"alpha": 2.0, "theta": 1.0}

    def test_unknown_params_are_ignored(self):
        assert dist.curve("poisson", {"bogus": 9}).params == {"lam": 3.0}


class TestSyllabusScope:
    """Checked against the SOA Exam P syllabus (May 2026) and the official sample
    questions: 277 pages of questions and 190 of solutions contain zero mentions of
    lognormal, Pareto, Weibull or chi-square, and the syllabus excludes chi-square
    and moment generating functions by name."""

    SOA_NAMED = {
        "binomial", "geometric", "hypergeometric", "negbinomial", "poisson",
        "discrete_uniform", "beta", "exponential", "gamma", "normal",
        "continuous_uniform",
    }
    NOT_NAMED = {"lognormal", "pareto", "weibull", "chisquare"}

    def test_every_syllabus_distribution_is_covered(self):
        assert self.SOA_NAMED <= set(dist.FAMILIES)

    def test_syllabus_families_are_not_flagged_off(self):
        for key in self.SOA_NAMED:
            assert not dist.FAMILIES[key].off_syllabus, key

    def test_unnamed_families_are_flagged(self):
        """Kept for their shapes and for Exam FAM/STAM, but labelled so they do not
        quietly consume study time before this sitting."""
        for key in self.NOT_NAMED:
            assert dist.FAMILIES[key].off_syllabus, key

    def test_off_syllabus_concepts_carry_no_exam_weight(self, db):
        """Weight drives the projection and drill targeting, so material that
        cannot be examined must contribute neither."""
        off = {"uv.chisquare", "uv.mgf", "uv.lognormal", "uv.pareto", "uv.weibull"}
        for c in dao.get_concepts("examp"):
            if c.id in off:
                assert c.exam_weight == 0, c.id

    def test_topic_weights_sit_inside_the_soa_ranges(self, db):
        """SOA publishes General Probability 23-30%, Univariate 44-50%,
        Multivariate 23-30%. exam_weight drives both the projected score and what
        gets drilled, so a split outside these ranges aims practice at the wrong
        third of the paper."""
        cs = [c for c in dao.get_concepts("examp") if c.exam_weight > 0]
        total = sum(c.exam_weight for c in cs)
        ranges = {"gp.": (23, 30), "uv.": (44, 50), "mv.": (23, 30)}
        for prefix, (lo, hi) in ranges.items():
            pct = 100 * sum(c.exam_weight for c in cs if c.id.startswith(prefix)) / total
            assert lo <= pct <= hi, f"{prefix} at {pct:.1f}%, SOA says {lo}-{hi}%"

    def test_the_insurance_payment_topic_exists(self, db):
        """Syllabus outcomes 2(e) and 2(f). Around a quarter of the official
        sample questions involve a deductible, limit or reimbursement, and the
        graph covered none of it until this was added."""
        ids = {c.id for c in dao.get_concepts("examp")}
        assert {"uv.deductible", "uv.policy_limit", "uv.coinsurance_inflation"} <= ids


class TestTeachingContent:
    """Recognition is the skill the exam tests — the algebra is worthless once the
    wrong family has been picked — so every family carries what it models, cases,
    the phrase that gives it away, and where it sits among its neighbours."""

    def test_every_family_is_complete(self):
        for key, f in dist.FAMILIES.items():
            assert f.models, key
            assert f.examples, key
            assert f.tell, key
            assert f.caution, key

    def test_every_parameter_says_what_it_does(self):
        for key, f in dist.FAMILIES.items():
            for p in f.params:
                assert p.effect, f"{key}.{p.name}"

    def test_related_links_point_at_real_families(self):
        """A dead link in the map is worse than no map — it sends a learner
        looking for a relationship that is not there."""
        for key, f in dist.FAMILIES.items():
            for r in f.related:
                assert r.key in dist.FAMILIES, f"{key} -> {r.key}"
                assert r.key != key, key
                assert r.note, f"{key} -> {r.key}"

    def test_the_map_is_reciprocal_where_it_matters(self):
        """The identities a learner is most likely to arrive from either side."""
        pairs = [("gamma", "exponential"), ("binomial", "bernoulli"),
                 ("geometric", "negbinomial"), ("binomial", "hypergeometric")]
        for a, b in pairs:
            fwd = {r.key for r in dist.FAMILIES[a].related}
            back = {r.key for r in dist.FAMILIES[b].related}
            assert b in fwd and a in back, (a, b)

    def test_content_survives_serialisation(self, db):
        with _client() as c:
            rows = {r["key"]: r for r in c.get("/api/distributions").json()}
        gamma = rows["gamma"]
        assert gamma["models"] and gamma["examples"] and gamma["tell"]
        assert any(r["key"] == "exponential" for r in gamma["related"])
        assert all(p["effect"] for p in gamma["params"])


class TestExamParameterisation:
    """scipy's conventions differ from the syllabus's in several places, and a
    plot drawn on the wrong convention teaches the wrong shape confidently."""

    def test_exponential_takes_a_rate_not_a_scale(self):
        c = dist.curve("exponential", {"lam": 4})
        assert c.mean == pytest.approx(0.25)

    def test_gamma_mean_is_alpha_theta(self):
        c = dist.curve("gamma", {"alpha": 3, "theta": 2})
        assert c.mean == pytest.approx(6.0)
        assert c.variance == pytest.approx(12.0)

    def test_gamma_at_alpha_one_is_the_exponential(self):
        g = dist.curve("gamma", {"alpha": 1, "theta": 2})
        e = dist.curve("exponential", {"lam": 0.5})
        assert g.mean == pytest.approx(e.mean)
        assert g.variance == pytest.approx(e.variance)

    def test_lognormal_params_describe_the_log(self):
        c = dist.curve("lognormal", {"mu": 0, "sigma": 1})
        assert c.mean == pytest.approx(math.exp(0.5), rel=1e-6)

    def test_uniform_uses_endpoints(self):
        c = dist.curve("continuous_uniform", {"a": 2, "b": 10})
        assert c.mean == pytest.approx(6.0)
        assert c.variance == pytest.approx(64 / 12)

    def test_poisson_mean_equals_variance(self):
        c = dist.curve("poisson", {"lam": 4})
        assert c.mean == pytest.approx(4.0) and c.variance == pytest.approx(4.0)

    def test_geometric_counts_trials_not_failures(self):
        """The syllabus's `trials` convention: support starts at 1, mean 1/p."""
        c = dist.curve("geometric", {"p": 0.25})
        assert c.xs[0] == 1
        assert c.mean == pytest.approx(4.0)

    def test_degenerate_params_do_not_explode(self):
        for key, params in [
            ("continuous_uniform", {"a": 5, "b": 5}),
            ("normal", {"mu": 0, "sigma": 0}),
            ("gamma", {"alpha": 0, "theta": 0}),
        ]:
            c = dist.curve(key, params)
            assert c.xs, key


class TestShading:
    def test_area_matches_the_known_probability(self):
        """One standard deviation above the mean of a Normal is 0.3413."""
        c = dist.curve("normal", {"mu": 10, "sigma": 2}, lo=10, hi=12)
        assert c.shaded_prob == pytest.approx(0.3413, abs=5e-4)

    def test_a_discrete_interval_includes_both_endpoints(self):
        c = dist.curve("poisson", {"lam": 3}, lo=2, hi=4)
        from scipy.stats import poisson
        expected = sum(poisson.pmf(k, 3) for k in (2, 3, 4))
        assert c.shaded_prob == pytest.approx(expected)

    def test_the_whole_support_is_one(self):
        c = dist.curve("beta", {"alpha": 2, "beta": 3}, lo=0, hi=1)
        assert c.shaded_prob == pytest.approx(1.0, abs=1e-6)

    def test_no_range_means_no_shading(self):
        assert dist.curve("normal").shaded_prob is None


class TestApi:
    def test_lists_every_family(self, db):
        with _client() as c:
            rows = c.get("/api/distributions").json()
        assert {r["key"] for r in rows} == set(dist.FAMILIES)
        assert all(r["params"] and r["blurb"] for r in rows)

    def test_serves_a_curve_with_params_and_range(self, db):
        with _client() as c:
            r = c.get("/api/distributions/gamma?alpha=3&theta=2&lo=2&hi=8").json()
        assert r["mean"] == pytest.approx(6.0)
        assert 0 < r["shaded_prob"] < 1

    def test_unknown_family_404s(self, db):
        with _client() as c:
            assert c.get("/api/distributions/nonsense").status_code == 404

    def test_a_junk_param_draws_the_default_rather_than_erroring(self, db):
        """A stale bookmark should show a shape, not a 422."""
        with _client() as c:
            r = c.get("/api/distributions/normal?sigma=abc").json()
        assert r["params"]["sigma"] == 1.0


class TestNoLeakIntoTheQuestion:
    def test_the_served_item_names_a_family_but_carries_no_parameters(self, db):
        """The bare statement rule (ADR-0010). Naming the family is fine — the
        concept name already says "Normal distribution" — but the *problem's*
        parameters beside an unanswered question would hand over the setup, and a
        shaded region would hand over the answer.
        """
        with _client() as c:
            sid = c.post("/api/session", json={"scope": "examp"}).json()["session_id"]
            item = c.get(f"/api/session/{sid}/next").json()
        assert "distribution" in item
        assert "distribution_params" not in item

    def test_the_real_parameters_arrive_only_after_answering(self, db):
        with _client() as c:
            sid = c.post("/api/session", json={"scope": "examp"}).json()["session_id"]
            item = c.get(f"/api/session/{sid}/next").json()
            res = c.post("/api/answer", json={
                "session_id": sid, "item_id": item["item_id"],
                "answer": "1", "elapsed_ms": 5000,
            }).json()
        assert "distribution_params" in res

    def test_family_lookup_is_none_for_non_distribution_concepts(self, db):
        concept = dao.get_concept("gp.bayes")
        assert dist.family_for_concept(concept) is None
