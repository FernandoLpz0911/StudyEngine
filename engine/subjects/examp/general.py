"""Derivations for the general-probability and distribution asks.

`moments.py` covered means and variances; these are the remaining Exam P asks
whose solution stated a rule and substituted. Counting and conditioning are
exactly where a memorised formula fails first — nCr and P(A|B) are two lines of
algebra and a whole way of thinking.
"""
from __future__ import annotations

from math import factorial, perm

from engine.feedback.derive import DERIVATIONS, num


@DERIVATIONS.register("combinatorics", "nCr")
def _ncr(p: dict, ans: float) -> list[str]:
    n, r = p["n"], p["r"]
    return [
        f"Choosing {r} from {n} without regard to order.",
        f"Ordered first: {n}·{n - 1}·… = P({n},{r}) = {perm(n, r)}",
        f"Each unordered choice was counted {r}! = {factorial(r)} times, once per "
        f"arrangement of the same {r} items.",
        f"C({n},{r}) = {perm(n, r)}/{factorial(r)} = {num(ans)}",
    ]


@DERIVATIONS.register("combinatorics", "nPr")
def _npr(p: dict, ans: float) -> list[str]:
    n, r = p["n"], p["r"]
    return [
        f"Fill {r} ordered positions from {n} distinct items.",
        f"The first has {n} choices, the second {n - 1}, and so on.",
        f"= {' × '.join(str(n - i) for i in range(r))} = {num(ans)}",
        f"Compactly {n}!/({n}−{r})! — the tail cancels the positions never used.",
    ]


@DERIVATIONS.register("combinatorics", "multinomial")
def _multinomial(p: dict, ans: float) -> list[str]:
    return [
        "Arrange all the items as if distinct, then divide out the orderings that "
        "cannot be told apart.",
        "  n! / (n₁!·n₂!·…) — one factorial per group of identical items.",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("addition_rule", "union_prob")
@DERIVATIONS.register("set_inclusion_exclusion", "union_prob")
def _union(p: dict, ans: float) -> list[str]:
    a = p.get("pa", p.get("a"))
    b = p.get("pb", p.get("b"))
    both = p.get("pab", p.get("inter", p.get("both")))
    return [
        "Adding P(A) + P(B) counts the overlap twice — it lies in both events.",
        f"{num(a)} + {num(b)} = {num(a + b)}",
        f"Subtract the shared part once: {num(a + b)} − {num(both)}",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("addition_rule", "either_or")
def _either_or(p: dict, ans: float) -> list[str]:
    return [
        "Mutually exclusive events cannot both happen, so there is no overlap to "
        "remove and the probabilities simply add.",
        "  P(A ∪ B) = P(A) + P(B)",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("set_inclusion_exclusion", "complement_prob")
def _complement(p: dict, ans: float) -> list[str]:
    return [
        "An event and its complement partition the sample space, so their "
        "probabilities must total 1.",
        "  P(Aᶜ) = 1 − P(A)",
        f"= {num(ans)}",
        "Computing the complement is often far less work than the event itself.",
    ]


@DERIVATIONS.register("conditional", "cond_prob")
def _cond_prob(p: dict, ans: float) -> list[str]:
    return [
        "Conditioning on B discards every outcome outside B, so B becomes the new "
        "sample space.",
        "  P(A|B) = P(A ∩ B) / P(B)",
        "The numerator is the part of A that survived; the denominator rescales so "
        "the restricted space still totals 1.",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("conditional", "joint_from_cond")
def _joint_from_cond(p: dict, ans: float) -> list[str]:
    return [
        "Rearranging the conditional definition gives the multiplication rule.",
        "  P(A ∩ B) = P(A|B)·P(B)",
        "Read it as: B happens, and then A happens given that it did.",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("counting_prob", "arrangement_prob")
def _arrangement(p: dict, ans: float) -> list[str]:
    return [
        "With every arrangement equally likely, probability is a ratio of counts.",
        "  P = favourable arrangements / total arrangements",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("counting_prob", "draw_prob")
def _draw_prob(p: dict, ans: float) -> list[str]:
    return [
        "Count the draws that qualify, then divide by every draw that could have "
        "happened — both counted the same way (order in both, or order in neither).",
        f"= {num(ans)}",
        "Mixing an ordered numerator with an unordered denominator is the usual "
        "error here.",
    ]


@DERIVATIONS.register("independence", "is_independent")
@DERIVATIONS.register("independence", "joint_indep")
def _independence(p: dict, ans: float) -> list[str]:
    return [
        "Independence means knowing B tells you nothing about A: P(A|B) = P(A).",
        "Substituting that into P(A ∩ B) = P(A|B)·P(B) collapses it to a product.",
        "  P(A ∩ B) = P(A)·P(B)",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("discrete_uniform", "pmf_eq")
def _du_pmf(p: dict, ans: float) -> list[str]:
    n = p["n"]
    return [
        f"All {n} outcomes are equally likely and their probabilities total 1.",
        f"So each carries 1/{n}.",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("poisson", "cdf_le")
def _pois_cdf_le(p: dict, ans: float) -> list[str]:
    lam, k = p["lam"], p["k"]
    return [
        f"P(X ≤ {k}) adds the masses of every outcome from 0 up to {k}.",
        f"  Σ_(i=0)^{k} e^(−{num(lam)})·{num(lam)}^i / i!",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("poisson", "cdf_ge")
def _pois_cdf_ge(p: dict, ans: float) -> list[str]:
    lam, k = p["lam"], p["k"]
    return [
        "An upper tail runs to infinity, so take the complement of the finite "
        "lower part instead.",
        f"  P(X ≥ {k}) = 1 − P(X ≤ {k - 1})",
        f"= 1 − Σ_(i=0)^{k - 1} e^(−{num(lam)})·{num(lam)}^i / i!",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("beta", "prob_interval")
def _beta_interval(p: dict, ans: float) -> list[str]:
    a, b, lo, hi = p["alpha"], p["beta"], p["lo"], p["hi"]
    return [
        "An interval probability is the area under the density between the two "
        "endpoints.",
        f"  P({num(lo)} < X < {num(hi)}) = F({num(hi)}) − F({num(lo)})",
        f"for the Beta(α = {a}, β = {b}) cdf.",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("marginal", "marginal_pdf")
def _marginal_pdf(p: dict, ans: float) -> list[str]:
    return [
        "A marginal forgets the other variable by adding over every value it "
        "could have taken.",
        "  P(X = x) = Σ_y p(x, y)",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("variance_generic", "sd")
def _sd(p: dict, ans: float) -> list[str]:
    return [
        "Variance is in squared units, so it cannot be compared with the values "
        "themselves. The square root puts it back on their scale.",
        "  SD(X) = √Var(X),  Var(X) = E[X²] − (E[X])²",
        f"= {num(ans)}",
    ]
