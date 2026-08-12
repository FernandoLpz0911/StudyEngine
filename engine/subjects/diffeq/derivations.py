"""Where each differential-equations result comes from.

Almost every solution here stated a standard form and evaluated it — `ω = √(k/m)`,
`L{e^(at)} = 1/(s−a)` — which is exactly the memorisable half. The half that
transfers is why the form is what it is: the characteristic equation behind the
frequency, the defining integral behind the transform.
"""
from __future__ import annotations

import math

from engine.feedback.derive import DERIVATIONS, num


def signed(x: float) -> str:
    """Render a coefficient with its own sign, so a term reads `− 4y`, not `+ -4y`."""
    return f"− {num(abs(x))}" if x < 0 else f"+ {num(x)}"


def coef(x: float) -> str:
    """Drop a unit coefficient: e^(1t) is e^(t)."""
    return "" if abs(x - 1) < 1e-12 else ("−" if abs(x + 1) < 1e-12 else num(x))

# ---------------------------------------------------------------- first order


@DERIVATIONS.register("separable_growth", "value")
def _separable(p: dict, ans: float) -> list[str]:
    y0, k, t = p["y0"], p["k"], p["t1"]
    return [
        f"y' = {num(k)}y separates: dy/y = {num(k)} dt.",
        f"Integrating both sides gives ln|y| = {num(k)}t + C, so y = A·e^({num(k)}t).",
        f"At t = 0, y = {num(y0)}, so A = {num(y0)}.",
        f"y({num(t)}) = {num(y0)}·e^({num(k)}·{num(t)}) = {num(ans)}",
    ]


@DERIVATIONS.register("population", "exponential")
def _pop_exp(p: dict, ans: float) -> list[str]:
    p0, r, t = p["p0"], p["r"], p["t1"]
    return [
        f"P' = {num(r)}P says growth is proportional to the population itself.",
        "Separating and integrating gives P = P₀·e^(rt) — constant *proportional* "
        "growth, which is what makes it exponential rather than linear.",
        f"P({num(t)}) = {num(p0)}·e^({num(r)}·{num(t)}) = {num(ans)}",
    ]


@DERIVATIONS.register("population", "logistic")
def _pop_logistic(p: dict, ans: float) -> list[str]:
    p0, r, k, t = p["p0"], p["r"], p["k"], p["t1"]
    return [
        f"P' = {num(r)}P(1 − P/{num(k)}): growth is exponential while P is "
        f"small, and the bracket shuts it off as P approaches K.",
        "Partial fractions and integration give the standard solution",
        "  P(t) = K / (1 + A·e^(−rt)),  A = (K − P₀)/P₀",
        f"A = ({num(k)} − {num(p0)})/{num(p0)} = {num((k - p0) / p0)}",
        f"P({num(t)}) = {num(ans)}",
    ]


@DERIVATIONS.register("newton_cooling", "temperature")
def _cooling(p: dict, ans: float) -> list[str]:
    ts, t0, k, t = p["ts"], p["t0"], p["k"], p["t1"]
    return [
        f"T' = −k(T − {num(ts)}): the *gap* to the surroundings drives the cooling.",
        "Let u = T − Ts. Then u' = −ku, which is plain exponential decay.",
        f"u(0) = {num(t0)} − {num(ts)} = {num(t0 - ts)}",
        f"T(t) = Ts + u(0)·e^(−kt) = {num(ts)} + {num(t0 - ts)}·e^(−{num(k)}·{num(t)})",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("first_order_linear", "value")
def _fol_value(p: dict, ans: float) -> list[str]:
    a, b, y0, t = p["a"], p["b"], p["y0"], p["t1"]
    return [
        f"y' + {num(a)}y = {num(b)} is linear, so multiply by μ = e^({num(a)}t).",
        "That makes the left side an exact derivative: (μy)' = μ·b.",
        "Integrating and dividing back gives y = b/a + (y₀ − b/a)·e^(−at).",
        f"b/a = {num(b)}/{num(a)} = {num(b / a)}, and y₀ − b/a = {num(y0 - b / a)}",
        f"y({num(t)}) = {num(ans)}",
    ]


@DERIVATIONS.register("first_order_linear", "equilibrium")
def _fol_eq(p: dict, ans: float) -> list[str]:
    a, b = p["a"], p["b"]
    return [
        "Equilibrium is where nothing changes, so set y' = 0.",
        f"0 + {num(a)}y = {num(b)}",
        f"y = b/a = {num(b)}/{num(a)} = {num(ans)}",
        "The exponential term decays away, so every solution approaches this value.",
    ]


@DERIVATIONS.register("integrating_factor", "factor_value")
def _int_factor(p: dict, ans: float) -> list[str]:
    a, t0 = p["a"], p["t0"]
    return [
        f"For y' + {num(a)}y = f(t), look for μ making (μy)' = μy' + {num(a)}μy.",
        f"That needs μ' = {num(a)}μ, so μ = e^(∫{num(a)} dt) = e^({num(a)}t).",
        f"At t = {num(t0)}: e^({num(a)}·{num(t0)}) = {num(ans)}",
    ]


@DERIVATIONS.register("exact_equation", "exactness_check")
def _exact_check(p: dict, ans: float) -> list[str]:
    a, aa = p["a"], p["aa"]
    return [
        "M dx + N dy is exact when it is the total differential of some F,",
        "which requires the mixed second partials of F to agree: ∂M/∂y = ∂N/∂x.",
        f"∂M/∂y = {num(a)},  ∂N/∂x = {num(aa)}",
        f"They {'agree' if a == aa else 'differ'}, so the answer is {num(ans)}.",
    ]


@DERIVATIONS.register("exact_equation", "potential_value")
def _exact_pot(p: dict, ans: float) -> list[str]:
    x0, y0 = p["x0"], p["y0"]
    return [
        "For an exact equation there is an F with ∂F/∂x = M and ∂F/∂y = N.",
        "Integrate M in x, then differentiate in y and match N to pin the "
        "remaining function of y.",
        f"Evaluating the resulting F at ({num(x0)}, {num(y0)}) gives {num(ans)}",
    ]


@DERIVATIONS.register("mixing", "amount")
def _mixing(p: dict, ans: float) -> list[str]:
    vol, cin, r, a0, t = p["vol"], p["cin"], p["r"], p["a0"], p["t1"]
    return [
        f"Rate of change = rate in − rate out, starting from A(0) = {num(a0)}.",
        f"In: {num(r)}·{num(cin)} = {num(r * cin)} per unit time.",
        f"Out: the tank is well mixed, so concentration is A/{num(vol)} and the "
        f"outflow carries {num(r)}·A/{num(vol)}.",
        f"A' = {num(r * cin)} − ({num(r / vol)})A — linear, with equilibrium "
        f"{num(cin * vol)}.",
        f"A({num(t)}) = {num(ans)}",
    ]


@DERIVATIONS.register("newtonian", "terminal_velocity")
def _terminal(p: dict, ans: float) -> list[str]:
    m, b = p["m"], p["bdrag"]
    return [
        "mv' = mg − bv: gravity pulls down, drag resists in proportion to speed.",
        "Terminal velocity is where the two balance, so v' = 0.",
        f"mg = bv  ⟹  v = mg/b = {num(m)}·9.8/{num(b)}",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("newtonian", "velocity_t")
def _velocity_t(p: dict, ans: float) -> list[str]:
    m, b, t = p["m"], p["bdrag"], p["t1"]
    return [
        "mv' = mg − bv is linear; write it as v' + (b/m)v = g.",
        f"v(t) = (mg/b)·(1 − e^(−bt/m)) starting from rest — the terminal value "
        f"{num(m * 9.8 / b)} approached exponentially.",
        f"v({num(t)}) = {num(ans)}",
    ]


# ------------------------------------------------------------- second order


def _roots_note(r1: float, r2: float) -> str:
    return (f"Roots {num(r1)} and {num(r2)} give y = c₁e^({coef(r1)}t) + "
            f"c₂e^({coef(r2)}t).")


@DERIVATIONS.register("second_order_homog", "larger_root", "smaller_root")
def _second_order(p: dict, ans: float) -> list[str]:
    pp, q, r1, r2 = p["p"], p["q"], p["r1"], p["r2"]
    return [
        f"Try y = e^(rt) in y'' {signed(pp)}y' {signed(q)}y = 0.",
        "Every term carries e^(rt), which never vanishes, so divide it out:",
        f"  r² {signed(pp)}r {signed(q)} = 0  — the characteristic equation.",
        f"Factoring gives r = {num(r1)} and r = {num(r2)}.",
        _roots_note(r1, r2),
        f"The requested root is {num(ans)}",
    ]


@DERIVATIONS.register("char_complex", "real_part", "imag_part")
def _char_complex(p: dict, ans: float) -> list[str]:
    pp, q, alpha, beta = p["p"], p["q"], p["alpha"], p["beta"]
    disc = pp * pp - 4 * q
    return [
        f"Characteristic equation: r² {signed(pp)}r {signed(q)} = 0.",
        f"Discriminant = {num(pp)}² − 4·{num(q)} = {num(disc)} < 0, so the roots "
        f"are complex.",
        f"r = (−{num(pp)} ± i√{num(-disc)})/2 = {num(alpha)} ± {num(beta)}i",
        f"y = e^({num(alpha)}t)(c₁cos {num(beta)}t + c₂sin {num(beta)}t) — the real "
        f"part sets the growth, the imaginary part the oscillation.",
        f"The requested part is {num(ans)}",
    ]


@DERIVATIONS.register("cauchy_euler", "larger_root", "smaller_root")
def _cauchy_euler(p: dict, ans: float) -> list[str]:
    b, c, r1, r2 = p["b"], p["c"], p["r1"], p["r2"]
    return [
        f"For t²y'' + {num(b)}ty' + {num(c)}y = 0 the powers of t match if y = t^r.",
        "Substituting gives r(r−1) + b·r + c = 0, so the t^r cancels throughout:",
        f"  r² + ({num(b)}−1)r + {num(c)} = 0",
        f"Roots: {num(r1)} and {num(r2)}, giving y = c₁t^{num(r1)} + c₂t^{num(r2)}.",
        f"The requested root is {num(ans)}",
    ]


@DERIVATIONS.register("wronskian", "value")
def _wronskian(p: dict, ans: float) -> list[str]:
    r1, r2, t0 = p["r1"], p["r2"], p["t0"]
    return [
        f"W = y₁y₂' − y₁'y₂ for y₁ = e^({num(r1)}t), y₂ = e^({num(r2)}t).",
        f"= ({num(r2)} − {num(r1)})·e^(({num(r1)}+{num(r2)})t)",
        f"At t = {num(t0)}: {num(ans)}",
        "Non-zero means the two solutions are independent, so their combination is "
        "the general solution.",
    ]


@DERIVATIONS.register("undetermined", "exp_coeff")
def _undet_exp(p: dict, ans: float) -> list[str]:
    pp, q, r, amp = p["p"], p["q"], p["r"], p["amp"]
    denom = r * r + pp * r + q
    return [
        f"Forcing {num(amp)}e^({num(r)}t) is its own derivative up to a constant, "
        f"so guess y_p = A·e^({num(r)}t).",
        f"Substituting into y'' {signed(pp)}y' {signed(q)}y multiplies A by "
        f"r² {signed(pp)}r {signed(q)}.",
        f"= {num(r)}² + {num(pp)}·{num(r)} + {num(q)} = {num(denom)}",
        f"A = {num(amp)}/{num(denom)} = {num(ans)}",
    ]


@DERIVATIONS.register("undetermined", "poly_const")
def _undet_poly(p: dict, ans: float) -> list[str]:
    q, c = p["q"], p["c"]
    return [
        f"A constant forcing {num(c)} suggests a constant particular solution "
        f"y_p = A.",
        "Its derivatives vanish, so only the y term survives:",
        f"  {num(q)}A = {num(c)}",
        f"A = {num(c)}/{num(q)} = {num(ans)}",
    ]


@DERIVATIONS.register("undetermined", "trig_amp")
def _undet_trig(p: dict, ans: float) -> list[str]:
    q, w, f0 = p["q"], p["w"], p["f0"]
    denom = q - w * w
    return [
        f"Forcing {num(f0)}cos({num(w)}t) into y'' + {num(q)}y = f suggests "
        f"y_p = A·cos({num(w)}t).",
        f"Differentiating twice multiplies by −{num(w)}², so the bracket is "
        f"{num(q)} − {num(w)}² = {num(denom)}.",
        f"A = {num(f0)}/{num(denom)} = {num(ans)}",
        "As the forcing frequency approaches √q the denominator vanishes — that is "
        "resonance.",
    ]


# --------------------------------------------------------------- oscillators


@DERIVATIONS.register("mass_spring", "omega")
def _ms_omega(p: dict, ans: float) -> list[str]:
    m, k = p["m"], p["k"]
    return [
        f"{num(m)}x'' + {num(k)}x = 0. Try x = e^(rt): r² = −k/m, so r is purely "
        f"imaginary.",
        "r = ±i√(k/m), and the imaginary part is the oscillation frequency.",
        f"ω = √(k/m) = √({num(k)}/{num(m)}) = {num(ans)}",
    ]


@DERIVATIONS.register("mass_spring", "period")
def _ms_period(p: dict, ans: float) -> list[str]:
    m, k = p["m"], p["k"]
    w = math.sqrt(k / m)
    return [
        f"ω = √(k/m) = √({num(k)}/{num(m)}) = {num(w)} radians per unit time.",
        "One full cycle is 2π radians, so the period is how long that takes.",
        f"T = 2π/ω = 2π/{num(w)} = {num(ans)}",
    ]


@DERIVATIONS.register("mass_spring", "damped_freq")
def _ms_damped(p: dict, ans: float) -> list[str]:
    m, k, c = p["m"], p["k"], p["c"]
    w0 = math.sqrt(k / m)
    return [
        f"With damping, {num(m)}x'' + {num(c)}x' + {num(k)}x = 0 has characteristic "
        f"roots r = (−c ± √(c² − 4mk))/(2m).",
        "The discriminant is negative here, so the imaginary part is the observed "
        "frequency.",
        f"ω₀ = √(k/m) = {num(w0)},  damping ratio term (c/2m)² = "
        f"{num((c / (2 * m)) ** 2)}",
        f"ω_d = √(ω₀² − (c/2m)²) = {num(ans)}",
        "Damping always *lowers* the frequency, never raises it.",
    ]


@DERIVATIONS.register("vibrations", "damped_freq")
def _vib_damped(p: dict, ans: float) -> list[str]:
    return _ms_damped(p, ans)


@DERIVATIONS.register("vibrations", "steady_amplitude")
def _vib_amp(p: dict, ans: float) -> list[str]:
    m, k, c, w, f0 = p["m"], p["k"], p["c"], p["w"], p["f0"]
    stiff = k - m * w * w
    return [
        f"At steady state the transient has died and only the driven response "
        f"remains, at the forcing frequency {num(w)}.",
        "Substituting a sinusoid leaves amplitude = F₀ / √((k − mω²)² + (cω)²).",
        f"k − mω² = {num(k)} − {num(m)}·{num(w)}² = {num(stiff)}",
        f"cω = {num(c)}·{num(w)} = {num(c * w)}",
        f"= {num(f0)} / √({num(stiff)}² + {num(c * w)}²) = {num(ans)}",
    ]


@DERIVATIONS.register("rlc", "natural_freq")
def _rlc_natural(p: dict, ans: float) -> list[str]:
    ind, cap = p["ind"], p["cap"]
    return [
        "An LC loop obeys L·q'' + q/C = 0 — the same equation as a spring, with "
        "L for mass and 1/C for stiffness.",
        f"ω = √(1/(LC)) = √(1/({num(ind)}·{num(cap)}))",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("rlc", "damped_freq")
def _rlc_damped(p: dict, ans: float) -> list[str]:
    ind, res, cap = p["ind"], p["res"], p["cap"]
    w0 = math.sqrt(1 / (ind * cap))
    return [
        "Resistance plays the damping role: L q'' + R q' + q/C = 0.",
        f"ω₀ = √(1/(LC)) = {num(w0)},  (R/2L)² = {num((res / (2 * ind)) ** 2)}",
        f"ω_d = √(ω₀² − (R/2L)²) = {num(ans)}",
    ]


@DERIVATIONS.register("system_eig", "larger_eig", "smaller_eig")
def _system_eig(p: dict, ans: float) -> list[str]:
    a, b, c, d = p["a"], p["b"], p["c"], p["d"]
    tr, det = a + d, a * d - b * c
    return [
        "x' = Ax has solutions e^(λt)v exactly when Av = λv.",
        "That needs det(A − λI) = 0:  λ² − (trace)λ + (det) = 0.",
        f"trace = {num(a)} + {num(d)} = {num(tr)},  det = {num(a)}·{num(d)} − "
        f"{num(b)}·{num(c)} = {num(det)}",
        f"λ² − {num(tr)}λ + {num(det)} = 0",
        f"The requested eigenvalue is {num(ans)}",
    ]


# ------------------------------------------------------------------ Laplace


@DERIVATIONS.register("laplace_transform", "exp")
def _lap_exp(p: dict, ans: float) -> list[str]:
    a, s0 = p["a"], p["s0"]
    return [
        f"L{{e^({num(a)}t)}} = ∫₀^∞ e^(−st)·e^({num(a)}t) dt",
        f"= ∫₀^∞ e^(−(s−{num(a)})t) dt — one exponential, so integrate directly.",
        f"= 1/(s − {num(a)}), valid while s > {num(a)} or the integral diverges.",
        f"At s = {num(s0)}: 1/({num(s0)} − {num(a)}) = {num(ans)}",
    ]


@DERIVATIONS.register("laplace_transform", "cos")
def _lap_cos(p: dict, ans: float) -> list[str]:
    w, s0 = p["w"], p["s0"]
    return [
        f"L{{cos({num(w)}t)}} = ∫₀^∞ e^(−st)cos({num(w)}t) dt",
        "Integrating by parts twice returns the original integral, and solving the "
        "resulting equation for it gives",
        f"  s/(s² + {num(w)}²)",
        f"At s = {num(s0)}: {num(s0)}/({num(s0)}² + {num(w)}²) = {num(ans)}",
    ]


@DERIVATIONS.register("laplace_transform", "power")
def _lap_power(p: dict, ans: float) -> list[str]:
    n, s0 = p["n"], p["s0"]
    return [
        f"L{{t^{n}}} = ∫₀^∞ e^(−st)·t^{n} dt",
        f"Each integration by parts drops the power by one and divides by s, "
        f"{n} times over.",
        f"= {n}!/s^{n + 1} = {math.factorial(n)}/s^{n + 1}",
        f"At s = {num(s0)}: {math.factorial(n)}/{num(s0)}^{n + 1} = {num(ans)}",
    ]


@DERIVATIONS.register("laplace_inverse", "exp")
def _lapinv_exp(p: dict, ans: float) -> list[str]:
    a, t0 = p["a"], p["t0"]
    return [
        f"Which function transforms to 1/(s − {num(a)})?",
        f"∫₀^∞ e^(−st)e^({num(a)}t) dt = 1/(s − {num(a)}), so the inverse is "
        f"e^({num(a)}t) — the transform is one-to-one, so reading the table "
        f"backwards is legitimate.",
        f"At t = {num(t0)}: e^({num(a)}·{num(t0)}) = {num(ans)}",
    ]


@DERIVATIONS.register("laplace_inverse", "sin")
def _lapinv_sin(p: dict, ans: float) -> list[str]:
    w, t0 = p["w"], p["t0"]
    return [
        f"The standard pair is L{{sin({num(w)}t)}} = {num(w)}/(s² + {num(w)}²), "
        f"which comes from integrating by parts twice and solving for the integral.",
        f"Here the numerator is 1 rather than {num(w)}, so the inverse carries a "
        f"factor 1/{num(w)}.",
        f"At t = {num(t0)}: sin({num(w)}·{num(t0)})/{num(w)} = {num(ans)} (radians)",
    ]


@DERIVATIONS.register("laplace_inverse", "cos")
def _lapinv_cos(p: dict, ans: float) -> list[str]:
    w, t0 = p["w"], p["t0"]
    return [
        f"L{{cos({num(w)}t)}} = s/(s² + {num(w)}²) — the same parts-twice "
        f"argument as the sine, differing only in which term survives.",
        f"So s/(s² + {num(w)}²) inverts to cos({num(w)}t).",
        f"At t = {num(t0)}: cos({num(w)}·{num(t0)}) = {num(ans)} (radians)",
    ]


@DERIVATIONS.register("laplace_props", "shift_value")
def _lap_shift(p: dict, ans: float) -> list[str]:
    a, w, s0 = p["a"], p["w"], p["s0"]
    return [
        f"Multiplying cos({num(w)}t) by e^({num(a)}t) in time shifts s in the "
        f"transform:",
        "  L{e^(at)f(t)} = F(s − a) — the first shifting theorem, straight out of "
        "the defining integral.",
        f"So the transform is evaluated at s − {num(a)} = {num(s0)} − {num(a)} = "
        f"{num(s0 - a)}.",
        f"= {num(ans)}",
    ]


@DERIVATIONS.register("laplace_ivp", "value")
def _lap_ivp(p: dict, ans: float) -> list[str]:
    a, y0, t1 = p["a"], p["y0"], p["t1"]
    return [
        f"Transforming y' + {num(a)}y = 0 turns the derivative into algebra:",
        f"  sY − y₀ + {num(a)}Y = 0  ⟹  Y = y₀/(s + {num(a)})",
        f"That inverts to y(t) = {num(y0)}·e^(−{num(a)}t).",
        f"y({num(t1)}) = {num(ans)}",
    ]


@DERIVATIONS.register("step_function", "transform_value")
def _step(p: dict, ans: float) -> list[str]:
    a, s0 = p["a"], p["s0"]
    return [
        f"u(t − {num(a)}) is 0 until {num(a)}, so the integral starts there:",
        f"  ∫_{num(a)}^∞ e^(−st) dt = e^(−{num(a)}s)/s",
        f"At s = {num(s0)}: e^(−{num(a)}·{num(s0)})/{num(s0)} = {num(ans)}",
    ]


@DERIVATIONS.register("dirac_delta", "transform_value")
def _delta(p: dict, ans: float) -> list[str]:
    a, s0 = p["a"], p["s0"]
    return [
        f"δ(t − {num(a)}) picks out the value of whatever it multiplies at "
        f"t = {num(a)} — that is its defining property.",
        f"L{{δ(t − {num(a)})}} = ∫₀^∞ e^(−st)δ(t − {num(a)}) dt = e^(−{num(a)}s)",
        f"At s = {num(s0)}: e^(−{num(a)}·{num(s0)}) = {num(ans)}",
    ]


@DERIVATIONS.register("dirac_delta", "impulse_response")
def _impulse(p: dict, ans: float) -> list[str]:
    t1 = p["t1"]
    return [
        "An impulse deposits its whole effect instantly, so it acts as a sudden "
        "change in initial condition rather than as ongoing forcing.",
        "After the strike the system evolves freely from that jump.",
        f"y({num(t1)}) = {num(ans)}",
    ]


# ----------------------------------------------------------------- numerical


@DERIVATIONS.register("euler_method", "two_step")
def _euler(p: dict, ans: float) -> list[str]:
    a, b, y0, h = p["a"], p["b"], p["y0"], p["h"]
    return [
        f"For y' = {num(a)}y {signed(b)}, Euler follows the tangent for one step "
        f"and re-reads the slope there.",
        f"  y_(n+1) = y_n + h·f(t_n, y_n),  h = {num(h)}",
        f"Step 1 from y₀ = {num(y0)}, then step 2 from the result.",
        f"After two steps: {num(ans)}",
        "The error per step is O(h²), which is why halving h roughly quarters it.",
    ]


@DERIVATIONS.register("rk4_step", "one_step")
def _rk4(p: dict, ans: float) -> list[str]:
    lam, y0, h = p["lam"], p["y0"], p["h"]
    return [
        "RK4 samples the slope four times across the step and takes a weighted "
        "average, so the errors of the individual samples cancel.",
        "  y₁ = y₀ + (h/6)(k₁ + 2k₂ + 2k₃ + k₄)",
        f"With y' = {num(lam)}y, y₀ = {num(y0)}, h = {num(h)}:",
        f"y₁ = {num(ans)}",
    ]


# ---------------------------------------------------------------------- PDEs


@DERIVATIONS.register("bvp_eigenvalue", "lambda_n")
def _bvp(p: dict, ans: float) -> list[str]:
    n, ell = p["n"], p["ell"]
    return [
        f"X'' + λX = 0 with X(0) = X({num(ell)}) = 0.",
        "Negative or zero λ forces X ≡ 0, so only positive λ gives a real mode.",
        f"Then X = sin(√λ x), and X({num(ell)}) = 0 needs √λ·{num(ell)} = nπ.",
        f"λ_{n} = (nπ/L)² = ({n}π/{num(ell)})² = {num(ans)}",
    ]


@DERIVATIONS.register("heat_mode", "value")
def _heat(p: dict, ans: float) -> list[str]:
    ell, bcoef, alpha, x, t = p["ell"], p["bcoef"], p["alpha"], p["x"], p["t"]
    return [
        f"Separating u = X(x)T(t) in u_t = {num(alpha)}u_xx splits it into the "
        f"eigenvalue problem in x and simple decay in t.",
        f"  u = {num(bcoef)}·sin(πx/{num(ell)})·e^(−{num(alpha)}(π/{num(ell)})²t)",
        "The time factor only ever decays — heat spreads out, it does not "
        "oscillate.",
        f"At x = {num(x)}, t = {num(t)}: {num(ans)}",
    ]


@DERIVATIONS.register("wave_mode", "value")
def _wave(p: dict, ans: float) -> list[str]:
    n, x, t = p["n"], p["x"], p["t"]
    return [
        "Separating u = X(x)T(t) in u_tt = c²u_xx gives the same modes in x, but "
        "the time factor oscillates instead of decaying.",
        f"  u = B·sin(nπx/L)·cos(nπct/L),  n = {n}",
        "That is the difference between a wave and heat: cos, not e^(−…).",
        f"At x = {num(x)}, t = {num(t)}: {num(ans)}",
    ]


@DERIVATIONS.register("fourier", "a_n", "b_n")
def _fourier(p: dict, ans: float) -> list[str]:
    n, ell = p["n"], p["ell"]
    return [
        "Sines and cosines of different frequencies are orthogonal over the "
        "period — their product integrates to zero.",
        "So multiplying the series by one mode and integrating kills every other "
        "term, leaving that coefficient alone.",
        f"  coefficient = (1/L)∫ f(x)·(mode {n}) dx,  L = {num(ell)}",
        f"= {num(ans)}",
    ]
