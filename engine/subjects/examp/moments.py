"""Where each distribution's mean and variance *come from*.

Every mean/variance solution used to assert its closed form and substitute:

    E[X] = 1/λ = 1/2.84 = 0.3521

which tells a learner what to type and nothing about why. The learner who found
this had to search the web mid-session to learn where 1/λ comes from — the exact
failure the worked solution exists to prevent, and one the app could not see,
because a solution that is short is not a solution that is wrong.

So each entry derives the result before using it: the integral or the sum, the
step that collapses it, then the substitution. The closed form still appears — it
is what gets memorised — but it arrives as a conclusion rather than an assumption.

Attached to `Problem.explain`, which `service.build_item` prefers over the legacy
`solve.py` registry (ADR-0003). The registry entries stay: they are still
cross-checked against the graded key by `tests/test_examp.py`, so the safety net
survives while the explanations move.
"""
from __future__ import annotations

from collections.abc import Callable

import numpy as np


def _f(x: float, places: int = 4) -> str:
    """Trim trailing zeros so a derivation reads like arithmetic, not output."""
    s = f"{round(float(x), places):.{places}f}".rstrip("0").rstrip(".")
    return s or "0"


def _bernoulli_mean(p: dict, ans: float) -> list[str]:
    q = 1 - p["p"]
    return [
        "X takes only 0 and 1, so the expectation is a two-term sum.",
        f"E[X] = 0·P(X=0) + 1·P(X=1) = 0·{_f(q)} + 1·{_f(p['p'])}",
        f"E[X] = p = {ans}",
    ]


def _bernoulli_var(p: dict, ans: float) -> list[str]:
    pp, q = p["p"], 1 - p["p"]
    return [
        "X² = X here, because 0² = 0 and 1² = 1 — so E[X²] = E[X] = p.",
        f"Var(X) = E[X²] − (E[X])² = {_f(pp)} − {_f(pp)}²",
        f"= p(1 − p) = {_f(pp)} × {_f(q)} = {ans}",
    ]


def _binomial_mean(p: dict, ans: float) -> list[str]:
    n, pp = p["n"], p["p"]
    return [
        f"Write X as {n} independent Bernoulli trials: X = X₁ + … + X_{n}.",
        "Expectation adds regardless of dependence, and each E[Xᵢ] = p.",
        f"E[X] = n·p = {n} × {_f(pp)} = {ans}",
    ]


def _binomial_var(p: dict, ans: float) -> list[str]:
    n, pp, q = p["n"], p["p"], 1 - p["p"]
    return [
        f"X = X₁ + … + X_{n} with the trials independent.",
        "Variance adds *only* because they are independent — each Var(Xᵢ) = p(1−p).",
        f"Var(X) = n·p(1−p) = {n} × {_f(pp)} × {_f(q)} = {ans}",
    ]


def _geometric_mean(p: dict, ans: float) -> list[str]:
    pp = p["p"]
    return [
        "Condition on the first trial. It succeeds with probability p, ending at 1;",
        "otherwise a trial is spent and the situation is identical again.",
        "E[X] = 1 + (1−p)·E[X]  ⟹  E[X]·p = 1",
        f"E[X] = 1/p = 1/{_f(pp)} = {ans}",
    ]


def _geometric_var(p: dict, ans: float) -> list[str]:
    pp, q = p["p"], 1 - p["p"]
    return [
        "The same conditioning gives E[X²] = (2 − p)/p².",
        "Var(X) = E[X²] − (E[X])² = (2 − p)/p² − 1/p²",
        f"= (1 − p)/p² = {_f(q)} / {_f(pp)}² = {ans}",
    ]


def _negbinomial_mean(p: dict, ans: float) -> list[str]:
    r, pp = p["r"], p["p"]
    return [
        f"X = Y₁ + … + Y_{r}, where each Yᵢ is an independent geometric wait for "
        f"the next success.",
        "Expectation adds, and each geometric wait averages 1/p.",
        f"E[X] = {r} × (1/{_f(pp)}) = {ans}",
    ]


def _negbinomial_var(p: dict, ans: float) -> list[str]:
    r, pp, q = p["r"], p["p"], 1 - p["p"]
    return [
        f"The {r} geometric waits are independent, so their variances add.",
        f"Var(X) = {r} × (1−p)/p²",
        f"= {r} × {_f(q)} / {_f(pp)}² = {ans}",
    ]


def _poisson_mean(p: dict, ans: float) -> list[str]:
    lam = p["lam"]
    return [
        f"E[X] = Σ_(k≥0) k · e^(−λ)λ^k/k! with λ = {_f(lam)} — the k = 0 term "
        f"vanishes.",
        "Cancel one k and shift the index: = λ · Σ_{k≥1} e^(−λ) λ^(k−1)/(k−1)!",
        "The remaining sum is a full Poisson pmf, so it equals 1.",
        f"E[X] = λ = {ans}",
    ]


def _poisson_var(p: dict, ans: float) -> list[str]:
    lam = p["lam"]
    return [
        f"With λ = {_f(lam)}, the factorial cancels most neatly for E[X(X−1)] "
        f"rather than E[X²]:",
        "E[X(X−1)] = Σ k(k−1)·e^(−λ)λ^k/k! = λ² (same index shift, twice).",
        "So E[X²] = λ² + λ.",
        f"Var(X) = (λ² + λ) − λ² = λ = {ans}",
        "Mean and variance are equal — the signature of a Poisson.",
    ]


def _hypergeom_mean(p: dict, ans: float) -> list[str]:
    N, K, n = p["N"], p["K"], p["n"]
    return [
        f"Let Xᵢ indicate that draw i is one of the {K} successes.",
        f"Any single draw is equally likely to be any item, so E[Xᵢ] = K/N = {_f(K/N)}.",
        "Expectation adds even though the draws are *not* independent.",
        f"E[X] = n·K/N = {n} × {K}/{N} = {ans}",
    ]


def _hypergeom_var(p: dict, ans: float) -> list[str]:
    N, K, n = p["N"], p["K"], p["n"]
    pk = K / N
    fpc = (N - n) / (N - 1)
    return [
        "Without replacement the draws are negatively correlated, so the binomial",
        "variance n·p(1−p) is too large and carries a finite-population correction.",
        f"n·p(1−p) = {n} × {_f(pk)} × {_f(1-pk)} = {_f(n*pk*(1-pk))}",
        f"correction (N−n)/(N−1) = ({N}−{n})/({N}−1) = {_f(fpc)}",
        f"Var(X) = {_f(n*pk*(1-pk))} × {_f(fpc)} = {ans}",
    ]


def _disc_uniform_mean(p: dict, ans: float) -> list[str]:
    n = p["n"]
    return [
        f"Each of 1..{n} carries mass 1/{n}.",
        f"E[X] = Σ_(k=1)^{n} k·(1/{n}) = (1/{n})·(1 + 2 + … + {n})",
        f"The sum of the first n integers is n(n+1)/2 = {n}·{n+1}/2 = {_f(n*(n+1)/2)}.",
        f"E[X] = (n+1)/2 = ({n}+1)/2 = {ans}",
    ]


def _disc_uniform_var(p: dict, ans: float) -> list[str]:
    n = p["n"]
    return [
        f"E[X²] = (1/{n})·(1² + … + {n}²) = (1/{n})·[{n}({n}+1)(2·{n}+1)/6]",
        f"= ({n}+1)(2·{n}+1)/6 = {_f((n+1)*(2*n+1)/6)}",
        f"Var(X) = E[X²] − (E[X])² = {_f((n+1)*(2*n+1)/6)} − {_f(((n+1)/2)**2)}",
        f"= (n²−1)/12 = ({n}²−1)/12 = {ans}",
    ]


def _cont_uniform_mean(p: dict, ans: float) -> list[str]:
    a, b = p["a"], p["b"]
    return [
        f"The density is constant at 1/(b−a) = 1/{_f(b-a)} on ({a}, {b}).",
        f"E[X] = ∫_{a}^{b} x/({_f(b-a)}) dx = [x²/(2({_f(b-a)}))]_{a}^{b}",
        f"= (a+b)/2 = ({a} + {b})/2 = {ans}",
    ]


def _cont_uniform_var(p: dict, ans: float) -> list[str]:
    a, b = p["a"], p["b"]
    return [
        f"E[X²] = ∫_{a}^{b} x²/({_f(b-a)}) dx = (a² + ab + b²)/3 = "
        f"{_f((a*a + a*b + b*b)/3)}",
        f"Var(X) = E[X²] − (E[X])² = {_f((a*a+a*b+b*b)/3)} − {_f(((a+b)/2)**2)}",
        f"= (b−a)²/12 = {_f(b-a)}²/12 = {ans}",
    ]


def _exponential_mean(p: dict, ans: float) -> list[str]:
    lam = p["lam"]
    return [
        f"E[X] = ∫₀^∞ x·λe^(−λx) dx with λ = {_f(lam)}.",
        "Integrate by parts (u = x, dv = λe^(−λx) dx):",
        "  = [−x·e^(−λx)]₀^∞ + ∫₀^∞ e^(−λx) dx",
        "The bracket vanishes at both ends, leaving ∫₀^∞ e^(−λx) dx = 1/λ.",
        f"E[X] = 1/λ = 1/{_f(lam)} = {ans}",
    ]


def _exponential_var(p: dict, ans: float) -> list[str]:
    lam = p["lam"]
    return [
        f"E[X²] = ∫₀^∞ x²·λe^(−λx) dx with λ = {_f(lam)}.",
        "Parts again drops the power by one each time, giving E[X²] = 2/λ².",
        "Var(X) = E[X²] − (E[X])² = 2/λ² − (1/λ)²",
        f"= 1/λ² = 1/{_f(lam)}² = {ans}",
        f"SD(X) = √Var(X) = 1/λ = {_f(1/lam)} — equal to the mean, which is why "
        f"the exponential's coefficient of variation is exactly 1.",
    ]


def _gamma_mean(p: dict, ans: float) -> list[str]:
    a, th = p["alpha"], p["theta"]
    return [
        f"A Gamma(α = {_f(a)}, θ = {_f(th)}) is the total of α independent "
        f"exponential waits, each averaging θ = {_f(th)}.",
        "Expectation adds whether or not the pieces are independent, so the total "
        "is simply α copies of θ.",
        f"E[X] = αθ = {_f(a)} × {_f(th)} = {ans}",
    ]


def _gamma_var(p: dict, ans: float) -> list[str]:
    a, th = p["alpha"], p["theta"]
    return [
        "The exponential waits are independent, so their variances add too.",
        f"Each contributes θ² = {_f(th)}² = {_f(th*th)}.",
        f"Var(X) = αθ² = {_f(a)} × {_f(th*th)} = {ans}",
        "Note θ enters the variance squared but the mean only once — which is why "
        "the coefficient of variation, 1/√α, has no θ in it at all.",
    ]


def _beta_mean(p: dict, ans: float) -> list[str]:
    a, b = p["alpha"], p["beta"]
    return [
        "The Beta density is proportional to x^(α−1)(1−x)^(β−1) on (0,1).",
        "Multiplying by x raises α by one, so E[X] is a ratio of normalising "
        "constants that collapses to:",
        f"E[X] = α/(α+β) = {_f(a)}/({_f(a)} + {_f(b)}) = {ans}",
        "α pulls the average toward 1 and β toward 0, exactly as the shape suggests.",
    ]


def _beta_var(p: dict, ans: float) -> list[str]:
    a, b = p["alpha"], p["beta"]
    s = a + b
    return [
        "The same trick applied twice gives E[X²] = α(α+1)/[(α+β)(α+β+1)].",
        "Var(X) = E[X²] − (E[X])²",
        "= αβ / [(α+β)²(α+β+1)]",
        f"= ({_f(a)}×{_f(b)}) / ({_f(s)}² × {_f(s+1)}) = {ans}",
    ]


def _normal_mean(p: dict, ans: float) -> list[str]:
    mu = p["mu"]
    return [
        f"The Normal density is symmetric about μ = {_f(mu)}, so the balance "
        f"point is μ itself.",
        f"E[X] = μ = {ans}",
    ]


def _normal_var(p: dict, ans: float) -> list[str]:
    sig = p["sigma"]
    return [
        "σ is the standard deviation by definition of the parameterisation,",
        "so the variance is its square.",
        f"Var(X) = σ² = {_f(sig)}² = {ans}",
    ]


DERIVATIONS: dict[tuple[str, str], Callable[[dict, float], list[str]]] = {
    ("bernoulli", "mean"): _bernoulli_mean,
    ("bernoulli", "variance"): _bernoulli_var,
    ("binomial", "mean"): _binomial_mean,
    ("binomial", "variance"): _binomial_var,
    ("geometric", "mean"): _geometric_mean,
    ("geometric", "variance"): _geometric_var,
    ("negbinomial", "mean"): _negbinomial_mean,
    ("negbinomial", "variance"): _negbinomial_var,
    ("poisson", "mean"): _poisson_mean,
    ("poisson", "variance"): _poisson_var,
    ("hypergeometric", "mean"): _hypergeom_mean,
    ("hypergeometric", "variance"): _hypergeom_var,
    ("discrete_uniform", "mean"): _disc_uniform_mean,
    ("discrete_uniform", "variance"): _disc_uniform_var,
    ("continuous_uniform", "mean"): _cont_uniform_mean,
    ("continuous_uniform", "variance"): _cont_uniform_var,
    ("exponential", "mean"): _exponential_mean,
    ("exponential", "variance"): _exponential_var,
    ("gamma", "mean"): _gamma_mean,
    ("gamma", "variance"): _gamma_var,
    ("beta", "mean"): _beta_mean,
    ("beta", "variance"): _beta_var,
    ("normal", "mean"): _normal_mean,
    ("normal", "variance"): _normal_var,
}


def derivation(
    kind: str, ask: str, params: dict, answer: float = 0.0
) -> list[str]:
    """Worked derivation for a moment, or [] when this pair has none.

    `answer` is the graded key, handed to the derivation so it can state the
    result verbatim rather than re-round its own recomputation. Placed by each
    derivation rather than patched into the last line afterwards: a trailing
    remark often contains an "=" too, and rewriting it turned a note about the
    exponential's standard deviation into a claim that SD equals the variance.

    Empty rather than None so a generator can hand the result straight to
    `Problem.explain`, where an empty list means "fall back to the registry".
    """
    fn = DERIVATIONS.get((kind, ask))
    if fn is None:
        return []
    try:
        return fn(params, answer)
    except (KeyError, ZeroDivisionError, ValueError, TypeError):
        # A derivation must never take down the question it explains: a missing
        # param is a content bug, and falling back to the registry keeps the item
        # servable while it is fixed.
        return []


def variance_of(kind: str, params: dict) -> float:
    """The closed-form variance, for the generators that lacked a `variance` ask."""
    p = params
    if kind == "exponential":
        return 1.0 / p["lam"] ** 2
    if kind == "poisson":
        return float(p["lam"])
    if kind == "beta":
        a, b = p["alpha"], p["beta"]
        s = a + b
        return float(a * b / (s * s * (s + 1)))
    if kind == "hypergeometric":
        N, K, n = p["N"], p["K"], p["n"]
        pk = K / N
        return float(n * pk * (1 - pk) * (N - n) / (N - 1))
    raise KeyError(kind)


__all__ = ["DERIVATIONS", "derivation", "variance_of", "np"]
