"""Loss and payment random variables: deductibles, limits, coinsurance, inflation.

Syllabus outcomes 2(e) and 2(f) — the part of Exam P that is actually *actuarial*.
Roughly one question in four of the SOA sample set opens "an insurance policy pays
for a random loss X subject to a deductible of d", and the concept graph covered
none of it.

Every generator here computes its answer and its worked solution from the same
closed form in the same function (ADR-0003), so the two cannot drift. The loss
distributions used are exponential and uniform, both on the syllabus and both with
tractable stop-loss integrals — the point being tested is the payment
transformation, not the integration.

The identity all of this hangs on:

    E[X] = E[min(X, d)]  +  E[(X - d)+]
           ^ retained       ^ paid by the insurer

so a question about what the insurer pays and one about what the policyholder
keeps are the same computation read from either end.
"""
from __future__ import annotations

import numpy as np

from engine.generation.base import Problem, make_mc_choices, register


def _exp_layer(lam: float, lo: float, hi: float | None = None) -> float:
    """E[min(X, hi)] - E[min(X, lo)] for X ~ Exponential(rate λ).

    The expected loss in the layer between `lo` and `hi`, since ∫ S(x) dx over the
    layer is exactly what the insurer pays for it. `hi=None` means an unlimited
    top, which is the ordinary-deductible case.
    """
    top = 0.0 if hi is None else float(np.exp(-lam * hi))
    return float((np.exp(-lam * lo) - top) / lam)


def _unif_limited(b: float, u: float) -> float:
    """E[min(X, u)] for X ~ Uniform(0, b), with u clamped into the support."""
    u = max(0.0, min(u, b))
    return float(u - u * u / (2 * b))


@register("insurance_deductible")
def gen_deductible(ask: str, ranges: dict, seed: int) -> Problem:
    """Ordinary deductible: the insurer pays (X - d)+, the insured retains min(X, d)."""
    rng = np.random.default_rng(seed)
    lam = round(float(rng.uniform(*ranges.get("lam", (0.2, 1.5)))), 2)
    mean = 1.0 / lam
    d = round(float(rng.uniform(0.2 * mean, 1.5 * mean)), 2)
    extra: dict = {"lam": lam, "d": d}

    if ask == "expected_payment":
        ans = round(_exp_layer(lam, d), 4)
        stmt = (
            f"An insurance policy pays for a random loss X subject to an ordinary "
            f"deductible of {d}. Losses follow X ~ Exponential(λ = {lam}). "
            f"Calculate the expected payment made by the insurer."
        )
        steps = [
            f"The insurer pays Y = max(X − {d}, 0).",
            f"E[Y] = ∫_{d}^∞ S(x) dx where S(x) = e^(−{lam}x).",
            f"= e^(−{lam}·{d}) / {lam}",
            f"= {ans}",
        ]
        wrongs = [round(mean, 4), round(mean - _exp_layer(lam, d), 4),
                  round(_exp_layer(lam, d) * float(np.exp(lam * d)), 4)]
    elif ask == "expected_retained":
        ans = round(mean - _exp_layer(lam, d), 4)
        stmt = (
            f"An insurance policy pays for a random loss X subject to an ordinary "
            f"deductible of {d}. Losses follow X ~ Exponential(λ = {lam}). "
            f"Calculate the expected amount of the loss NOT paid by the insurer."
        )
        steps = [
            f"The insured retains min(X, {d}), and E[X] = E[min(X,{d})] + E[(X−{d})+].",
            f"E[X] = 1/{lam} = {round(mean, 4)}",
            f"E[(X−{d})+] = e^(−{lam}·{d})/{lam} = {round(_exp_layer(lam, d), 4)}",
            f"E[min(X,{d})] = {round(mean, 4)} − {round(_exp_layer(lam, d), 4)} = {ans}",
        ]
        wrongs = [round(_exp_layer(lam, d), 4), round(mean, 4), round(d, 4)]
    elif ask == "prob_no_payment":
        ans = round(float(1 - np.exp(-lam * d)), 4)
        stmt = (
            f"An insurance policy pays for a random loss X subject to an ordinary "
            f"deductible of {d}. Losses follow X ~ Exponential(λ = {lam}). "
            f"Calculate the probability that the insurer makes no payment."
        )
        steps = [
            f"No payment happens exactly when the loss falls at or below {d}.",
            f"P(X ≤ {d}) = 1 − e^(−{lam}·{d})",
            f"= {ans}",
        ]
        wrongs = [round(float(np.exp(-lam * d)), 4), round(lam * d, 4),
                  round(float(1 - np.exp(-lam * d / 2)), 4)]
    elif ask == "variance_payment":
        ev = _exp_layer(lam, d)
        e2 = float(2 * np.exp(-lam * d) / lam ** 2)
        ans = round(e2 - ev * ev, 4)
        stmt = (
            f"An insurance policy pays for a random loss X subject to an ordinary "
            f"deductible of {d}. Losses follow X ~ Exponential(λ = {lam}). "
            f"Calculate the variance of the payment made by the insurer."
        )
        steps = [
            f"Y = max(X − {d}, 0), so E[Y] = e^(−{lam}·{d})/{lam} = {round(ev, 4)}.",
            f"E[Y²] = 2·e^(−{lam}·{d})/{lam}² = {round(e2, 4)}",
            f"Var(Y) = {round(e2, 4)} − {round(ev, 4)}² = {ans}",
        ]
        wrongs = [round(e2, 4), round(1 / lam ** 2, 4), round(ev, 4)]
    else:
        raise ValueError(f"Unknown ask '{ask}' for insurance_deductible")

    return Problem("insurance_deductible", ask, stmt, ans,
                   make_mc_choices(ans, wrongs, rng), params=extra, seed=seed,
                   explain=steps)


@register("insurance_limit")
def gen_limit(ask: str, ranges: dict, seed: int) -> Problem:
    """Policy limits: the insurer pays min(X, u), or the layer between d and u."""
    rng = np.random.default_rng(seed)
    b = round(float(rng.uniform(*ranges.get("b", (5.0, 20.0)))), 1)
    u = round(float(rng.uniform(0.3 * b, 0.9 * b)), 2)
    extra: dict = {"b": b, "u": u}

    if ask == "expected_payment_limit":
        ans = round(_unif_limited(b, u), 4)
        stmt = (
            f"Losses are uniformly distributed on (0, {b}). An insurance policy pays "
            f"the full loss up to a maximum payment of {u}. "
            f"Calculate the expected payment."
        )
        steps = [
            f"The insurer pays Y = min(X, {u}).",
            f"E[Y] = ∫_0^{u} (1 − x/{b}) dx",
            f"= {u} − {u}²/(2·{b})",
            f"= {ans}",
        ]
        wrongs = [round(b / 2, 4), round(u, 4), round(u * u / (2 * b), 4)]
    elif ask == "expected_payment_layer":
        d = round(float(rng.uniform(0.05 * b, 0.25 * b)), 2)
        if d >= u:
            d = round(u / 2, 2)
        ans = round(_unif_limited(b, u) - _unif_limited(b, d), 4)
        stmt = (
            f"Losses are uniformly distributed on (0, {b}). An insurance policy has an "
            f"ordinary deductible of {d} and a maximum covered loss of {u}. "
            f"Calculate the expected payment."
        )
        steps = [
            f"The insurer pays the layer between {d} and {u}: E[min(X,{u})] − E[min(X,{d})].",
            f"E[min(X,{u})] = {u} − {u}²/(2·{b}) = {round(_unif_limited(b, u), 4)}",
            f"E[min(X,{d})] = {d} − {d}²/(2·{b}) = {round(_unif_limited(b, d), 4)}",
            f"Difference = {ans}",
        ]
        extra["d"] = d
        wrongs = [round(_unif_limited(b, u), 4), round(u - d, 4),
                  round(_unif_limited(b, d), 4)]
    elif ask == "prob_limit_reached":
        ans = round(float((b - u) / b), 4)
        stmt = (
            f"Losses are uniformly distributed on (0, {b}). An insurance policy pays "
            f"the full loss up to a maximum payment of {u}. "
            f"Calculate the probability that the insurer pays the maximum."
        )
        steps = [
            f"The maximum is paid exactly when the loss reaches {u}.",
            f"P(X ≥ {u}) = ({b} − {u}) / {b}",
            f"= {ans}",
        ]
        wrongs = [round(u / b, 4), round(_unif_limited(b, u), 4), round(1 - u / b / 2, 4)]
    else:
        raise ValueError(f"Unknown ask '{ask}' for insurance_limit")

    return Problem("insurance_limit", ask, stmt, ans,
                   make_mc_choices(ans, wrongs, rng), params=extra, seed=seed,
                   explain=steps)


@register("insurance_coinsurance")
def gen_coinsurance(ask: str, ranges: dict, seed: int) -> Problem:
    """Coinsurance and inflation, the two multipliers that sit outside the layer.

    Inflation is the one that catches people: multiplying losses by (1+r) does
    *not* multiply the payment by (1+r), because the deductible does not inflate
    with them. E[((1+r)X − d)+] = (1+r)·E[(X − d/(1+r))+].
    """
    rng = np.random.default_rng(seed)
    lam = round(float(rng.uniform(*ranges.get("lam", (0.2, 1.5)))), 2)
    mean = 1.0 / lam
    d = round(float(rng.uniform(0.2 * mean, 1.2 * mean)), 2)
    extra: dict = {"lam": lam, "d": d}

    if ask == "expected_with_coinsurance":
        alpha = round(float(rng.choice([0.7, 0.75, 0.8, 0.85, 0.9])), 2)
        ans = round(alpha * _exp_layer(lam, d), 4)
        stmt = (
            f"Losses follow X ~ Exponential(λ = {lam}). A policy has an ordinary "
            f"deductible of {d} and then pays {int(alpha * 100)}% of the remainder. "
            f"Calculate the expected payment."
        )
        steps = [
            f"The insurer pays Y = {alpha}·max(X − {d}, 0).",
            f"E[(X − {d})+] = e^(−{lam}·{d})/{lam} = {round(_exp_layer(lam, d), 4)}",
            f"E[Y] = {alpha} × {round(_exp_layer(lam, d), 4)}",
            f"= {ans}",
        ]
        extra["alpha"] = alpha
        wrongs = [round(_exp_layer(lam, d), 4), round(alpha * mean, 4),
                  round(alpha * (mean - _exp_layer(lam, d)), 4)]
    elif ask == "expected_after_inflation":
        r = round(float(rng.choice([0.05, 0.08, 0.10, 0.15, 0.20])), 2)
        infl = 1 + r
        ans = round(infl * _exp_layer(lam, d / infl), 4)
        stmt = (
            f"Losses this year follow X ~ Exponential(λ = {lam}). Next year all losses "
            f"increase by {int(r * 100)}%, but the policy keeps its ordinary deductible "
            f"of {d}. Calculate the expected payment next year."
        )
        steps = [
            f"Next year's loss is {infl}X, so the insurer pays ({infl}X − {d})+.",
            f"({infl}X − {d})+ = {infl}·(X − {round(d / infl, 4)})+ — the deductible "
            f"is divided by the inflation factor, not multiplied.",
            f"E[(X − {round(d / infl, 4)})+] = e^(−{lam}·{round(d / infl, 4)})/{lam} "
            f"= {round(_exp_layer(lam, d / infl), 4)}",
            f"E[payment] = {infl} × {round(_exp_layer(lam, d / infl), 4)} = {ans}",
        ]
        extra["r"] = r
        wrongs = [round(infl * _exp_layer(lam, d), 4), round(_exp_layer(lam, d), 4),
                  round(infl * mean, 4)]
    else:
        raise ValueError(f"Unknown ask '{ask}' for insurance_coinsurance")

    return Problem("insurance_coinsurance", ask, stmt, ans,
                   make_mc_choices(ans, wrongs, rng), params=extra, seed=seed,
                   explain=steps)
