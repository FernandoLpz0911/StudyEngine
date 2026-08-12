"""Outcomes the graph reached for but never actually asked.

Three syllabus items were formally "covered" by a concept that never generated a
question about them, which is the same as not covering them at all:

  2(c) mode                       `uv.percentiles` asked only percentile and median
  2(d) coefficient of variation   named in the outcome, absent everywhere
  3(a) joint pmf and joint CDF    served as a continuous double integral, while the
       *for discrete variables*   syllabus text references exclude continuous
                                  multivariate and the official sample set has 23
                                  "joint probability function" questions and zero
                                  "joint density" ones

Each generator carries its own worked solution (ADR-0003).
"""
from __future__ import annotations

import numpy as np

from engine.generation.base import Problem, make_mc_choices, register


@register("coefficient_of_variation")
def gen_cv(ask: str, ranges: dict, seed: int) -> Problem:
    """CV = σ/μ — a unitless spread, so two risks of different size compare."""
    rng = np.random.default_rng(seed)

    if ask == "cv_from_moments":
        mu = round(float(rng.uniform(2, 20)), 2)
        var = round(float(rng.uniform(1, 40)), 2)
        ans = round(float(np.sqrt(var) / mu), 4)
        stmt = (
            f"A random variable X has E[X] = {mu} and Var(X) = {var}. "
            f"Calculate the coefficient of variation of X."
        )
        steps = [
            f"SD(X) = √{var} = {round(float(np.sqrt(var)), 4)}",
            f"CV = SD(X) / E[X] = {round(float(np.sqrt(var)), 4)} / {mu}",
            f"= {ans}",
        ]
        params = {"mu": mu, "var": var}
        wrongs = [round(var / mu, 4), round(mu / float(np.sqrt(var)), 4),
                  round(float(np.sqrt(var / mu)), 4)]
    elif ask == "cv_gamma":
        alpha = round(float(rng.uniform(1.5, 8.0)), 1)
        theta = round(float(rng.uniform(0.5, 4.0)), 2)
        ans = round(float(1 / np.sqrt(alpha)), 4)
        stmt = (
            f"X ~ Gamma(α = {alpha}, θ = {theta}). "
            f"Calculate the coefficient of variation of X."
        )
        steps = [
            f"E[X] = αθ = {alpha}·{theta} = {round(alpha * theta, 4)}",
            f"Var(X) = αθ² = {alpha}·{theta}² = {round(alpha * theta ** 2, 4)}",
            f"SD(X) = θ√α = {round(theta * float(np.sqrt(alpha)), 4)}",
            f"CV = θ√α / (αθ) = 1/√α = {ans}",
        ]
        params = {"alpha": alpha, "theta": theta}
        wrongs = [round(float(np.sqrt(alpha)), 4), round(1 / alpha, 4),
                  round(theta / float(np.sqrt(alpha)), 4)]
    else:
        raise ValueError(f"Unknown ask '{ask}' for coefficient_of_variation")

    return Problem("coefficient_of_variation", ask, stmt, ans,
                   make_mc_choices(ans, wrongs, rng), params=params, seed=seed,
                   explain=steps)


@register("mode_continuous")
def gen_mode(ask: str, ranges: dict, seed: int) -> Problem:
    """The value where the density peaks — found by setting f'(x) = 0."""
    rng = np.random.default_rng(seed)

    if ask == "mode_beta_shape":
        a = int(rng.integers(2, 6))
        b = int(rng.integers(2, 6))
        ans = round(a / (a + b), 4)
        stmt = (
            f"X has density f(x) = c·x^{a}·(1−x)^{b} for 0 < x < 1, and 0 otherwise. "
            f"Calculate the mode of X."
        )
        steps = [
            "The mode maximises f, and the constant c does not move the maximum.",
            f"d/dx [ {a}·ln x + {b}·ln(1−x) ] = {a}/x − {b}/(1−x) = 0",
            f"{a}(1−x) = {b}x  ⟹  x = {a}/({a}+{b})",
            f"= {ans}",
        ]
        params = {"a": a, "b": b}
        wrongs = [round(b / (a + b), 4), round(a / (a + b + 2), 4), round(0.5, 4)]
    elif ask == "mode_gamma_shape":
        a = int(rng.integers(2, 7))
        theta = round(float(rng.uniform(0.5, 3.0)), 2)
        ans = round(a * theta, 4)
        stmt = (
            f"X has density f(x) = c·x^{a}·e^(−x/{theta}) for x > 0, and 0 otherwise. "
            f"Calculate the mode of X."
        )
        steps = [
            "The mode maximises f, and the constant c does not move the maximum.",
            f"d/dx [ {a}·ln x − x/{theta} ] = {a}/x − 1/{theta} = 0",
            f"x = {a}·{theta}",
            f"= {ans}",
        ]
        params = {"a": a, "theta": theta}
        wrongs = [round((a + 1) * theta, 4), round(a / theta, 4),
                  round((a - 1) * theta, 4)]
    else:
        raise ValueError(f"Unknown ask '{ask}' for mode_continuous")

    return Problem("mode_continuous", ask, stmt, ans,
                   make_mc_choices(ans, wrongs, rng), params=params, seed=seed,
                   explain=steps)


def _joint_grid(c_num: int, xs: range, ys: range) -> np.ndarray:
    """p(x, y) = (x + y) / total over the grid — a valid joint pmf by construction."""
    grid = np.array([[x + y for y in ys] for x in xs], dtype=float)
    return grid / grid.sum()


@register("joint_discrete")
def gen_joint_discrete(ask: str, ranges: dict, seed: int) -> Problem:
    """Joint pmf and joint CDF for *discrete* variables — syllabus outcome 3(a).

    The pmf is stated in closed form over a small integer grid, which is how the
    official sample questions phrase it ("the joint probability function of X and
    Y is p(x, y) = ..."), rather than as a table the statement would have to draw.
    """
    rng = np.random.default_rng(seed)
    nx = int(rng.integers(2, 4))
    ny = int(rng.integers(2, 4))
    xs, ys = range(1, nx + 1), range(1, ny + 1)
    total = int(sum(x + y for x in xs for y in ys))
    p = _joint_grid(total, xs, ys)
    params = {"nx": nx, "ny": ny, "total": total}

    if ask == "normalize_constant":
        ans = round(1 / total, 4)
        stmt = (
            f"X takes values 1..{nx} and Y takes values 1..{ny}. Their joint "
            f"probability function is p(x, y) = c·(x + y). Calculate c."
        )
        steps = [
            f"The masses must sum to 1 over all {nx}×{ny} pairs.",
            f"Σ (x + y) over the grid = {total}",
            f"c·{total} = 1  ⟹  c = 1/{total}",
            f"= {ans}",
        ]
        wrongs = [round(total, 4), round(1 / (nx * ny), 4), round(2 / total, 4)]
    elif ask == "joint_cdf":
        a = int(rng.integers(1, nx + 1))
        b = int(rng.integers(1, ny + 1))
        ans = round(float(p[:a, :b].sum()), 4)
        stmt = (
            f"X takes values 1..{nx} and Y takes values 1..{ny}, with joint "
            f"probability function p(x, y) = (x + y)/{total}. "
            f"Calculate P(X ≤ {a}, Y ≤ {b})."
        )
        steps = [
            f"Add the masses of every pair with x ≤ {a} and y ≤ {b}.",
            "  " + " + ".join(
                f"({x}+{y})" for x in range(1, a + 1) for y in range(1, b + 1)
            ) + f", all over {total}",
            f"= {int(round(float(p[:a, :b].sum()) * total))}/{total}",
            f"= {ans}",
        ]
        params |= {"a": a, "b": b}
        wrongs = [round(float(p[a - 1, b - 1]), 4), round(1 - float(p[:a, :b].sum()), 4),
                  round(float(p[:a, :].sum()), 4)]
    elif ask == "marginal_pmf":
        a = int(rng.integers(1, nx + 1))
        ans = round(float(p[a - 1, :].sum()), 4)
        stmt = (
            f"X takes values 1..{nx} and Y takes values 1..{ny}, with joint "
            f"probability function p(x, y) = (x + y)/{total}. Calculate P(X = {a})."
        )
        steps = [
            f"Sum the joint masses across every value of Y, holding x = {a}.",
            "  " + " + ".join(f"({a}+{y})" for y in ys) + f", all over {total}",
            f"= {int(round(float(p[a - 1, :].sum()) * total))}/{total}",
            f"= {ans}",
        ]
        params |= {"a": a}
        # "Summed the wrong way" is the distractor worth offering, but the grid is
        # not square, so a row index cannot be reused as a column index.
        wrong_axis = float(p[:, min(a, ny) - 1].sum())
        wrongs = [round(float(p[a - 1, 0]), 4), round(wrong_axis, 4),
                  round(1 - float(p[a - 1, :].sum()), 4)]
    elif ask == "joint_prob_event":
        ans = round(float(sum(p[i, j] for i, x in enumerate(xs)
                              for j, y in enumerate(ys) if x > y)), 4)
        stmt = (
            f"X takes values 1..{nx} and Y takes values 1..{ny}, with joint "
            f"probability function p(x, y) = (x + y)/{total}. Calculate P(X > Y)."
        )
        steps = [
            "Add the masses of every pair whose x exceeds its y.",
            "  " + (" + ".join(
                f"({x}+{y})" for x in xs for y in ys if x > y) or "0")
            + f", all over {total}",
            f"= {ans}",
        ]
        wrongs = [round(1 - ans, 4),
                  round(float(sum(p[i, j] for i, x in enumerate(xs)
                                  for j, y in enumerate(ys) if x >= y)), 4),
                  round(float(sum(p[i, j] for i, x in enumerate(xs)
                                  for j, y in enumerate(ys) if x == y)), 4)]
    else:
        raise ValueError(f"Unknown ask '{ask}' for joint_discrete")

    return Problem("joint_discrete", ask, stmt, ans,
                   make_mc_choices(ans, wrongs, rng), params=params, seed=seed,
                   explain=steps)
