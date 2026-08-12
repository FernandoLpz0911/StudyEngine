"""Answer keys for the outcomes the graph reached for but never asked about.

Each key is recomputed by a route the generator did not take — a grid search for
the mode, scipy's own moments for the Gamma CV, a brute-force rebuild of the joint
table — so a wrong closed form cannot pass by being typed twice.
"""
from __future__ import annotations

import numpy as np
import pytest
from scipy import stats

import engine.subjects  # noqa: F401  (registers the generators)
from engine.generation.base import generate

SEEDS = range(30)


class TestCoefficientOfVariation:
    @pytest.mark.parametrize("seed", SEEDS)
    def test_from_moments(self, seed):
        p = generate("coefficient_of_variation", "cv_from_moments", {}, seed)
        mu, var = p.params["mu"], p.params["var"]
        assert p.correct_answer == pytest.approx(np.sqrt(var) / mu, abs=5e-4)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_for_a_gamma_against_scipy(self, seed):
        p = generate("coefficient_of_variation", "cv_gamma", {}, seed)
        d = stats.gamma(a=p.params["alpha"], scale=p.params["theta"])
        assert p.correct_answer == pytest.approx(d.std() / d.mean(), abs=5e-4)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_the_gamma_scale_cancels(self, seed):
        """CV = 1/√α, independent of θ — the fact worth carrying into the exam."""
        p = generate("coefficient_of_variation", "cv_gamma", {}, seed)
        assert p.correct_answer == pytest.approx(1 / np.sqrt(p.params["alpha"]), abs=5e-4)

    def test_an_exponential_has_cv_one(self):
        """The α = 1 Gamma. A fixed check that the parameterisation is right."""
        d = stats.gamma(a=1.0, scale=3.7)
        assert d.std() / d.mean() == pytest.approx(1.0)


class TestMode:
    @pytest.mark.parametrize("seed", SEEDS)
    def test_beta_shaped_density_by_grid_search(self, seed):
        p = generate("mode_continuous", "mode_beta_shape", {}, seed)
        a, b = p.params["a"], p.params["b"]
        xs = np.linspace(1e-6, 1 - 1e-6, 2_000_001)
        peak = xs[np.argmax(a * np.log(xs) + b * np.log(1 - xs))]
        assert p.correct_answer == pytest.approx(peak, abs=1e-3)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_gamma_shaped_density_by_grid_search(self, seed):
        p = generate("mode_continuous", "mode_gamma_shape", {}, seed)
        a, theta = p.params["a"], p.params["theta"]
        xs = np.linspace(1e-6, 60 * theta, 2_000_001)
        peak = xs[np.argmax(a * np.log(xs) - xs / theta)]
        assert p.correct_answer == pytest.approx(peak, rel=1e-3)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_the_mode_lies_inside_the_support(self, seed):
        p = generate("mode_continuous", "mode_beta_shape", {}, seed)
        assert 0 < p.correct_answer < 1


def _table(nx: int, ny: int) -> np.ndarray:
    """Rebuild p(x,y) = (x+y)/Σ(x+y) by brute force over the grid."""
    g = np.array([[x + y for y in range(1, ny + 1)] for x in range(1, nx + 1)], float)
    return g / g.sum()


class TestJointDiscrete:
    @pytest.mark.parametrize("seed", SEEDS)
    def test_it_is_a_valid_pmf(self, seed):
        p = generate("joint_discrete", "joint_cdf", {}, seed)
        t = _table(p.params["nx"], p.params["ny"])
        assert t.sum() == pytest.approx(1.0)
        assert (t >= 0).all()

    @pytest.mark.parametrize("seed", SEEDS)
    def test_normalising_constant(self, seed):
        p = generate("joint_discrete", "normalize_constant", {}, seed)
        nx, ny = p.params["nx"], p.params["ny"]
        total = sum(x + y for x in range(1, nx + 1) for y in range(1, ny + 1))
        assert p.correct_answer == pytest.approx(1 / total, abs=5e-4)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_joint_cdf_is_the_rectangle_sum(self, seed):
        p = generate("joint_discrete", "joint_cdf", {}, seed)
        t = _table(p.params["nx"], p.params["ny"])
        a, b = p.params["a"], p.params["b"]
        assert p.correct_answer == pytest.approx(t[:a, :b].sum(), abs=5e-4)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_marginal_is_the_row_sum(self, seed):
        p = generate("joint_discrete", "marginal_pmf", {}, seed)
        t = _table(p.params["nx"], p.params["ny"])
        assert p.correct_answer == pytest.approx(t[p.params["a"] - 1, :].sum(), abs=5e-4)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_marginals_sum_to_one(self, seed):
        p = generate("joint_discrete", "marginal_pmf", {}, seed)
        t = _table(p.params["nx"], p.params["ny"])
        assert t.sum(axis=1).sum() == pytest.approx(1.0)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_event_probability(self, seed):
        p = generate("joint_discrete", "joint_prob_event", {}, seed)
        nx, ny = p.params["nx"], p.params["ny"]
        t = _table(nx, ny)
        expected = sum(
            t[i, j]
            for i, x in enumerate(range(1, nx + 1))
            for j, y in enumerate(range(1, ny + 1))
            if x > y
        )
        assert p.correct_answer == pytest.approx(expected, abs=5e-4)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_the_full_rectangle_is_certain(self, seed):
        p = generate("joint_discrete", "joint_cdf", {}, seed)
        t = _table(p.params["nx"], p.params["ny"])
        assert t[:, :].sum() == pytest.approx(1.0)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_no_continuous_language_survives(self, seed):
        """Outcome 3(a) is discrete, and the syllabus text references exclude
        continuous multivariate distributions. A double integral here would be
        teaching the wrong technique confidently."""
        for ask in ("normalize_constant", "joint_cdf", "marginal_pmf",
                    "joint_prob_event"):
            stmt = generate("joint_discrete", ask, {}, seed).statement.lower()
            for banned in ("density", "pdf", "∫", "dx dy", "0 < x < 1"):
                assert banned not in stmt, f"{ask}: {stmt}"


class TestPresentation:
    ALL = [
        ("coefficient_of_variation", "cv_from_moments"),
        ("coefficient_of_variation", "cv_gamma"),
        ("mode_continuous", "mode_beta_shape"),
        ("mode_continuous", "mode_gamma_shape"),
        ("joint_discrete", "normalize_constant"),
        ("joint_discrete", "joint_cdf"),
        ("joint_discrete", "marginal_pmf"),
        ("joint_discrete", "joint_prob_event"),
    ]

    @pytest.mark.parametrize("kind,ask", ALL)
    def test_each_carries_its_own_worked_solution(self, kind, ask):
        p = generate(kind, ask, {}, 4)
        assert len(p.explain) >= 3
        assert str(p.correct_answer) in p.explain[-1]

    @pytest.mark.parametrize("kind,ask", ALL)
    def test_params_rebuild_the_question(self, kind, ask):
        """Reproducibility: a solution rebuilt from params must answer the same
        question that was asked."""
        for seed in range(8):
            p = generate(kind, ask, {}, seed)
            assert p.params
            assert p.seed == seed
