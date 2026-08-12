"""Where each counting and number-theory result comes from.

These formulas are short enough that a solution can state one and substitute in
two lines and look complete. The reasoning is the whole subject, though: a
learner who has memorised n!/(n−r)! without the slot-filling argument cannot
adapt it the moment the question changes shape.
"""
from __future__ import annotations

from math import gcd

from engine.feedback.derive import DERIVATIONS, num


@DERIVATIONS.register("proofs_combinatorics", "permutation")
def _permutation(p: dict, ans: float) -> list[str]:
    n, r = p["n"], p["r"]
    return [
        f"Fill {r} ordered slots from {n} distinct items.",
        f"The first slot has {n} choices, the next {n - 1}, and so on for {r} slots.",
        f"P({n},{r}) = {' × '.join(str(n - i) for i in range(r))} = {num(ans)}",
        f"Written compactly, {n}!/({n}−{r})! — the factorial in the denominator "
        f"cancels the slots never filled.",
    ]


@DERIVATIONS.register("proofs_combinatorics", "combination")
def _combination(p: dict, ans: float) -> list[str]:
    n, r = p["n"], p["r"]
    from math import factorial
    perms = factorial(n) // factorial(n - r)
    return [
        "Order does not matter here, so start from the ordered count and remove "
        "the double-counting.",
        f"Ordered: P({n},{r}) = {perms}",
        f"Each unordered set of {r} was counted {r}! = {factorial(r)} times, once "
        f"per arrangement.",
        f"C({n},{r}) = {perms}/{factorial(r)} = {num(ans)}",
    ]


@DERIVATIONS.register("proofs_combinatorics", "circular")
def _circular(p: dict, ans: float) -> list[str]:
    n = p["n"]
    return [
        f"Around a circle there is no first seat, so the {n} rotations of an "
        f"arrangement are all the same arrangement.",
        f"Fix one person to break the symmetry; the remaining {n - 1} are then a "
        f"straight-line problem.",
        f"({n}−1)! = {n - 1}! = {num(ans)}",
    ]


@DERIVATIONS.register("floor", "floor_val")
def _floor_val(p: dict, ans: float) -> list[str]:
    a, b = p["p"], p["q"]
    return [
        "⌊x⌋ is the largest integer not exceeding x.",
        f"{a}/{b} = {num(a / b)}",
        f"The largest integer at or below that is {num(ans)}",
        "For negatives this rounds *down*, not toward zero — ⌊−2.3⌋ is −3.",
    ]


@DERIVATIONS.register("floor", "count_multiples")
def _count_multiples(p: dict, ans: float) -> list[str]:
    n, d = p["n"], p["d"]
    return [
        f"The multiples of {d} up to {n} are {d}·1, {d}·2, …, {d}·k.",
        f"The largest k allowed satisfies {d}·k ≤ {n}, so k = ⌊{n}/{d}⌋.",
        f"{n}/{d} = {num(n / d)}  ⟹  k = {num(ans)}",
    ]


@DERIVATIONS.register("function_count", "count")
def _fn_count(p: dict, ans: float) -> list[str]:
    m, n = p["m"], p["n"]
    return [
        f"A function assigns each of the {m} domain elements exactly one image.",
        f"Each choice is independent and has {n} options, so the choices multiply.",
        f"n^m = {n}^{m} = {num(ans)}",
    ]


@DERIVATIONS.register("function_count", "injections")
def _fn_inj(p: dict, ans: float) -> list[str]:
    m, n = p["m"], p["n"]
    return [
        "Injective means no image is reused, so each choice removes one option.",
        f"The first element has {n} images, the next {n - 1}, down through {m} "
        f"elements.",
        f"= {' × '.join(str(n - i) for i in range(m))} = {num(ans)}",
        f"That is P({n},{m}) = {n}!/({n}−{m})! — the same slot-filling count as a "
        f"permutation.",
    ]


@DERIVATIONS.register("function_count", "bijections")
def _fn_bij(p: dict, ans: float) -> list[str]:
    n = p["n"]
    return [
        f"A bijection between two sets of size {n} pairs every element exactly once,",
        f"so it is simply a reordering of the {n} targets.",
        f"{n}! = {num(ans)}",
        "Bijections exist only when the two sets have equal size — otherwise "
        "something is left out or reused.",
    ]


@DERIVATIONS.register("induction_sum", "sum_i")
def _sum_i(p: dict, ans: float) -> list[str]:
    n = p["n"]
    return [
        "Write the sum forwards and backwards and add the two rows:",
        f"  (1 + {n}) + (2 + {n - 1}) + … — every pair totals {n + 1}.",
        f"There are {n} such pairs, counting the sum twice, so 2S = {n}·{n + 1}.",
        f"S = n(n+1)/2 = {n}·{n + 1}/2 = {num(ans)}",
    ]


@DERIVATIONS.register("induction_sum", "sum_i2")
def _sum_i2(p: dict, ans: float) -> list[str]:
    n = p["n"]
    return [
        "The squares have no pairing trick, so this one is proved by induction:",
        "assume n(n+1)(2n+1)/6 for n, add (n+1)², and the formula reappears with "
        "n+1 in place of n.",
        f"= {n}·{n + 1}·{2 * n + 1}/6 = {num(ans)}",
    ]


@DERIVATIONS.register("induction_sum", "sum_cubes")
def _sum_cubes(p: dict, ans: float) -> list[str]:
    n = p["n"]
    tri = n * (n + 1) // 2
    return [
        "The cubes collapse into the square of the triangular number — the sum of "
        "the first n cubes equals the square of the first n integers' sum.",
        f"1 + … + {n} = {n}·{n + 1}/2 = {tri}",
        f"So Σ i³ = ({tri})² = {num(ans)}",
    ]


@DERIVATIONS.register("induction_sum", "sum_odd")
def _sum_odd(p: dict, ans: float) -> list[str]:
    n = p["n"]
    return [
        f"The first {n} odd numbers are 1, 3, 5, …, {2 * n - 1}.",
        "Each new odd number extends a square by one ring (an L of dots), so the "
        "running total is always a perfect square.",
        f"Σ = n² = {n}² = {num(ans)}",
    ]


@DERIVATIONS.register("modular", "add")
def _mod_add(p: dict, ans: float) -> list[str]:
    a, b, m = p["a"], p["b"], p["m"]
    return [
        "Addition survives reduction: reduce first or last, the result agrees.",
        f"{a} + {b} = {a + b}",
        f"{a + b} mod {m} = {num(ans)}  (since {a + b} = {m}·{(a + b) // m} + "
        f"{(a + b) % m})",
    ]


@DERIVATIONS.register("modular", "mul")
def _mod_mul(p: dict, ans: float) -> list[str]:
    a, b, m = p["a"], p["b"], p["m"]
    return [
        "Multiplication survives reduction too, which is what keeps the numbers "
        "small in modular arithmetic.",
        f"{a} × {b} = {a * b}",
        f"{a * b} mod {m} = {num(ans)}  (since {a * b} = {m}·{(a * b) // m} + "
        f"{(a * b) % m})",
    ]


@DERIVATIONS.register("modular", "pow")
def _mod_pow(p: dict, ans: float) -> list[str]:
    a, k, m = p["a"], p["k"], p["m"]
    return [
        f"Reduce after each multiplication rather than computing {a}^{k} whole — "
        f"that is the point of modular exponentiation.",
        f"{a}^{k} = {a ** k}",
        f"{a ** k} mod {m} = {num(ans)}",
    ]


@DERIVATIONS.register("number_theory", "mod")
def _nt_mod(p: dict, ans: float) -> list[str]:
    b, m = p["b"], p["m"]
    return [
        "The division algorithm writes b = qm + r with 0 ≤ r < m, uniquely.",
        f"{b} = {m}·{b // m} + {b % m}",
        f"So {b} mod {m} = {num(ans)}",
    ]


@DERIVATIONS.register("number_theory", "divides")
def _nt_divides(p: dict, ans: float) -> list[str]:
    a, b = p["a"], p["b"]
    return [
        "a divides b when b = a·k for some integer k — equivalently, the "
        "remainder is zero.",
        f"{b} ÷ {a} leaves remainder {b % a}.",
        f"So the answer is {num(ans)} (1 for divides, 0 for not).",
    ]


@DERIVATIONS.register("number_theory", "gcd")
def _nt_gcd(p: dict, ans: float) -> list[str]:
    a, b = p["a"], p["b"]
    steps = ["Euclid's algorithm: gcd(a, b) = gcd(b, a mod b), shrinking each round."]
    x, y = max(a, b), min(a, b)
    while y:
        steps.append(f"  gcd({x}, {y}) = gcd({y}, {x % y})")
        x, y = y, x % y
    steps.append(f"The last non-zero remainder is the gcd: {num(ans)}")
    assert x == gcd(a, b)
    return steps


@DERIVATIONS.register("number_theory", "least_prime_factor")
def _nt_lpf(p: dict, ans: float) -> list[str]:
    n = p["n"]
    return [
        f"Test the primes upward: the first that divides {n} is the least prime "
        f"factor.",
        f"Only primes up to √{n} ≈ {num(n ** 0.5, 2)} need testing — past that a "
        f"factor would already have been paired with a smaller one.",
        f"The smallest prime dividing {n} is {num(ans)}",
    ]


@DERIVATIONS.register("pigeonhole", "min_force")
def _php_force(p: dict, ans: float) -> list[str]:
    k = p["k"]
    return [
        f"With {k} categories, {k} items can all land in different ones — no "
        f"repeat is forced yet.",
        "The next item has nowhere new to go, so it must share.",
        f"{k} + 1 = {num(ans)}",
    ]


@DERIVATIONS.register("pigeonhole", "guaranteed")
def _php_guaranteed(p: dict, ans: float) -> list[str]:
    n, k = p["n"], p["k"]
    return [
        f"Spread {n} items over {k} categories as evenly as possible — that is the "
        f"worst case for the fullest one.",
        f"Even spreading gives {n}/{k} = {num(n / k)} each, which is not a whole "
        f"number, so some category must hold more.",
        f"⌈{n}/{k}⌉ = {num(ans)}",
    ]


@DERIVATIONS.register("set_counting", "union2")
def _union2(p: dict, ans: float) -> list[str]:
    a, b, inter = p["a"], p["b"], p["inter"]
    return [
        "Adding |A| + |B| counts the overlap twice — once in each set.",
        f"{a} + {b} = {a + b}, but the {inter} element(s) of A ∩ B are in there "
        f"twice.",
        f"Subtract the overlap once: {a + b} − {inter} = {num(ans)}",
    ]


@DERIVATIONS.register("set_counting", "intersection")
def _intersection(p: dict, ans: float) -> list[str]:
    a, b, union = p["a"], p["b"], p["union"]
    return [
        "Inclusion–exclusion rearranges: |A ∩ B| = |A| + |B| − |A ∪ B|.",
        "The double-counted part is exactly what the sum exceeds the union by.",
        f"{a} + {b} − {union} = {num(ans)}",
    ]


@DERIVATIONS.register("set_counting", "difference")
def _difference(p: dict, ans: float) -> list[str]:
    b, inter = p["b"], p["inter"]
    return [
        "A \\ B keeps what is in A and not in B.",
        "Every element of A is either shared with B or not, so |A| splits into "
        "|A ∩ B| and |A \\ B|.",
        f"{b} − {inter} = {num(ans)}",
    ]


@DERIVATIONS.register("set_counting", "powerset")
def _powerset(p: dict, ans: float) -> list[str]:
    n = p["n"]
    return [
        f"Building a subset means deciding, for each of the {n} elements, "
        f"in or out.",
        f"That is {n} independent binary choices, so they multiply.",
        f"2^{n} = {num(ans)}",
    ]


@DERIVATIONS.register("set_counting", "cartesian")
def _cartesian(p: dict, ans: float) -> list[str]:
    a, b = p["a"], p["b"]
    return [
        "An ordered pair picks one element from A and one from B.",
        f"The two picks are independent, so each of the {a} first choices pairs "
        f"with each of the {b} second choices.",
        f"{a} × {b} = {num(ans)}",
    ]


@DERIVATIONS.register("set_counting", "offdiag")
def _offdiag(p: dict, ans: float) -> list[str]:
    n = p["n"]
    return [
        f"All ordered pairs from a set of {n}: {n} × {n} = {n * n}.",
        f"The pairs with x = y are the {n} diagonal ones.",
        f"{n * n} − {n} = {num(ans)}",
    ]


@DERIVATIONS.register("set_counting", "union3")
def _union3(p: dict, ans: float) -> list[str]:
    a, b, c = p["a"], p["b"], p["c"]
    ab, ac, bc, t = p["ab"], p["ac"], p["bc"], p["triple"]
    return [
        "With three sets the corrections alternate: add the singles, remove each "
        "pairwise overlap, then put the triple overlap back.",
        "It was added 3 times and removed 3 times, so it needs restoring once.",
        f"({a}+{b}+{c}) − ({ab}+{ac}+{bc}) + {t}",
        f"= {a + b + c} − {ab + ac + bc} + {t} = {num(ans)}",
    ]
