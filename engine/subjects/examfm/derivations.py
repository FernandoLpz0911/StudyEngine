"""Where each financial-mathematics formula comes from.

These were the worst offenders in the whole engine: most stated a symbol and then
printed the answer, with the arithmetic missing entirely —

    PV = PMT·a_n = PMT·(1−vⁿ)/i
    = 4361.2051.

A reader cannot even check their own working against that. Every entry here shows
the substitution, and where the formula is more than notation it shows where the
formula came from — nearly all of them collapse out of one geometric series.
"""
from __future__ import annotations

import math

from engine.feedback.derive import DERIVATIONS, num


def _v(i: float) -> float:
    return 1.0 / (1.0 + i)


def _ann_pv(pmt: float, i: float, n: int) -> float:
    return pmt * (1 - _v(i) ** n) / i


def _geometric_note(i: float, n: int) -> list[str]:
    """The one derivation almost every annuity result rests on."""
    return [
        f"Each payment is discounted by v = 1/(1+i) = {num(_v(i), 6)} per year, so "
        f"the present values form a geometric series v + v² + … + v^{n}.",
        f"Summing it gives (1 − v^{n})/i — that ratio is what a_n abbreviates.",
    ]


# ------------------------------------------------------------------ interest


@DERIVATIONS.register("fm_compound", "future_value")
def _fv(p: dict, ans: float) -> list[str]:
    pv, i, n = p["pv"], p["i"], p["n"]
    return [
        f"Each year multiplies the balance by (1 + {num(i)}) — interest earns "
        f"interest, which is what makes it compound rather than simple.",
        f"After {n} years the factor is applied {n} times.",
        f"FV = {num(pv)}·(1 + {num(i)})^{n} = {num(pv)}·{num((1 + i) ** n, 6)}",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("fm_compound", "present_value")
def _pv(p: dict, ans: float) -> list[str]:
    fv, i, n = p["fv"], p["i"], p["n"]
    return [
        "Present value runs accumulation backwards: divide by the growth factor "
        "instead of multiplying.",
        f"PV = {num(fv)}/(1 + {num(i)})^{n} = {num(fv)}·{num((1 + i) ** -n, 6)}",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("fm_compound", "simple_interest")
def _simple(p: dict, ans: float) -> list[str]:
    pr, i, n = p["p"], p["i"], p["n"]
    return [
        "Simple interest is paid on the original principal only — it never earns "
        "interest itself, so the growth is linear.",
        f"A = P(1 + i·n) = {num(pr)}·(1 + {num(i)}·{n})",
        f"= {num(pr)}·{num(1 + i * n, 6)} = {num(ans)}",
        f"Compounding the same rate would give {num(pr * (1 + i) ** n)} — the gap "
        f"is the interest-on-interest.",
    ]


@DERIVATIONS.register("fm_compound", "effective_rate")
def _eff(p: dict, ans: float) -> list[str]:
    nom, m = p["nominal"], p["m"]
    return [
        f"A nominal {num(nom)} compounded {m} times a year pays {num(nom)}/{m} = "
        f"{num(nom / m, 6)} each period.",
        f"Over a year that factor applies {m} times: (1 + {num(nom / m, 6)})^{m} = "
        f"{num((1 + nom / m) ** m, 6)}",
        "The effective annual rate is that growth minus the original 1.",
        f"= {num(ans)}%" if abs(ans) > 1 else f"= {num(ans)}",
    ]


@DERIVATIONS.register("fm_compound", "discount_factor")
def _disc_factor(p: dict, ans: float) -> list[str]:
    i = p["i"]
    return [
        "The discount factor v is what one unit a year from now is worth today.",
        f"A unit invested today grows to (1 + {num(i)}), so to *have* one unit "
        f"next year you must set aside its reciprocal now.",
        f"v = 1/(1 + i) = 1/{num(1 + i)} = {num(ans)}",
    ]


@DERIVATIONS.register("fm_compound", "effective_discount")
def _eff_disc(p: dict, ans: float) -> list[str]:
    i = p["i"]
    return [
        "d is interest quoted *in advance*: the same money, charged at the start "
        "of the period rather than the end.",
        f"d = i/(1 + i) = {num(i)}/(1 + {num(i)}) = {num(ans)}",
        "So d is always slightly less than i — being paid earlier is worth more.",
    ]


@DERIVATIONS.register("fm_compound", "nominal_discount")
def _nom_disc(p: dict, ans: float) -> list[str]:
    i, m = p["i"], p["m"]
    d = i / (1 + i)
    return [
        f"Annual effective discount d = i/(1+i) = {num(d, 6)}.",
        f"Compounded {m} times a year, the periodic factor must satisfy "
        f"(1 − d^(m)/{m})^{m} = 1 − d.",
        f"d^({m}) = {m}·(1 − (1 − {num(d, 6)})^(1/{m})) = {num(ans)}",
    ]


@DERIVATIONS.register("fm_compound", "force_from_i")
def _force(p: dict, ans: float) -> list[str]:
    i = p["i"]
    return [
        "The force of interest is the rate compounded continuously — the limit as "
        "the compounding periods become instants.",
        f"e^δ = 1 + i, so δ = ln(1 + i) = ln({num(1 + i, 6)})",
        f"= {num(ans)}",
        "It is always just below i, since continuous compounding needs a smaller "
        "rate to reach the same annual growth.",
    ]


@DERIVATIONS.register("fm_compound", "real_rate")
def _real(p: dict, ans: float) -> list[str]:
    i, infl = p["i"], p["infl"]
    return [
        "The real rate strips out inflation: what the money actually buys, not "
        "what the number says.",
        f"1 + real = (1 + {num(i)})/(1 + {num(infl)}) = {num((1 + i) / (1 + infl), 6)}",
        f"real = {num(ans)}",
        "Subtracting inflation from i is only an approximation, and it drifts as "
        "the rates grow.",
    ]


@DERIVATIONS.register("fm_varforce", "accum")
def _varforce(p: dict, ans: float) -> list[str]:
    pr, a, b, t = p["p"], p["a"], p["b"], p["t"]
    integral = a * t + b * t * t / 2
    return [
        "With a force of interest that varies, the growth factor is the "
        "exponential of its *integral*, not of a single rate.",
        f"∫₀^{num(t)} ({num(a)} + {num(b)}s) ds = {num(a)}·{num(t)} + "
        f"{num(b)}·{num(t)}²/2 = {num(integral, 6)}",
        f"A = {num(pr)}·e^({num(integral, 6)}) = {num(ans)}",
    ]


@DERIVATIONS.register("fm_varforce", "accum_const")
def _varforce_const(p: dict, ans: float) -> list[str]:
    pr, delta, t = p["p"], p["delta"], p["t"]
    return [
        "A constant force integrates trivially: ∫₀^t δ ds = δt.",
        f"= {num(delta)}·{num(t)} = {num(delta * t, 6)}",
        f"A = {num(pr)}·e^({num(delta * t, 6)}) = {num(ans)}",
    ]


# ------------------------------------------------------------------ annuities


@DERIVATIONS.register("fm_annuity", "annuity_pv")
def _annuity_pv(p: dict, ans: float) -> list[str]:
    pmt, i, n = p["pmt"], p["i"], p["n"]
    a_n = (1 - _v(i) ** n) / i
    return [
        f"{n} payments of {num(pmt)} at the end of each year, discounted back.",
        *_geometric_note(i, n),
        f"a_{n} = (1 − {num(_v(i), 6)}^{n})/{num(i)} = {num(a_n, 6)}",
        f"PV = {num(pmt)} × {num(a_n, 6)} = {num(ans)}",
    ]


@DERIVATIONS.register("fm_annuity", "annuity_fv")
def _annuity_fv(p: dict, ans: float) -> list[str]:
    pmt, i, n = p["pmt"], p["i"], p["n"]
    s_n = ((1 + i) ** n - 1) / i
    return [
        f"The same {n} payments, valued at the *end* instead of the start.",
        f"Each is accumulated forward, giving 1 + (1+i) + … + (1+i)^({n}−1).",
        f"That geometric sum is ((1+i)^{n} − 1)/i = {num(s_n, 6)}",
        f"FV = {num(pmt)} × {num(s_n, 6)} = {num(ans)}",
    ]


@DERIVATIONS.register("fm_annuity", "perpetuity")
def _perpetuity(p: dict, ans: float) -> list[str]:
    pmt, i = p["pmt"], p["i"]
    return [
        "A perpetuity never ends, so v^n → 0 and a_n = (1 − vⁿ)/i collapses to 1/i.",
        f"PV = PMT/i = {num(pmt)}/{num(i)} = {num(ans)}",
        "Finite despite infinite payments — the far-off ones discount to nothing.",
    ]


@DERIVATIONS.register("fm_annuity", "perpetuity_due")
def _perpetuity_due(p: dict, ans: float) -> list[str]:
    pmt, i = p["pmt"], p["i"]
    return [
        "Payments at the *start* of each period, forever.",
        "Every payment arrives one period earlier, so multiply by (1 + i).",
        f"PV = (PMT/i)·(1 + i) = ({num(pmt)}/{num(i)})·{num(1 + i)} = {num(ans)}",
    ]


@DERIVATIONS.register("fm_annuity", "annuity_due_pv")
def _due_pv(p: dict, ans: float) -> list[str]:
    pmt, i, n = p["pmt"], p["i"], p["n"]
    a_n = (1 - _v(i) ** n) / i
    return [
        "An annuity-due pays at the start of each period, so every payment is one "
        "period less discounted than in an annuity-immediate.",
        f"a_{n} (immediate) = {num(a_n, 6)}",
        f"ä_{n} = a_{n}·(1 + i) = {num(a_n, 6)} × {num(1 + i)} = "
        f"{num(a_n * (1 + i), 6)}",
        f"PV = {num(pmt)} × {num(a_n * (1 + i), 6)} = {num(ans)}",
    ]


@DERIVATIONS.register("fm_annuity", "annuity_due_fv")
def _due_fv(p: dict, ans: float) -> list[str]:
    pmt, i, n = p["pmt"], p["i"], p["n"]
    s_n = ((1 + i) ** n - 1) / i
    return [
        "Same shift, applied at the accumulated end.",
        f"s_{n} = {num(s_n, 6)}, and each payment gains one extra period of "
        f"interest.",
        f"FV = {num(pmt)} × {num(s_n, 6)} × {num(1 + i)} = {num(ans)}",
    ]


@DERIVATIONS.register("fm_annuity", "loan_payment")
def _loan_payment(p: dict, ans: float) -> list[str]:
    loan, i, n = p["loan"], p["i"], p["n"]
    a_n = (1 - _v(i) ** n) / i
    return [
        "A loan is priced so the payments' present value equals the amount "
        "borrowed — that equation is the whole of loan mathematics.",
        f"  {num(loan)} = R · a_{n}",
        f"a_{n} = (1 − {num(_v(i), 6)}^{n})/{num(i)} = {num(a_n, 6)}",
        f"R = {num(loan)}/{num(a_n, 6)} = {num(ans)}",
    ]


@DERIVATIONS.register("fm_annuity", "deferred")
def _deferred(p: dict, ans: float) -> list[str]:
    pmt, i, n, k = p["pmt"], p["i"], p["n"], p["k"]
    a_n = (1 - _v(i) ** n) / i
    return [
        f"Payments start after a {k}-year wait.",
        f"Value the annuity as usual at the moment it begins: a_{n} = {num(a_n, 6)}",
        f"Then discount that whole value back {k} more years: × v^{k} = "
        f"{num(_v(i) ** k, 6)}",
        f"PV = {num(pmt)} × {num(a_n, 6)} × {num(_v(i) ** k, 6)} = {num(ans)}",
    ]


@DERIVATIONS.register("fm_annuity", "mthly")
def _mthly(p: dict, ans: float) -> list[str]:
    pmt, i, n, m = p["pmt"], p["i"], p["n"], p["m"]
    return [
        f"{n * m} payments of {num(pmt)}, {m} times a year, quoted against an "
        f"annual effective rate.",
        f"Find the equivalent periodic rate: (1 + {num(i)})^(1/{m}) − 1 = "
        f"{num((1 + i) ** (1 / m) - 1, 6)}",
        f"Then it is an ordinary annuity of {n * m} payments at that rate.",
        f"PV = {num(ans)}",
    ]


@DERIVATIONS.register("fm_annuity", "continuous")
def _continuous(p: dict, ans: float) -> list[str]:
    pmt, i, n = p["pmt"], p["i"], p["n"]
    delta = math.log(1 + i)
    return [
        "Payment flows continuously rather than in lumps, so the sum becomes an "
        "integral.",
        f"δ = ln(1 + {num(i)}) = {num(delta, 6)}",
        f"ā_{n} = (1 − v^{n})/δ = {num((1 - _v(i) ** n) / delta, 6)}",
        f"PV = {num(pmt)} × {num((1 - _v(i) ** n) / delta, 6)} = {num(ans)}",
    ]


@DERIVATIONS.register("fm_annuity", "increasing")
def _increasing(p: dict, ans: float) -> list[str]:
    i, n = p["i"], p["n"]
    a_due = (1 - _v(i) ** n) / i * (1 + i)
    return [
        "Payments rise 1, 2, …, n. Split each into a stack of level annuities and "
        "sum them, which telescopes to",
        f"  (Ia)_{n} = (ä_{n} − n·v^{n})/i",
        f"ä_{n} = {num(a_due, 6)},  n·v^{n} = {n}·{num(_v(i) ** n, 6)} = "
        f"{num(n * _v(i) ** n, 6)}",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("fm_annuity", "decreasing")
def _decreasing(p: dict, ans: float) -> list[str]:
    i, n = p["i"], p["n"]
    a_n = (1 - _v(i) ** n) / i
    return [
        "Payments fall n, n−1, …, 1 — the mirror image of the increasing case.",
        f"  (Da)_{n} = (n − a_{n})/i",
        f"a_{n} = {num(a_n, 6)}, so (n − a_n) = {n} − {num(a_n, 6)} = "
        f"{num(n - a_n, 6)}",
        f"= {num(ans)}",
        "Note (Ia)_n + (Da)_n = (n+1)·a_n — the two stacks add to a level one.",
    ]


@DERIVATIONS.register("fm_annuity", "geometric")
def _geometric(p: dict, ans: float) -> list[str]:
    pmt, i, n, g = p["pmt"], p["i"], p["n"], p["g"]
    return [
        f"{n} payments starting at {num(pmt)} and growing {num(g)} per year, so "
        f"each is {num(1 + g)} times the last.",
        "Discounting a geometric stream is another geometric series, with ratio "
        "(1+g)/(1+i) in place of v.",
        "  PV = PMT·(1 − ((1+g)/(1+i))^n)/(i − g)",
        f"i − g = {num(i)} − {num(g)} = {num(i - g, 6)}",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("fm_annuity", "solve_term")
def _solve_term(p: dict, ans: float) -> list[str]:
    loan, i, pmt = p["loan"], p["i"], p["pmt"]
    return [
        f"Solve {num(loan)} = {num(pmt)}·a_n for n — the unknown is in an exponent, "
        f"so take logs.",
        f"a_n = {num(loan)}/{num(pmt)} = {num(loan / pmt, 6)}",
        f"(1 − vⁿ)/i = {num(loan / pmt, 6)}  ⟹  vⁿ = 1 − {num(i)}·"
        f"{num(loan / pmt, 6)} = {num(1 - i * loan / pmt, 6)}",
        f"n = ln({num(1 - i * loan / pmt, 6)}) / ln({num(_v(i), 6)}) = {num(ans)}",
    ]


# ---------------------------------------------------------------------- loans


@DERIVATIONS.register("fm_loan", "balance_prospective")
def _bal_pro(p: dict, ans: float) -> list[str]:
    loan, i, n, k = p["loan"], p["i"], p["n"], p["k"]
    a_n = (1 - _v(i) ** n) / i
    r = loan / a_n
    left = n - k
    return [
        "The prospective method looks *forward*: the balance is what the "
        "remaining payments are worth today.",
        f"Payment R = {num(loan)}/a_{n} = {num(r, 4)}",
        f"{n} − {k} = {left} payments remain, so B = R · a_{left}.",
        f"a_{left} = {num((1 - _v(i) ** left) / i, 6)}",
        f"B = {num(ans)}",
    ]


@DERIVATIONS.register("fm_loan", "balance_retrospective")
def _bal_retro(p: dict, ans: float) -> list[str]:
    loan, i, n, k = p["loan"], p["i"], p["n"], p["k"]
    a_n = (1 - _v(i) ** n) / i
    r = loan / a_n
    return [
        "The retrospective method looks *backward*: accumulate the loan, then "
        "subtract what the payments made so far have accumulated to.",
        f"Loan grown {k} years: {num(loan)}·{num((1 + i) ** k, 6)} = "
        f"{num(loan * (1 + i) ** k, 4)}",
        f"Payments accumulated: {num(r, 4)}·s_{k} = "
        f"{num(r * ((1 + i) ** k - 1) / i, 4)}",
        f"B = {num(ans)}",
        "It must agree with the prospective answer — same loan, two viewpoints.",
    ]


@DERIVATIONS.register("fm_loan", "interest_portion")
def _interest_portion(p: dict, ans: float) -> list[str]:
    loan, i, n, k = p["loan"], p["i"], p["n"], p["k"]
    a_n = (1 - _v(i) ** n) / i
    r = loan / a_n
    left = n - k + 1
    return [
        "Interest in a payment is charged on the balance *outstanding beforehand*.",
        f"Balance after {k - 1} payments = R·a_{left} = "
        f"{num(r * (1 - _v(i) ** left) / i, 4)}",
        f"Interest = i × that balance = {num(i)} × "
        f"{num(r * (1 - _v(i) ** left) / i, 4)}",
        f"= {num(ans)}",
        "Early payments are mostly interest; the split shifts as the balance falls.",
    ]


@DERIVATIONS.register("fm_loan", "principal_portion")
def _principal_portion(p: dict, ans: float) -> list[str]:
    loan, i, n, k = p["loan"], p["i"], p["n"], p["k"]
    a_n = (1 - _v(i) ** n) / i
    r = loan / a_n
    left = n - k + 1
    return [
        "Whatever the payment does not spend on interest repays principal.",
        f"Payment R = {num(r, 4)}",
        f"Interest this period = {num(i * r * (1 - _v(i) ** left) / i, 4)}",
        f"Principal = R − interest = {num(ans)}",
        f"Equivalently R·v^{left} — the principal portions grow by (1+i) each "
        f"period.",
    ]


@DERIVATIONS.register("fm_loan", "balloon")
def _balloon(p: dict, ans: float) -> list[str]:
    loan, i, n, r = p["loan"], p["i"], p["n"], p["r"]
    return [
        f"A fixed payment of {num(r)} does not clear the loan exactly, so the "
        f"shortfall is settled in one final lump.",
        f"Accumulate the loan {n} years and subtract what the payments "
        f"accumulated to.",
        f"Loan: {num(loan)}·{num((1 + i) ** (n - 1), 6)}, payments: "
        f"{num(r)}·s_{n - 1}",
        f"Final payment = {num(ans)}",
    ]


@DERIVATIONS.register("fm_loan", "sinking_fund")
def _sinking(p: dict, ans: float) -> list[str]:
    loan, i, j, n = p["loan"], p["i"], p["j"], p["n"]
    return [
        "Under the sinking-fund method the borrower pays the lender interest only, "
        "and separately saves to repay the principal in one go.",
        f"Interest to the lender: {num(loan)} × {num(i)} = {num(loan * i, 4)} "
        f"each year.",
        f"Deposit to the fund: {num(loan)}/s_{n} at {num(j)} = "
        f"{num(loan * j / ((1 + j) ** n - 1), 4)}",
        f"Total outlay = {num(ans)}",
    ]


# ---------------------------------------------------------------------- bonds


@DERIVATIONS.register("fm_bond", "price")
def _bond_price(p: dict, ans: float) -> list[str]:
    face, r, i, n = p["face"], p["r"], p["i"], p["n"]
    cpn = face * r
    a_n = (1 - _v(i) ** n) / i
    return [
        "A bond is an annuity of coupons plus a single redemption — price both "
        "and add.",
        f"Coupon = {num(face)} × {num(r)} = {num(cpn, 4)} per period.",
        f"Coupons: {num(cpn, 4)} × a_{n} = {num(cpn, 4)} × {num(a_n, 6)} = "
        f"{num(cpn * a_n, 4)}",
        f"Redemption: {num(face)} × v^{n} = {num(face * _v(i) ** n, 4)}",
        f"Price = {num(ans)}",
    ]


@DERIVATIONS.register("fm_bond", "premium_discount")
def _bond_prem(p: dict, ans: float) -> list[str]:
    face, r, i = p["face"], p["r"], p["i"]
    return [
        f"On a redemption value of {num(face)}, the coupon rate {num(r)} is "
        f"{'below' if r < i else 'above'} the yield {num(i)}, so it must sell at a "
        f"{'discount' if r < i else 'premium'} to make up the difference.",
        "Premium (or discount) = price − redemption value.",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("fm_bond", "book_value")
def _bond_bv(p: dict, ans: float) -> list[str]:
    t, i = p["t"], p["i"]
    return [
        f"Book value at time {t} is the price of the bond's *remaining* cash "
        f"flows, valued at the original yield.",
        f"Same calculation as the price, at the original yield {num(i)}, with "
        f"fewer coupons left.",
        f"= {num(ans)}",
        "It drifts toward the redemption value as maturity approaches.",
    ]


@DERIVATIONS.register("fm_bond", "amort_premium")
def _bond_amort(p: dict, ans: float) -> list[str]:
    i = p["i"]
    return [
        "Each coupon is split like a loan payment: interest earned at the yield, "
        "and the rest amortising the premium.",
        f"Interest earned = {num(i)} × book value.",
        "Amortisation = coupon − interest earned.",
        f"= {num(ans)}",
        "Negative here means the *discount* is accruing rather than a premium "
        "amortising.",
    ]


@DERIVATIONS.register("fm_bond", "accumulated_reinvest")
def _bond_reinvest(p: dict, ans: float) -> list[str]:
    face, r, j, n = p["face"], p["r"], p["j"], p["n"]
    cpn = face * r
    return [
        f"Coupons on the {num(face)} face do not sit idle — they are reinvested "
        f"at whatever rate is actually available, which need not equal the "
        f"bond's yield.",
        f"Coupon = {num(cpn, 4)}, reinvested at {num(j)}.",
        f"Accumulated coupons: {num(cpn, 4)} × s_{n} = "
        f"{num(cpn * ((1 + j) ** n - 1) / j, 4)}",
        f"Plus redemption {num(face)}: total = {num(ans)}",
    ]


@DERIVATIONS.register("fm_bond", "callable_price")
def _bond_callable(p: dict, ans: float) -> list[str]:
    n1, n2 = p["n1"], p["n2"]
    return [
        "The issuer chooses when to call, and will choose whatever is worst for "
        "the buyer.",
        f"So price the bond at every possible call date ({n1} and {n2}) and assume "
        f"the least favourable happens.",
        "Taking the minimum is what guarantees the stated yield whatever the "
        "issuer does.",
        f"= {num(ans)}",
    ]


# ------------------------------------------------------------------- duration


@DERIVATIONS.register("fm_duration", "macaulay")
def _macaulay(p: dict, ans: float) -> list[str]:
    i, cfs = p["i"], p["cfs"]
    pvs = [c / (1 + i) ** (t + 1) for t, c in enumerate(cfs)]
    price = sum(pvs)
    return [
        "Macaulay duration is the *average time* to the cash flows, each weighted "
        "by its share of the present value.",
        f"P = Σ PV = {num(price, 4)}",
        "  D = Σ t·PV_t / P",
        f"= {num(ans)} periods",
        "A zero-coupon bond has duration equal to its term; coupons pull it in.",
    ]


@DERIVATIONS.register("fm_duration", "modified")
def _modified(p: dict, ans: float) -> list[str]:
    i = p["i"]
    return [
        "Modified duration converts the average time into a price sensitivity: "
        "the percentage price fall per unit rise in the rate.",
        f"ModDur = Macaulay/(1 + i) = Macaulay/{num(1 + i)}",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("fm_duration", "convexity")
def _convexity(p: dict, ans: float) -> list[str]:
    return [
        "Duration is the first-order term; convexity is the second.",
        "  C = Σ t(t+1)·PV_t / (P·(1+i)²)",
        f"= {num(ans)}",
        "It is positive for ordinary bonds, so duration alone *overstates* the "
        "loss when rates rise.",
    ]


@DERIVATIONS.register("fm_duration", "pv_change")
def _pv_change(p: dict, ans: float) -> list[str]:
    di = p["di"]
    return [
        "The first-order estimate of a price move:",
        "  ΔP ≈ −P · ModDur · Δi",
        f"with Δi = {num(di)}",
        f"= {num(ans)}",
        "Negative because price and yield move in opposite directions.",
    ]


# ------------------------------------------------------------ term structure


@DERIVATIONS.register("fm_termstructure", "forward")
def _forward(p: dict, ans: float) -> list[str]:
    s1, s2 = p["s1"], p["s2"]
    return [
        "No-arbitrage: investing two years at the 2-year spot must equal one year "
        "at the 1-year spot then one year forward.",
        f"  (1 + {num(s2)})² = (1 + {num(s1)})·(1 + f)",
        f"1 + f = {num((1 + s2) ** 2, 6)}/{num(1 + s1, 6)} = "
        f"{num((1 + s2) ** 2 / (1 + s1), 6)}",
        f"f = {num(ans)}",
    ]


@DERIVATIONS.register("fm_termstructure", "pv_spot")
def _pv_spot(p: dict, ans: float) -> list[str]:
    spots = p["spots"]
    return [
        "Each cash flow is discounted at *its own* maturity's spot rate — a single "
        "yield is only an average of these.",
        "  PV = Σ CF_t/(1 + s_t)^t",
        f"with spot rates {', '.join(num(s) for s in spots)}",
        f"= {num(ans)}",
    ]


# ---------------------------------------------------------------------- yield


@DERIVATIONS.register("fm_yield", "irr")
def _irr(p: dict, ans: float) -> list[str]:
    return [
        "The internal rate of return is the rate that makes the cash flows worth "
        "exactly zero today.",
        "  Σ CF_t·v^t = 0",
        "There is no closed form, so it is solved numerically.",
        f"i = {num(ans)}",
    ]


@DERIVATIONS.register("fm_yield", "dollar_weighted")
def _dollar(p: dict, ans: float) -> list[str]:
    a, dep, b = p["a"], p["dep"], p["b"]
    return [
        "The dollar-weighted return credits the fund for the money it actually "
        "had, so a mid-year deposit counts for roughly half a year.",
        f"Interest earned = {num(b)} − {num(a)} − {num(dep)} = "
        f"{num(b - a - dep, 4)}",
        f"Exposure = {num(a)} + 0.5·{num(dep)} = {num(a + 0.5 * dep, 4)}",
        f"i = {num(b - a - dep, 4)}/{num(a + 0.5 * dep, 4)} = {num(ans)}",
    ]


@DERIVATIONS.register("fm_yield", "time_weighted")
def _timew(p: dict, ans: float) -> list[str]:
    a, mid, dep, b = p["a"], p["mid"], p["dep"], p["b"]
    return [
        "The time-weighted return removes the effect of deposits entirely by "
        "chaining the growth over each sub-period.",
        f"First period: {num(mid)}/{num(a)} = {num(mid / a, 6)}",
        f"Second period: {num(b)}/({num(mid)} + {num(dep)}) = "
        f"{num(b / (mid + dep), 6)}",
        f"i = product − 1 = {num(ans)}",
        "This is the manager's performance; the dollar-weighted figure is the "
        "investor's experience.",
    ]
