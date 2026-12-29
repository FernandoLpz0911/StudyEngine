"""Exam FM (Financial Mathematics) problems."""
from __future__ import annotations

from math import exp, log

import numpy as np

from engine.generation.base import Problem, asked_decimals, make_mc_choices, register

COMPOUND = ["future_value", "present_value", "effective_rate", "simple_interest",
            "discount_factor", "effective_discount", "nominal_discount",
            "force_from_i", "real_rate"]
ANNUITY = ["annuity_pv", "annuity_fv", "perpetuity", "loan_payment",
           "annuity_due_pv", "annuity_due_fv", "perpetuity_due", "deferred",
           "mthly", "continuous", "increasing", "decreasing", "geometric",
           "solve_term"]
VARFORCE = ["accum", "accum_const"]
LOAN = ["balance_prospective", "balance_retrospective", "interest_portion",
        "principal_portion", "balloon", "sinking_fund"]
BOND = ["price", "premium_discount", "book_value", "amort_premium",
        "accumulated_reinvest", "callable_price"]
YIELD = ["irr", "dollar_weighted", "time_weighted"]
TERM = ["forward", "pv_spot"]
DURATION = ["macaulay", "modified", "convexity", "pv_change"]
OFTEN = {2: "semiannually", 4: "quarterly", 12: "monthly"}


def usd(amount: float) -> str:
    return f"${amount:,.2f}".removesuffix(".00")


def pct(rate: float) -> str:
    return f"{rate * 100:g}%"


def _apv(i: float, n: float) -> float:
    """Annuity-immediate present-value factor a_n|i."""
    return (1 - (1 + i) ** -n) / i


def _afv(i: float, n: float) -> float:
    """Annuity-immediate accumulated-value factor s_n|i."""
    return ((1 + i) ** n - 1) / i


def _irr(cfs: list[float]) -> float:
    """Bisection for the rate with NPV(cfs) = 0 (cfs[t] at time t)."""
    def npv(r: float) -> float:
        return sum(c * (1 + r) ** (-t) for t, c in enumerate(cfs))

    lo, hi = -0.99, 1.0  # a project that loses money has a negative rate
    for _ in range(200):
        mid = (lo + hi) / 2
        if npv(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _result(kind, family, statement, answer, wrongs, extra, seed, rng):
    decimals = max(3, asked_decimals(statement) or 0)
    return Problem(kind, family, statement, round(answer, decimals),
                   make_mc_choices(answer, wrongs, rng, decimals), params=extra, seed=seed)


@register("fm_compound")
def gen_fm_compound(ask: str, params: dict, seed: int) -> Problem:
    rng = np.random.default_rng(seed)
    family = ask if ask in COMPOUND else str(rng.choice(COMPOUND))
    i = round(float(rng.uniform(0.02, 0.10)), 3)
    n = int(rng.integers(2, 16))

    if family == "future_value":
        pv = round(float(rng.uniform(500, 5000)), 2)
        answer = pv * (1 + i) ** n
        wrongs = [pv * (1 + i * n), pv * (1 - i) ** n, pv * (1 + i) ** -n]
        statement = (
            f"You invest {usd(pv)} at an annual effective rate of {pct(i)}. What is its "
            f"accumulated value after {n} years? Round to 2 decimals."
        )
        extra = {"pv": pv, "i": i, "n": n}
    elif family == "present_value":
        fv = round(float(rng.uniform(1000, 8000)), 2)
        answer = fv * (1 + i) ** -n
        wrongs = [fv * (1 + i) ** n, fv / (1 + i * n), fv * (1 - i) ** n]
        statement = (
            f"A payment of {usd(fv)} is due in {n} years. At an annual effective rate of "
            f"{pct(i)}, what is its present value? Round to 2 decimals."
        )
        extra = {"fv": fv, "i": i, "n": n}
    elif family == "simple_interest":
        p = round(float(rng.uniform(500, 5000)), 2)
        answer = p * (1 + i * n)
        wrongs = [p * (1 + i) ** n, p * (1 + i), p * i * n]
        statement = (
            f"{usd(p)} is invested at a simple interest rate of {pct(i)} per year. What is its "
            f"accumulated value after {n} years? Round to 2 decimals."
        )
        extra = {"p": p, "i": i, "n": n, "simple": 1}
    elif family == "discount_factor":
        answer = 1 / (1 + i)
        wrongs = [1 - i, 1 / (1 - i), i / (1 + i)]
        statement = (
            f"The annual effective interest rate is {pct(i)}. What is the one-year discount "
            "factor v, as a decimal? Round to 3 decimals."
        )
        extra = {"i": i}
    elif family == "effective_discount":
        answer = i / (1 + i)
        wrongs = [i, i * (1 + i), 1 / (1 + i)]
        statement = (
            f"The annual effective interest rate is {pct(i)}. What is the annual effective "
            "discount rate d, as a decimal? Round to 3 decimals."
        )
        extra = {"i": i}
    elif family == "nominal_discount":
        m = int(rng.choice([2, 4, 12]))
        answer = m * (1 - (1 + i) ** (-1 / m))
        wrongs = [i / (1 + i), m * ((1 + i) ** (1 / m) - 1), i]
        statement = (
            f"The annual effective interest rate is {pct(i)}. Find the nominal annual discount "
            f"rate convertible {OFTEN[m]}, as a decimal. Round to 4 decimals."
        )
        extra = {"i": i, "m": m}
    elif family == "force_from_i":
        answer = log(1 + i)
        wrongs = [i, i / (1 + i), exp(i) - 1]
        statement = (
            f"The annual effective interest rate is {pct(i)}. What is the (constant) force of "
            "interest δ, as a decimal? Round to 4 decimals."
        )
        extra = {"i": i}
    elif family == "real_rate":
        infl = round(float(rng.uniform(0.01, 0.05)), 3)
        answer = (1 + i) / (1 + infl) - 1
        wrongs = [i - infl, i + infl, (1 + i) * (1 + infl) - 1]
        statement = (
            f"The annual effective rate is {pct(i)} and inflation is {pct(infl)}. What is the "
            "real rate of interest, as a decimal? Round to 4 decimals."
        )
        extra = {"i": i, "infl": infl}
    else:
        nominal = round(float(rng.uniform(0.04, 0.12)), 3)
        m = int(rng.choice([2, 4, 12]))
        answer = ((1 + nominal / m) ** m - 1) * 100
        wrongs = [nominal * 100, ((1 + nominal) ** m - 1) * 100, nominal / m * 100]
        statement = (
            f"A nominal annual rate of {pct(nominal)} is compounded {OFTEN[m]}. What is the "
            "annual effective rate, as a percentage? Round to 2 decimals."
        )
        family = "effective_rate"
        extra = {"nominal": nominal, "m": m}

    return _result("fm_compound", family, statement, answer, wrongs, extra, seed, rng)


@register("fm_varforce")
def gen_fm_varforce(ask: str, params: dict, seed: int) -> Problem:
    rng = np.random.default_rng(seed)
    family = ask if ask in VARFORCE else str(rng.choice(VARFORCE))
    p = round(float(rng.uniform(500, 5000)), 2)
    t = int(rng.integers(3, 11))

    if family == "accum_const":
        delta = round(float(rng.uniform(0.03, 0.08)), 3)
        answer = p * exp(delta * t)
        wrongs = [p * (1 + delta) ** t, p * exp(delta), p * (1 + delta * t)]
        statement = (
            f"Under a constant force of interest δ = {delta}, {usd(p)} is invested. What is "
            f"its accumulated value after {t} years? Round to 2 decimals."
        )
        extra = {"p": p, "delta": delta, "t": t}
    else:
        a = round(float(rng.uniform(0.02, 0.05)), 3)
        b = round(float(rng.uniform(0.004, 0.015)), 3)
        factor = exp(a * t + b * t * t / 2)
        answer = p * factor
        wrongs = [p * exp(a * t), p * exp((a + b * t) * t), p * (1 + a * t)]
        statement = (
            f"The force of interest is δ(t) = {a} + {b}·t. {usd(p)} is invested at time 0. "
            f"Find its accumulated value at time {t}. Round to 2 decimals."
        )
        extra = {"p": p, "a": a, "b": b, "t": t}

    return _result("fm_varforce", family, statement, answer, wrongs, extra, seed, rng)


@register("fm_annuity")
def gen_fm_annuity(ask: str, params: dict, seed: int) -> Problem:
    rng = np.random.default_rng(seed)
    family = ask if ask in ANNUITY else str(rng.choice(ANNUITY))
    i = round(float(rng.uniform(0.03, 0.10)), 3)
    n = int(rng.integers(3, 21))
    pmt = round(float(rng.uniform(100, 1000)), 2)

    if family == "annuity_pv":
        answer = pmt * _apv(i, n)
        wrongs = [pmt * (1 - (1 + i) ** -n), pmt * n, pmt / i]
        statement = (
            f"An annuity-immediate pays {usd(pmt)} at the end of each year for {n} years at "
            f"annual effective rate {pct(i)}. Find its present value. Round to 2 decimals."
        )
        extra = {"pmt": pmt, "i": i, "n": n}
    elif family == "annuity_fv":
        answer = pmt * _afv(i, n)
        wrongs = [pmt * ((1 + i) ** n - 1), pmt * n, pmt * (1 + i) ** n]
        statement = (
            f"An annuity-immediate pays {usd(pmt)} at the end of each year for {n} years at "
            f"annual effective rate {pct(i)}. Find its accumulated value. Round to 2 decimals."
        )
        extra = {"pmt": pmt, "i": i, "n": n}
    elif family == "annuity_due_pv":
        answer = pmt * _apv(i, n) * (1 + i)
        wrongs = [pmt * _apv(i, n), pmt * _afv(i, n) * (1 + i), pmt * n]
        statement = (
            f"An annuity-due pays {usd(pmt)} at the start of each year for {n} years at annual "
            f"effective rate {pct(i)}. Find its present value. Round to 2 decimals."
        )
        extra = {"pmt": pmt, "i": i, "n": n}
    elif family == "annuity_due_fv":
        answer = pmt * _afv(i, n) * (1 + i)
        wrongs = [pmt * _afv(i, n), pmt * _apv(i, n) * (1 + i), pmt * n]
        statement = (
            f"An annuity-due pays {usd(pmt)} at the start of each year for {n} years at annual "
            f"effective rate {pct(i)}. Find its accumulated value. Round to 2 decimals."
        )
        extra = {"pmt": pmt, "i": i, "n": n}
    elif family == "perpetuity":
        answer = pmt / i
        wrongs = [pmt * i, pmt / (1 + i), pmt * (1 + i) / i]
        statement = (
            f"A perpetuity-immediate pays {usd(pmt)} at the end of each year forever at annual "
            f"effective rate {pct(i)}. Find its present value. Round to 2 decimals."
        )
        extra = {"pmt": pmt, "i": i}
    elif family == "perpetuity_due":
        answer = pmt * (1 + i) / i
        wrongs = [pmt / i, pmt / (1 - i), pmt * i]
        statement = (
            f"A perpetuity-due pays {usd(pmt)} at the start of each year forever at annual "
            f"effective rate {pct(i)}. Find its present value. Round to 2 decimals."
        )
        extra = {"pmt": pmt, "i": i}
    elif family == "deferred":
        k = int(rng.integers(2, 8))
        answer = pmt * _apv(i, n) * (1 + i) ** -k
        wrongs = [pmt * _apv(i, n), pmt * _apv(i, n + k), pmt * _apv(i, n) * (1 + i) ** k]
        statement = (
            f"An annuity pays {usd(pmt)} a year for {n} years. The first payment is {k + 1} "
            f"years from now. At an annual effective rate of {pct(i)}, find its present value "
            "today. Round to 2 decimals."
        )
        extra = {"pmt": pmt, "i": i, "n": n, "k": k}
    elif family == "mthly":
        m = int(rng.choice([2, 4, 12]))
        im = m * ((1 + i) ** (1 / m) - 1)
        answer = pmt * (1 - (1 + i) ** -n) / im
        wrongs = [pmt * _apv(i, n), pmt * (1 - (1 + i) ** -n) / i, pmt * n]
        statement = (
            f"An annuity pays {usd(pmt)} per year, paid {OFTEN[m]} in level installments at "
            f"the end of each period, for {n} years at annual effective rate {pct(i)}. Find "
            "its present value. Round to 2 decimals."
        )
        extra = {"pmt": pmt, "i": i, "n": n, "m": m}
    elif family == "continuous":
        delta = log(1 + i)
        answer = pmt * (1 - (1 + i) ** -n) / delta
        wrongs = [pmt * _apv(i, n), pmt * (1 - (1 + i) ** -n) / i, pmt * n]
        statement = (
            f"A continuous annuity pays at an annual rate of {usd(pmt)} for {n} years at "
            f"annual effective rate {pct(i)}. Find its present value. Round to 2 decimals."
        )
        extra = {"pmt": pmt, "i": i, "n": n}
    elif family == "increasing":
        adue = _apv(i, n) * (1 + i)
        answer = pmt * (adue - n * (1 + i) ** -n) / i
        wrongs = [pmt * _apv(i, n), pmt * n * (n + 1) / 2, pmt * (n - _apv(i, n)) / i]
        statement = (
            f"An annuity pays {usd(pmt)} at the end of year 1, {usd(2 * pmt)} at the end of "
            f"year 2, and so on, rising by {usd(pmt)} each year for {n} years. At an annual "
            f"effective rate of {pct(i)}, find its present value. Round to 2 decimals."
        )
        extra = {"pmt": pmt, "i": i, "n": n}
    elif family == "decreasing":
        answer = pmt * (n - _apv(i, n)) / i
        wrongs = [pmt * _apv(i, n), pmt * n * (n + 1) / 2,
                  pmt * (_apv(i, n) * (1 + i) - n * (1 + i) ** -n) / i]
        statement = (
            f"An annuity pays {usd(n * pmt)} at the end of year 1. Each later payment is "
            f"{usd(pmt)} smaller, and the last, at the end of year {n}, is {usd(pmt)}. At an "
            f"annual effective rate of {pct(i)}, find its present value. Round to 2 decimals."
        )
        extra = {"pmt": pmt, "i": i, "n": n}
    elif family == "geometric":
        g = round(float(rng.uniform(0.01, min(0.04, i - 0.005))), 3)
        ratio = (1 + g) / (1 + i)
        answer = pmt * (1 - ratio ** n) / (i - g)
        wrongs = [pmt * _apv(i, n), pmt * (1 - ratio ** n) / (i + g), pmt * n]
        statement = (
            f"An annuity makes {n} yearly payments. The first is {usd(pmt)} at the end of year "
            f"1, and each later one is {pct(g)} larger than the one before. At an annual "
            f"effective rate of {pct(i)}, find its present value. Round to 2 decimals."
        )
        extra = {"pmt": pmt, "i": i, "n": n, "g": g}
    elif family == "solve_term":
        loan = round(float(rng.uniform(2000, 8000)), 2)
        pmt = round(loan * i / (1 - (1 + i) ** -int(rng.integers(5, 15))) * 1.1, 2)
        answer = -log(1 - loan * i / pmt) / log(1 + i)
        wrongs = [loan / pmt, loan * i / pmt, loan / (pmt - loan * i)]
        statement = (
            f"A loan of {usd(loan)} at annual effective rate {pct(i)} is repaid by level "
            f"payments of {usd(pmt)} at year-end. How many payments (n, possibly fractional) "
            "are needed? Round to 3 decimals."
        )
        extra = {"loan": loan, "i": i, "pmt": pmt}
    else:
        loan = round(float(rng.uniform(2000, 20000)), 2)
        answer = loan * i / (1 - (1 + i) ** -n)
        wrongs = [loan / n, loan * i, loan * i / (1 - (1 + i) ** n)]
        statement = (
            f"A loan of {usd(loan)} is repaid with level annual payments over {n} years at "
            f"annual effective rate {pct(i)}. Find the annual payment. Round to 2 decimals."
        )
        family = "loan_payment"
        extra = {"loan": loan, "i": i, "n": n}

    return _result("fm_annuity", family, statement, answer, wrongs, extra, seed, rng)


@register("fm_loan")
def gen_fm_loan(ask: str, params: dict, seed: int) -> Problem:
    rng = np.random.default_rng(seed)
    family = ask if ask in LOAN else str(rng.choice(LOAN))
    i = round(float(rng.uniform(0.03, 0.09)), 3)
    n = int(rng.integers(6, 21))
    loan = round(float(rng.uniform(5000, 30000)), 2)
    pmt = loan * i / (1 - (1 + i) ** -n)
    k = int(rng.integers(1, n))

    if family == "balance_prospective":
        answer = pmt * _apv(i, n - k)
        wrongs = [pmt * _apv(i, k), loan - pmt * k, pmt * (n - k)]
        statement = (
            f"A {usd(loan)} loan at an annual effective rate of {pct(i)} is repaid by {n} "
            f"level year-end payments. Find the outstanding balance just after payment {k}. "
            "Round to 2 decimals."
        )
        extra = {"loan": loan, "i": i, "n": n, "k": k}
    elif family == "balance_retrospective":
        pmt = round(pmt, 2)
        answer = loan * (1 + i) ** k - pmt * _afv(i, k)
        wrongs = [loan - pmt * k, loan * (1 + i) ** k, (loan - pmt * k) * (1 + i) ** k]
        statement = (
            f"A {usd(loan)} loan at an annual effective rate of {pct(i)} is repaid by level "
            f"year-end payments of {usd(pmt)}. Find the outstanding balance just after payment "
            f"{k}. Round to 2 decimals."
        )
        extra = {"loan": loan, "i": i, "pmt": pmt, "k": k}
    elif family == "interest_portion":
        answer = pmt * (1 - (1 + i) ** -(n - k + 1))
        wrongs = [pmt * (1 + i) ** -(n - k + 1), pmt * i, i * loan]
        statement = (
            f"A {usd(loan)} loan at an annual effective rate of {pct(i)} is repaid by {n} "
            f"level year-end payments. How much of payment {k} is interest? Round to 2 "
            "decimals."
        )
        extra = {"loan": loan, "i": i, "n": n, "k": k}
    elif family == "principal_portion":
        answer = pmt * (1 + i) ** -(n - k + 1)
        wrongs = [pmt * (1 - (1 + i) ** -(n - k + 1)), pmt / n, pmt * i]
        statement = (
            f"A {usd(loan)} loan at an annual effective rate of {pct(i)} is repaid by {n} "
            f"level year-end payments. How much of payment {k} is principal? Round to 2 "
            "decimals."
        )
        extra = {"loan": loan, "i": i, "n": n, "k": k}
    elif family == "balloon":
        # Paying a little extra each year makes the last payment 10 to 80% smaller.
        extra_paid = float(rng.uniform(0.1, 0.8)) * pmt / (_afv(i, n - 1) * (1 + i))
        r = round(pmt + extra_paid, 2)
        bal = loan * (1 + i) ** (n - 1) - r * _afv(i, n - 1)
        answer = bal * (1 + i)
        wrongs = [r, bal, r * (1 + i)]
        statement = (
            f"A {usd(loan)} loan at an annual effective rate of {pct(i)} is repaid by payments "
            f"of {usd(r)} for {n - 1} years, then a smaller final payment at the end of year "
            f"{n} that clears the balance. Find that final payment. Round to 2 decimals."
        )
        extra = {"loan": loan, "i": i, "n": n, "r": r}
    else:
        j = round(float(rng.uniform(0.02, i)), 3)
        deposit = loan / _afv(j, n)
        answer = loan * i + deposit
        wrongs = [loan * i, deposit, loan * i + loan / n]
        statement = (
            f"A {usd(loan)} loan charges interest at {pct(i)} a year, paid annually. The "
            f"borrower also funds a sinking fund earning {pct(j)} to repay the {usd(loan)} "
            f"principal in {n} years. Find the borrower's total payment each year. Round to 2 "
            "decimals."
        )
        extra = {"loan": loan, "i": i, "j": j, "n": n}

    return _result("fm_loan", family, statement, answer, wrongs, extra, seed, rng)


@register("fm_bond")
def gen_fm_bond(ask: str, params: dict, seed: int) -> Problem:
    rng = np.random.default_rng(seed)
    family = ask if ask in BOND else str(rng.choice(BOND))
    face = float(rng.choice([1000, 5000]))
    r = round(float(rng.uniform(0.03, 0.07)), 3)     # coupon rate / period
    i = round(float(rng.uniform(0.03, 0.07)), 3)     # yield / period
    n = int(rng.integers(5, 21))
    c = face                                          # redeem at par
    coupon = face * r
    price = coupon * _apv(i, n) + c * (1 + i) ** -n

    if family == "premium_discount":
        answer = price - c
        wrongs = [c - price, coupon * _apv(i, n), price]
        statement = (
            f"A {n}-year bond, face {usd(face)}, coupon rate {pct(r)}, redeemed at par, is "
            f"priced at yield {pct(i)}. Find the premium (price − redemption); a negative "
            "value is a discount. Round to 2 decimals."
        )
        extra = {"face": face, "r": r, "i": i, "n": n}
    elif family == "book_value":
        t = int(rng.integers(1, n))
        answer = coupon * _apv(i, n - t) + c * (1 + i) ** -(n - t)
        wrongs = [price, coupon * _apv(i, t) + c * (1 + i) ** -t, c]
        statement = (
            f"A {n}-year bond, face {usd(face)}, coupon rate {pct(r)}, redeemed at par, yields "
            f"{pct(i)}. Find its book value just after coupon {t}. Round to 2 decimals."
        )
        extra = {"face": face, "r": r, "i": i, "n": n, "t": t}
    elif family == "amort_premium":
        t = int(rng.integers(1, n + 1))
        bv_prev = coupon * _apv(i, n - t + 1) + c * (1 + i) ** -(n - t + 1)
        answer = coupon - i * bv_prev          # premium write-down in period t
        wrongs = [i * bv_prev, coupon, coupon - i * c]
        statement = (
            f"A {n}-year bond, face {usd(face)}, coupon rate {pct(r)}, redeemed at par, yields "
            f"{pct(i)}. Find the amount of premium written down in coupon period {t}. A "
            "negative value is a discount written up. Round to 2 decimals."
        )
        extra = {"face": face, "r": r, "i": i, "n": n, "t": t}
    elif family == "accumulated_reinvest":
        j = round(float(rng.uniform(0.02, 0.06)), 3)
        answer = coupon * _afv(j, n) + c
        wrongs = [coupon * _afv(i, n) + c, coupon * n + c, coupon * _afv(j, n)]
        statement = (
            f"A {n}-year bond, face {usd(face)}, coupon rate {pct(r)}, is redeemed at par. "
            f"Coupons are reinvested at {pct(j)}. Find the total accumulated value at "
            "maturity, including the redemption. Round to 2 decimals."
        )
        extra = {"face": face, "r": r, "j": j, "n": n}
    elif family == "callable_price":
        n1 = int(rng.integers(5, 11))
        n2 = n1 + int(rng.integers(3, 8))
        p1 = coupon * _apv(i, n1) + c * (1 + i) ** -n1
        p2 = coupon * _apv(i, n2) + c * (1 + i) ** -n2
        answer = min(p1, p2)
        wrongs = [max(p1, p2), (p1 + p2) / 2, c]
        statement = (
            f"A bond, face {usd(face)}, coupon rate {pct(r)}, is callable at par at the end of "
            f"year {n1} or year {n2}. Find the highest price that guarantees a yield of at "
            f"least {pct(i)}. Round to 2 decimals."
        )
        extra = {"face": face, "r": r, "i": i, "n1": n1, "n2": n2}
    else:
        answer = price
        wrongs = [coupon * _apv(i, n) + c, coupon * n + c, c * (1 + i) ** -n]
        statement = (
            f"A {n}-year bond has a face and redemption value of {usd(face)} and an annual "
            f"coupon rate of {pct(r)}, priced to yield {pct(i)}. Find its price. Round to 2 "
            "decimals."
        )
        family = "price"
        extra = {"face": face, "r": r, "i": i, "n": n}

    return _result("fm_bond", family, statement, answer, wrongs, extra, seed, rng)


@register("fm_yield")
def gen_fm_yield(ask: str, params: dict, seed: int) -> Problem:
    rng = np.random.default_rng(seed)
    family = ask if ask in YIELD else str(rng.choice(YIELD))

    if family == "dollar_weighted":
        a = round(float(rng.uniform(1000, 5000)), 2)
        dep = round(float(rng.uniform(500, 2000)), 2)   # deposit at mid-year
        b = round((a + dep) * float(rng.uniform(1.02, 1.12)), 2)
        answer = (b - a - dep) / (a + 0.5 * dep)
        wrongs = [(b - a - dep) / a, (b - a) / a, (b - a - dep) / (a + dep)]
        statement = (
            f"A fund starts the year at {usd(a)}, receives a deposit of {usd(dep)} at "
            f"mid-year, and ends at {usd(b)}. Find the dollar-weighted yield with simple "
            "interest, as a decimal. Round to 4 decimals."
        )
        extra = {"a": a, "dep": dep, "b": b}
    elif family == "time_weighted":
        a = round(float(rng.uniform(1000, 3000)), 2)
        mid = round(a * float(rng.uniform(0.95, 1.12)), 2)   # value just before deposit
        dep = round(float(rng.uniform(300, 1500)), 2)
        b = round((mid + dep) * float(rng.uniform(1.02, 1.12)), 2)
        answer = (mid / a) * (b / (mid + dep)) - 1
        wrongs = [(b - a - dep) / a, b / a - 1, (mid / a) * (b / mid) - 1]
        statement = (
            f"A fund is {usd(a)} at time 0, grows to {usd(mid)} just before a {usd(dep)} "
            f"deposit at mid-year, and ends the year at {usd(b)}. Find the time-weighted "
            "yield, as a decimal. Round to 4 decimals."
        )
        extra = {"a": a, "mid": mid, "dep": dep, "b": b}
    else:
        p = round(float(rng.uniform(2000, 6000)), 2)
        c1 = round(p * float(rng.uniform(0.2, 0.4)), 2)
        c2 = round(p * float(rng.uniform(0.2, 0.4)), 2)
        rate = float(rng.uniform(0.03, 0.12))
        c3 = round(((p * (1 + rate) - c1) * (1 + rate) - c2) * (1 + rate), 2)
        cfs = [-p, c1, c2, c3]
        answer = _irr(cfs)
        gain = (c1 + c2 + c3 - p) / p
        wrongs = [gain, gain / 3, (1 + gain) ** (1 / 3) - 1]
        statement = (
            f"An investment of {usd(p)} returns {usd(c1)}, {usd(c2)}, {usd(c3)} at the ends of "
            "years 1, 2, 3. Find the yield rate, as a decimal. Round to 4 decimals."
        )
        family = "irr"
        extra = {"cfs": cfs}

    return _result("fm_yield", family, statement, answer, wrongs, extra, seed, rng)


@register("fm_termstructure")
def gen_fm_termstructure(ask: str, params: dict, seed: int) -> Problem:
    rng = np.random.default_rng(seed)
    family = ask if ask in TERM else str(rng.choice(TERM))

    if family == "pv_spot":
        spots = [round(float(rng.uniform(0.02, 0.06)), 3) for _ in range(3)]
        cfs = [round(float(rng.uniform(200, 1200)), 2) for _ in range(3)]
        pairs = list(zip(cfs, spots, strict=True))
        answer = sum(c / (1 + s) ** (t + 1) for t, (c, s) in enumerate(pairs))
        flat = spots[0]
        wrongs = [
            sum(c / (1 + flat) ** (t + 1) for t, c in enumerate(cfs)),
            sum(cfs),
            sum(c * (1 + s) ** (t + 1) for t, (c, s) in enumerate(pairs)),
        ]
        statement = (
            f"Annual spot rates are s₁ = {pct(spots[0])}, s₂ = {pct(spots[1])}, s₃ = "
            f"{pct(spots[2])}. Cash flows {usd(cfs[0])}, {usd(cfs[1])}, {usd(cfs[2])} arrive "
            "at the ends of years 1, 2, 3. Find the present value. Round to 2 decimals."
        )
        extra = {"spots": spots, "cfs": cfs}
    else:
        s1 = round(float(rng.uniform(0.02, 0.05)), 3)
        s2 = round(s1 + float(rng.uniform(0.003, 0.02)), 3)
        answer = (1 + s2) ** 2 / (1 + s1) - 1
        wrongs = [s2 - s1, (s1 + s2) / 2, (1 + s2) / (1 + s1) - 1]
        statement = (
            f"The 1-year spot rate is {pct(s1)} and the 2-year spot rate is {pct(s2)}. Find "
            "the 1-year forward rate one year from now, as a decimal. Round to 4 decimals."
        )
        extra = {"s1": s1, "s2": s2}

    return _result("fm_termstructure", family, statement, answer, wrongs, extra,
                   seed, rng)


@register("fm_duration")
def gen_fm_duration(ask: str, params: dict, seed: int) -> Problem:
    rng = np.random.default_rng(seed)
    family = ask if ask in DURATION else str(rng.choice(DURATION))
    i = round(float(rng.uniform(0.03, 0.08)), 3)
    times = [1, 2, 3, 4]
    cfs = [round(float(rng.uniform(100, 900)), 2) for _ in times]
    v = 1 / (1 + i)
    pv = [c * v ** t for c, t in zip(cfs, times, strict=True)]
    price = sum(pv)
    mac = sum(t * p for t, p in zip(times, pv, strict=True)) / price

    if family == "modified":
        answer = mac / (1 + i)
        wrongs = [mac, mac * (1 + i), price]
        label = "modified duration"
    elif family == "convexity":
        conv = sum(t * (t + 1) * c * v ** (t + 2)
                   for c, t in zip(cfs, times, strict=True))
        answer = conv / price
        wrongs = [mac, mac / (1 + i), price]
        label = "convexity"
    elif family == "pv_change":
        di = round(float(rng.choice([0.01, -0.01, 0.005])), 3)
        moddur = mac / (1 + i)
        answer = -price * moddur * di
        wrongs = [-price * mac * di, price * moddur * di, -moddur * di]
        move = "rises" if di > 0 else "falls"
        statement = (
            f"A cash flow stream pays {usd(cfs[0])}, {usd(cfs[1])}, {usd(cfs[2])}, "
            f"{usd(cfs[3])} at the ends of years 1-4, valued at yield {pct(i)}. Estimate the "
            f"change in present value if the yield {move} by {abs(di) * 10000:.0f} basis "
            "points, using modified duration only. Round to 2 decimals."
        )
        extra = {"i": i, "cfs": cfs, "di": di}
        return _result("fm_duration", family, statement, answer, wrongs, extra,
                       seed, rng)
    else:
        answer = mac
        undisc = sum(t * c for t, c in zip(times, cfs, strict=True)) / sum(cfs)
        wrongs = [mac / (1 + i), price, undisc]
        label = "Macaulay duration"

    statement = (
        f"A cash flow stream pays {usd(cfs[0])}, {usd(cfs[1])}, {usd(cfs[2])}, {usd(cfs[3])} "
        f"at the ends of years 1-4, valued at annual effective yield {pct(i)}. Find the "
        f"{label}. Round to 4 decimals."
        )
    extra = {"i": i, "cfs": cfs}
    return _result("fm_duration", family, statement, answer, wrongs, extra, seed, rng)
