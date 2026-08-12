"""Where each decision-math formula comes from.

Every one of these is a ratio or a difference whose *meaning* is the whole
lesson: ROI and percent change are the same arithmetic pointed at different
quantities, and elasticity is a ratio of two percent changes. Stating the formula
and substituting hides exactly the part that transfers.
"""
from __future__ import annotations

from engine.feedback.derive import DERIVATIONS, num


@DERIVATIONS.register("econ_decision", "opportunity_cost")
def _opportunity_cost(p: dict, ans: float) -> list[str]:
    values = p["values"]
    return [
        "Opportunity cost is what the choice *costs you in forgone alternatives*, "
        "which is the single best option given up — not the sum of all of them.",
        f"Taking ${values[0]} means giving up ${values[1]} and ${values[2]}; "
        f"only one of those could have been had.",
        f"Cost = the best forgone option = ${num(ans)}",
    ]


@DERIVATIONS.register("econ_decision", "marginal_net")
def _marginal_net(p: dict, ans: float) -> list[str]:
    mb, mc = p["mb"], p["mc"]
    return [
        "A marginal decision compares only what *this* unit adds, ignoring "
        "everything already spent.",
        "Net benefit = marginal benefit − marginal cost",
        f"= ${mb} − ${mc} = ${num(ans)}",
        "Positive means the unit is worth producing; the rule stops being "
        "profitable exactly where this hits zero.",
    ]


@DERIVATIONS.register("econ_decision", "expected_value")
def _expected_value(p: dict, ans: float) -> list[str]:
    return [
        "An expected value weights each outcome by how likely it is — the "
        "long-run average if the gamble were repeated many times.",
        "E = Σ (probability × payoff)",
        f"= {num(ans)}",
        "It is not what you will get on any single try; it is the fair price of "
        "the gamble.",
    ]


@DERIVATIONS.register("econ_decision", "percent_change")
def _percent_change(p: dict, ans: float) -> list[str]:
    old, new = p["old"], p["new"]
    return [
        "A percent change measures movement *relative to where it started*, so "
        "the original value is the denominator.",
        "% change = (new − old) / old × 100",
        f"= ({new} − {old}) / {old} × 100 = {num(new - old)}/{old} × 100",
        f"= {num(ans)}%",
        "Dividing by the new value instead is the usual slip, and it does not "
        "invert cleanly — a rise of 50% is undone by a fall of 33%.",
    ]


@DERIVATIONS.register("econ_decision", "roi")
def _roi(p: dict, ans: float) -> list[str]:
    cost, gain = p["cost"], p["gain"]
    return [
        "ROI is a percent change applied to money: the *profit* relative to what "
        "was risked to earn it.",
        "ROI = (gain − cost) / cost × 100",
        f"= (${gain} − ${cost}) / ${cost} × 100 = {num(gain - cost)}/{cost} × 100",
        f"= {num(ans)}%",
        "Using gain/cost instead returns the gross multiple, which is always "
        "100 percentage points higher.",
    ]


@DERIVATIONS.register("econ_decision", "elasticity")
def _elasticity(p: dict, ans: float) -> list[str]:
    dq, dp = p.get("dq"), p.get("dp")
    lines = [
        "Elasticity compares two *percent* changes, so it has no units — which is "
        "what lets it compare goods priced in completely different amounts.",
        "E = |%ΔQ / %ΔP|",
    ]
    if dq is not None and dp is not None:
        lines.append(f"= |{num(dq)}% / {num(dp)}%|")
    lines += [
        f"= {num(ans)}",
        "Above 1 the quantity reacts more than the price (elastic); below 1 it "
        "reacts less (inelastic), and revenue moves with the price.",
    ]
    return lines
