"""Exam FM problems on refinancing a loan and on matching assets to debts."""
from __future__ import annotations

import numpy as np

from engine.feedback.derive import DERIVATIONS, num
from engine.feedback.solve import register_solver
from engine.generation.base import Problem, register
from engine.subjects.examfm.generators import _apv, _result, pct, usd

MATCH = ["amount_today", "maturity_value", "dedicated_cost"]
REFINANCE = ["new_payment", "payment_saved"]


def _split(p: dict) -> tuple[float, float]:
    """What the debt is worth today, and the share of it to put in the shorter bond."""
    today = p["debt"] * (1 + p["i"]) ** -p["due"]
    return today, (p["t2"] - p["due"]) / (p["t2"] - p["t1"])


@register("fm_match")
def gen_fm_match(ask: str, params: dict, seed: int) -> Problem:
    rng = np.random.default_rng(seed)
    family = ask if ask in MATCH else str(rng.choice(MATCH))
    if family == "dedicated_cost":
        return _dedicated(seed, rng)

    due = int(rng.integers(4, 11))
    before, after = (int(d) for d in rng.choice(np.arange(1, 5), 2, replace=False))
    p = {
        "debt": int(rng.integers(20, 200)) * 500, "due": due,
        "i": round(float(rng.uniform(0.03, 0.08)), 3),
        "t1": max(1, due - before), "t2": due + after,
    }
    today, share = _split(p)
    if family == "amount_today":
        answer = today * share
        wrongs = [today * (1 - share), today / 2, p["debt"] * share]
        goal = f"How much should it put in the {p['t1']}-year bond today?"
    else:
        cost = today * (1 - share)
        answer = cost * (1 + p["i"]) ** p["t2"]
        wrongs = [today * share * (1 + p["i"]) ** p["t2"], cost, p["debt"] * (1 - share)]
        goal = f"What should the {p['t2']}-year bond pay when it matures?"
    statement = (
        f"A company owes {usd(p['debt'])} in {due} years. It will cover the debt with a "
        f"{p['t1']}-year and a {p['t2']}-year zero-coupon bond, so that the present values and "
        f"the durations of the bonds and the debt match at an annual effective rate of "
        f"{pct(p['i'])}. {goal} Round to 2 decimals."
    )
    return _result("fm_match", family, statement, answer, wrongs, p, seed, rng)


def _bonds(p: dict) -> tuple[float, float, float, float]:
    """The face amount and the price of the one-year bond, then of the two-year bond."""
    r1, y1, r2, y2 = p["r1"], p["y1"], p["r2"], p["y2"]
    face2 = p["d2"] / (1 + r2)
    face1 = (p["d1"] - face2 * r2) / (1 + r1)
    price1 = face1 * (1 + r1) / (1 + y1)
    price2 = face2 * (r2 / (1 + y2) + (1 + r2) / (1 + y2) ** 2)
    return face1, price1, face2, price2


def _dedicated(seed: int, rng: np.random.Generator) -> Problem:
    r1, y1, r2, y2 = (round(float(x), 3) for x in rng.uniform(0.03, 0.08, 4))
    p = {"d1": int(rng.integers(10, 60)) * 500, "d2": int(rng.integers(10, 60)) * 500,
         "r1": r1, "y1": y1, "r2": r2, "y2": y2}
    _, price1, _, price2 = _bonds(p)
    answer = price1 + price2
    wrongs = [
        p["d1"] / (1 + y1) + price2,                   # forgets the coupon paid in year 1
        p["d1"] / (1 + y1) + p["d2"] / (1 + y2) ** 2,  # treats both as zero-coupon bonds
        p["d1"] + p["d2"],
    ]
    statement = (
        f"A company must pay {usd(p['d1'])} in one year and {usd(p['d2'])} in two years. It "
        f"buys two bonds with annual coupons so that their payments match the debts exactly: a "
        f"1-year bond with a {pct(r1)} coupon that yields {pct(y1)}, and a 2-year bond with a "
        f"{pct(r2)} coupon that yields {pct(y2)}. Both are redeemed at par. What do the bonds "
        f"cost in total? Round to 2 decimals."
    )
    return _result("fm_match", "dedicated_cost", statement, answer, wrongs, p, seed, rng)


def _refinance(p: dict) -> tuple[float, float, float]:
    """The old payment, the balance when the loan is refinanced, and the new payment."""
    old = p["loan"] / _apv(p["i"], p["n"])
    balance = old * _apv(p["i"], p["n"] - p["k"])
    return old, balance, balance / _apv(p["j"], p["m"])


@register("fm_refinance")
def gen_fm_refinance(ask: str, params: dict, seed: int) -> Problem:
    rng = np.random.default_rng(seed)
    family = ask if ask in REFINANCE else str(rng.choice(REFINANCE))
    n = int(rng.integers(10, 26))
    k = int(rng.integers(3, n - 4))
    i = round(float(rng.uniform(0.055, 0.09)), 3)
    p = {"loan": int(rng.integers(20, 400)) * 1000, "i": i, "n": n, "k": k,
         "j": round(i - float(rng.uniform(0.01, 0.025)), 3), "m": n - k}
    if family == "new_payment":
        p["m"] += int(rng.integers(0, 6))
    old, balance, new = _refinance(p)
    paid_off = p["loan"] * (1 - k / n)
    if family == "new_payment":
        answer = new
        wrongs = [p["loan"] / _apv(p["j"], p["m"]), paid_off / _apv(p["j"], p["m"]),
                  balance / _apv(i, p["m"])]
        goal = f"repaid over {p['m']} years. Find the new payment."
    else:
        answer = old - new
        wrongs = [old - p["loan"] / _apv(p["j"], n), old - paid_off / _apv(p["j"], p["m"]),
                  balance * (i - p["j"])]
        goal = "with the same final payment date. How much smaller is each payment?"
    statement = (
        f"A {usd(p['loan'])} loan at an annual effective rate of {pct(i)} is repaid by {n} level "
        f"year-end payments. Just after payment {k}, the balance is refinanced at {pct(p['j'])}, "
        f"{goal} Round to 2 decimals."
    )
    return _result("fm_refinance", family, statement, answer, wrongs, p, seed, rng)


@DERIVATIONS.register("fm_match", "amount_today")
def _amount_today(p: dict, ans: float) -> list[str]:
    today, share = _split(p)
    return [
        f"The debt is worth {num(p['debt'])}·v^{p['due']} = {num(today, 2)} today, so the two "
        "bonds together must cost that much.",
        "A zero-coupon bond's duration is its term. The average term, weighted by cost, must be "
        f"{p['due']}.",
        f"  w·{p['t1']} + (1 − w)·{p['t2']} = {p['due']}, so w = {num(share, 4)}",
        f"{p['t1']}-year bond: w·{num(today, 2)} = {num(ans)}",
        "The bond whose term is closer to the due date gets the larger share.",
    ]


@DERIVATIONS.register("fm_match", "maturity_value")
def _maturity_value(p: dict, ans: float) -> list[str]:
    today, share = _split(p)
    cost = today * (1 - share)
    return [
        f"The debt is worth {num(p['debt'])}·v^{p['due']} = {num(today, 2)} today.",
        f"  w·{p['t1']} + (1 − w)·{p['t2']} = {p['due']}, so 1 − w = {num(1 - share, 4)}",
        f"The {p['t2']}-year bond costs {num(cost, 2)} today.",
        f"It grows for {p['t2']} years: {num(cost, 2)}·{num(1 + p['i'])}^{p['t2']} = {num(ans)}",
    ]


@DERIVATIONS.register("fm_match", "dedicated_cost")
def _dedicated_cost(p: dict, ans: float) -> list[str]:
    face1, price1, face2, price2 = _bonds(p)
    return [
        "Start with the last debt, because the longer bond also pays a coupon in year 1.",
        f"2-year bond: face·{num(1 + p['r2'])} = {num(p['d2'])}, so face = {num(face2, 2)}",
        f"Its coupon pays {num(face2 * p['r2'], 2)} in year 1, which leaves "
        f"{num(p['d1'] - face2 * p['r2'], 2)} for the 1-year bond.",
        f"1-year bond: face·{num(1 + p['r1'])} = that amount, so face = {num(face1, 2)}",
        f"Price each bond at its own yield: {num(price1, 2)} + {num(price2, 2)} = {num(ans)}",
    ]


@DERIVATIONS.register("fm_refinance", "new_payment")
def _new_payment(p: dict, ans: float) -> list[str]:
    old, balance, _ = _refinance(p)
    return [
        f"Old payment = {num(p['loan'])}/a_{p['n']} at {pct(p['i'])} = {num(old, 2)}",
        f"{p['n'] - p['k']} payments were left, so the balance is what they are worth at the old "
        f"rate: {num(balance, 2)}",
        "That balance is a new loan at the new rate and term.",
        f"New payment = {num(balance, 2)}/a_{p['m']} at {pct(p['j'])} = {num(ans)}",
    ]


@DERIVATIONS.register("fm_refinance", "payment_saved")
def _payment_saved(p: dict, ans: float) -> list[str]:
    old, _, new = _refinance(p)
    return [
        *_new_payment(p, new),
        f"Saved per payment = {num(old, 2)} − {num(new, 2)} = {num(ans)}",
    ]


@register_solver("fm_match")
@register_solver("fm_refinance")
def solve_matching(kind: str, ask: str, p: dict) -> list[str]:
    if kind == "fm_refinance":
        old, _, new = _refinance(p)
        answer = new if ask == "new_payment" else old - new
    elif ask == "dedicated_cost":
        _, price1, _, price2 = _bonds(p)
        answer = price1 + price2
    else:
        today, share = _split(p)
        answer = today * share
        if ask == "maturity_value":
            answer = today * (1 - share) * (1 + p["i"]) ** p["t2"]
    return DERIVATIONS.steps(kind, ask, p, answer)
