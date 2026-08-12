"""Answer keys for the loss/payment generators, recomputed independently.

Every key is checked against numerical integration of the payment random variable
rather than against the closed form the generator used — a test that reuses the
generator's algebra only proves the algebra was typed twice. Roughly a quarter of
the SOA sample set is these questions, so a wrong key here is expensive.
"""
from __future__ import annotations

import numpy as np
import pytest
from scipy import integrate

import engine.subjects  # noqa: F401  (registers the generators)
from engine.generation.base import generate

SEEDS = range(40)


def _mc(kind: str, ask: str, seed: int):
    p = generate(kind, ask, {}, seed)
    return p, p.params


def _exp_integral(f, lam: float, lo: float = 0.0, hi: float = np.inf) -> float:
    """E[f(X)] for X ~ Exponential(rate lam), by quadrature."""
    val, _ = integrate.quad(lambda x: f(x) * lam * np.exp(-lam * x), lo, hi, limit=200)
    return val


class TestDeductible:
    @pytest.mark.parametrize("seed", SEEDS)
    def test_expected_payment(self, seed):
        p, q = _mc("insurance_deductible", "expected_payment", seed)
        lam, d = q["lam"], q["d"]
        expected = _exp_integral(lambda x: max(x - d, 0.0), lam)
        assert p.correct_answer == pytest.approx(expected, abs=5e-4)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_expected_retained(self, seed):
        p, q = _mc("insurance_deductible", "expected_retained", seed)
        lam, d = q["lam"], q["d"]
        expected = _exp_integral(lambda x: min(x, d), lam)
        assert p.correct_answer == pytest.approx(expected, abs=5e-4)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_the_two_halves_reconstruct_the_mean(self, seed):
        """E[X] = E[min(X,d)] + E[(X-d)+] — the identity the topic rests on."""
        paid, q = _mc("insurance_deductible", "expected_payment", seed)
        lam, d = q["lam"], q["d"]
        retained = _exp_integral(lambda x: min(x, d), lam)
        assert paid.correct_answer + retained == pytest.approx(1 / lam, abs=1e-3)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_prob_no_payment(self, seed):
        p, q = _mc("insurance_deductible", "prob_no_payment", seed)
        lam, d = q["lam"], q["d"]
        assert p.correct_answer == pytest.approx(1 - np.exp(-lam * d), abs=5e-4)
        assert 0.0 <= p.correct_answer <= 1.0

    @pytest.mark.parametrize("seed", SEEDS)
    def test_variance_of_payment(self, seed):
        p, q = _mc("insurance_deductible", "variance_payment", seed)
        lam, d = q["lam"], q["d"]
        m1 = _exp_integral(lambda x: max(x - d, 0.0), lam)
        m2 = _exp_integral(lambda x: max(x - d, 0.0) ** 2, lam)
        assert p.correct_answer == pytest.approx(m2 - m1 * m1, abs=5e-4)
        assert p.correct_answer > 0


class TestLimit:
    @pytest.mark.parametrize("seed", SEEDS)
    def test_expected_payment_limit(self, seed):
        p, q = _mc("insurance_limit", "expected_payment_limit", seed)
        b, u = q["b"], q["u"]
        expected, _ = integrate.quad(lambda x: min(x, u) / b, 0, b, limit=200)
        assert p.correct_answer == pytest.approx(expected, abs=5e-4)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_expected_payment_layer(self, seed):
        p, q = _mc("insurance_limit", "expected_payment_layer", seed)
        b, u, d = q["b"], q["u"], q["d"]
        assert d < u, "a deductible at or above the cap would make the layer empty"
        expected, _ = integrate.quad(
            lambda x: min(max(x - d, 0.0), u - d) / b, 0, b, limit=200
        )
        assert p.correct_answer == pytest.approx(expected, abs=5e-4)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_prob_limit_reached(self, seed):
        p, q = _mc("insurance_limit", "prob_limit_reached", seed)
        b, u = q["b"], q["u"]
        assert p.correct_answer == pytest.approx((b - u) / b, abs=5e-4)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_the_cap_sits_inside_the_support(self, seed):
        _, q = _mc("insurance_limit", "expected_payment_limit", seed)
        assert 0 < q["u"] < q["b"]


class TestCoinsuranceAndInflation:
    @pytest.mark.parametrize("seed", SEEDS)
    def test_coinsurance_scales_the_layer(self, seed):
        p, q = _mc("insurance_coinsurance", "expected_with_coinsurance", seed)
        lam, d, alpha = q["lam"], q["d"], q["alpha"]
        expected = alpha * _exp_integral(lambda x: max(x - d, 0.0), lam)
        assert p.correct_answer == pytest.approx(expected, abs=5e-4)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_inflation_applies_to_losses_not_the_deductible(self, seed):
        """The trap: E[((1+r)X − d)+] is *not* (1+r)·E[(X − d)+], because the
        deductible does not inflate along with the losses."""
        p, q = _mc("insurance_coinsurance", "expected_after_inflation", seed)
        lam, d, r = q["lam"], q["d"], q["r"]
        expected = _exp_integral(lambda x: max((1 + r) * x - d, 0.0), lam)
        assert p.correct_answer == pytest.approx(expected, abs=5e-4)

    @pytest.mark.parametrize("seed", SEEDS)
    def test_inflation_raises_the_expected_payment(self, seed):
        p, q = _mc("insurance_coinsurance", "expected_after_inflation", seed)
        lam, d = q["lam"], q["d"]
        assert p.correct_answer > _exp_integral(lambda x: max(x - d, 0.0), lam)


class TestPresentation:
    @pytest.mark.parametrize("kind,ask", [
        ("insurance_deductible", "expected_payment"),
        ("insurance_deductible", "expected_retained"),
        ("insurance_deductible", "prob_no_payment"),
        ("insurance_deductible", "variance_payment"),
        ("insurance_limit", "expected_payment_limit"),
        ("insurance_limit", "expected_payment_layer"),
        ("insurance_limit", "prob_limit_reached"),
        ("insurance_coinsurance", "expected_with_coinsurance"),
        ("insurance_coinsurance", "expected_after_inflation"),
    ])
    def test_every_ask_carries_its_own_worked_solution(self, kind, ask):
        """ADR-0003: the generator owns its explanation, so the shown solution
        cannot diverge from the graded answer."""
        p = generate(kind, ask, {}, 3)
        assert len(p.explain) >= 3
        assert str(p.correct_answer) in p.explain[-1]

    @pytest.mark.parametrize("kind,ask", [
        ("insurance_deductible", "expected_payment"),
        ("insurance_limit", "expected_payment_layer"),
        ("insurance_coinsurance", "expected_after_inflation"),
    ])
    def test_the_statement_names_no_method(self, kind, ask):
        """ADR-0010: bare statements. The question says what is given and what to
        find; "stop-loss", "layer" and the closed form stay out of it."""
        stmt = generate(kind, ask, {}, 5).statement.lower()
        for banned in ("stop-loss", "e[min", "integral", "survival function", "∫"):
            assert banned not in stmt

    @pytest.mark.parametrize("seed", range(15))
    def test_params_rebuild_the_question(self, seed):
        """Reproducibility: everything the statement depends on lands in params."""
        p = generate("insurance_deductible", "expected_payment", {}, seed)
        assert str(p.params["lam"]) in p.statement
        assert str(p.params["d"]) in p.statement
