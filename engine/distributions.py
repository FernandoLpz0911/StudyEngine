"""Plottable shapes for the distributions the exam asks about.

A learner can compute E[X] for a Gamma and still not know what a Gamma *looks
like* — which way it skews, what happens to the tail as alpha grows, why the
exponential is the alpha=1 case. That is a gap arithmetic practice does not close,
because none of the generators ever draw the thing they are asking about.

The curves are sampled here rather than in the browser, from the *same*
`scipy.stats` objects the generators and graders use. A second implementation in
TypeScript would be a second source of truth for the same mathematics, free to
drift, and a plot that disagrees with the grader teaches the wrong shape
confidently. Same reasoning as a generator owning its worked solution (ADR-0003).

Pure functions over parameters; nothing here reads the database or the log.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from scipy import stats

#: Points sampled across a continuous support. Enough that a polyline reads as a
#: smooth curve at any plausible width without shipping a large payload.
CURVE_POINTS = 160
#: Cap on the stems drawn for a discrete distribution. Past this the individual
#: masses are thinner than a pixel and the shape is better read as continuous.
MAX_STEMS = 60


@dataclass(frozen=True)
class Param:
    """One tunable knob, with the range the explorer's slider spans."""

    name: str
    label: str
    min: float
    max: float
    step: float
    default: float
    #: What moving this does to the shape. The slider shows the *what*; this says
    #: the *why*, which is the part that survives into an exam question.
    effect: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class Related:
    """A neighbouring family, and the relationship. Exam P is largely built out
    of these — half the paper is one distribution wearing another's clothes, and
    a learner who knows the map has far less to memorise."""

    key: str
    note: str

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class Family:
    """A distribution the syllabus covers, and how to draw it."""

    key: str
    name: str
    kind: str  # "continuous" | "discrete"
    params: tuple[Param, ...]
    #: One sentence on what the shape *is*, in shape terms rather than formulas —
    #: the plot is already showing the formula's consequences.
    blurb: str
    #: The situation this distribution *is*, stated once in plain terms.
    models: str = ""
    #: Concrete cases, actuarial where the exam is actuarial. Recognition is the
    #: skill being tested — the algebra is worthless if the wrong family is picked.
    examples: tuple[str, ...] = ()
    #: The phrase in a problem statement that gives it away.
    tell: str = ""
    #: Where it sits among its neighbours.
    related: tuple[Related, ...] = ()
    #: Traps this family is known for on the exam.
    caution: str = ""
    #: Not named by the Exam P syllabus and absent from every official sample
    #: question. Kept because the shapes are worth knowing and Exam FAM/STAM do
    #: test them — but labelled, so study time is not spent on them by accident.
    off_syllabus: bool = False

    def as_dict(self) -> dict:
        return {
            "key": self.key,
            "name": self.name,
            "kind": self.kind,
            "blurb": self.blurb,
            "models": self.models,
            "examples": list(self.examples),
            "tell": self.tell,
            "caution": self.caution,
            "off_syllabus": self.off_syllabus,
            "related": [r.as_dict() for r in self.related],
            "params": [p.as_dict() for p in self.params],
        }


def _p(name, label, lo, hi, step, default, effect="") -> Param:
    return Param(name, label, lo, hi, step, default, effect)


def _r(key, note) -> Related:
    return Related(key, note)


#: Keyed by the generator `kind` it corresponds to, so a concept's plot is found
#: from `concept.generator["kind"]` with no second mapping table to maintain.
FAMILIES: dict[str, Family] = {
    "normal": Family(
        "normal", "Normal", "continuous",
        (
            _p("mu", "μ (mean)", -10, 20, 0.5, 0, "Slides the whole curve. Shape is untouched."),
            _p("sigma", "σ (sd)", 0.5, 8, 0.1, 1,
               "Widens it. Area is fixed at 1, so wider forces shorter."),
        ),
        "Symmetric bell. μ slides it, σ widens it — the area stays 1, so\n"
        "wider means shorter.",
        models="What you get when many small independent effects add up, whatever "
               "those effects were individually distributed as. That is the Central "
               "Limit Theorem, and it is why this shape is everywhere.",
        examples=(
            "Total claims on a large portfolio — thousands of small independent losses added.",
            "The average of a large sample, no matter what the individual draws looked like.",
            "Measurement error, where many tiny disturbances accumulate.",
        ),
        tell="\"approximately normal\", \"large sample\", \"the average of n\", or any sum "
             "of many independent pieces.",
        caution="Standardise before using a table: Z = (X − μ)/σ. Most lost marks here "
                "are arithmetic on that step, not the concept.",
        related=(
            _r("lognormal", "If X is Normal then e^X is Lognormal — the multiplicative version."),
            _r("chisquare", "Add k squared standard Normals and you get Chi-square with k df."),
            _r("binomial", "A Binomial with large n approaches this shape."),
        ),
    ),
    "exponential": Family(
        "exponential", "Exponential", "continuous",
        (_p("lam", "λ (rate)", 0.1, 3, 0.05, 1,
            "Events per unit time. Higher λ means faster decay and shorter waits — "
            "the mean is 1/λ."),),
        "Starts at its highest and decays. Memoryless: the tail past any\n"
        "point is the same shape again.",
        models="The waiting time until the next event, when events arrive at a "
               "constant average rate and independently of each other.",
        examples=(
            "Time until the next claim arrives at an insurer.",
            "Lifetime of a component whose failure rate does not change with age.",
            "Gap between arrivals at a queue.",
        ),
        tell="\"time until\", \"waiting time\", \"constant failure rate\", or the word "
             "memoryless outright.",
        caution="Memorylessness is the whole point: P(X > s + t | X > s) = P(X > t). "
                "A component that has survived ten years is as good as new.",
        related=(
            _r("poisson", "Two views of one process: Poisson counts the events, "
                          "Exponential times the gaps between them."),
            _r("gamma", "Gamma with α = 1 is exactly this."),
            _r("weibull", "Weibull with α = 1 is exactly this — the constant-hazard case."),
            _r("geometric", "The discrete analogue: also memoryless, also decreasing."),
        ),
    ),
    "gamma": Family(
        "gamma", "Gamma", "continuous",
        (
            _p("alpha", "α (shape)", 0.5, 8, 0.1, 2,
               "How many exponentials are being added. Raising it moves the peak off "
               "zero and pulls the shape toward a Normal."),
            _p("theta", "θ (scale)", 0.2, 4, 0.1, 1,
               "Stretches the horizontal axis. Changes the units, not the shape."),
        ),
        "A sum of α exponentials. At α=1 it *is* the exponential; as α\n"
        "grows it humps up and turns Normal.",
        models="The total waiting time for α events, when each gap is exponential. "
               "Also the standard workhorse for aggregate loss amounts.",
        examples=(
            "Time until the third claim arrives.",
            "Total rainfall over a season, as an accumulation of independent showers.",
            "Aggregate severity when losses pile up additively.",
        ),
        tell="\"time until the k-th event\", or a positive skewed quantity built by adding "
             "smaller positive pieces.",
        caution="Mean is αθ and variance αθ² — the scale enters the variance squared. "
                "Watch for sources that parameterise by rate 1/θ instead.",
        related=(
            _r("exponential", "The α = 1 case."),
            _r("chisquare", "Chi-square with k df is Gamma with α = k/2, θ = 2."),
            _r("normal", "As α grows the skew washes out and this approaches a Normal."),
        ),
    ),
    "beta": Family(
        "beta", "Beta", "continuous",
        (
            _p("alpha", "α", 0.5, 6, 0.1, 2, "Pulls mass toward 1. Think of it as "
                                             "successes already seen."),
            _p("beta", "β", 0.5, 6, 0.1, 2, "Pulls mass toward 0 — failures seen. "
                                            "Equal and large gives a tight centre."),
        ),
        "Lives on [0,1]. α pulls mass right, β pulls it left; equal and\n"
        "large means a tight centre.",
        models="A quantity that must lie between 0 and 1 — a proportion, a rate, or a "
               "probability that is itself uncertain.",
        examples=(
            "The fraction of a portfolio that defaults this year.",
            "A loss ratio (claims paid ÷ premium collected).",
            "The proportion of a job completed at a random moment.",
        ),
        tell="anything stated as a proportion, percentage or probability whose value is "
             "itself random.",
        caution="Both parameters below 1 gives a U shape with mass piled at both ends — "
                "not the hump most people picture. Move the sliders to 0.5 and look.",
        related=(
            _r("continuous_uniform", "α = β = 1 is the uniform on [0,1]."),
        ),
    ),
    "lognormal": Family(
        "lognormal", "Lognormal", "continuous",
        (
            _p("mu", "μ (of log X)", -1, 3, 0.1, 0,
               "The mean of log X, not of X. Slides the whole thing multiplicatively."),
            _p("sigma", "σ (of log X)", 0.1, 1.5, 0.05, 0.5,
               "Spread of log X. Raising it stretches the right tail hard."),
        ),
        "Right-skewed and positive only — what you get when the\n"
        "*logarithm* is Normal.",
        models="A positive quantity produced by many independent effects that "
               "*multiply* rather than add. Taking logs turns the products into sums, "
               "and the CLT does the rest.",
        examples=(
            "Individual claim severity — most claims small, a few enormous.",
            "Asset prices compounding over time.",
            "Income distributions.",
        ),
        tell="a positive, right-skewed quantity, or a problem that hands you the "
             "distribution of log X.",
        caution="μ and σ describe log X, so E[X] is exp(μ + σ²/2), not exp(μ). This is "
                "one of the most reliably missed facts on the paper.",
        related=(_r("normal", "log X is exactly Normal(μ, σ²)."),),
        off_syllabus=True,
    ),
    "continuous_uniform": Family(
        "continuous_uniform", "Continuous uniform", "continuous",
        (
            _p("a", "a (min)", -5, 10, 0.5, 0, "Left edge of the slab."),
            _p("b", "b (max)", -4, 20, 0.5, 5, "Right edge. Widening lowers the height, "
                                               "since the area must stay 1."),
        ),
        "A flat slab. Every interval of equal width inside [a,b] is\n"
        "equally likely.",
        models="Complete indifference across a range: nothing in [a,b] is favoured over "
               "anything else.",
        examples=(
            "Arrival at a random moment during a 20-minute window.",
            "Rounding error when a figure is recorded to the nearest unit.",
            "A point dropped at random on a line segment.",
        ),
        tell="\"uniformly distributed\", \"at random between\", \"equally likely anywhere in\".",
        caution="Probabilities are just length ratios — no integration needed. "
                "Mean (a+b)/2, variance (b−a)²/12.",
        related=(
            _r("beta", "The Beta with α = β = 1 on [0,1]."),
            _r("discrete_uniform", "The countable version."),
        ),
    ),
    "pareto": Family(
        "pareto", "Pareto", "continuous",
        (
            _p("alpha", "α (shape)", 1.1, 6, 0.1, 3,
               "Tail weight. *Lower* α means a heavier tail and more extreme outcomes."),
            _p("theta", "θ (scale)", 0.5, 5, 0.1, 1, "Where the distribution starts."),
        ),
        "A heavy tail: it falls off far more slowly than an exponential,\n"
        "so extremes stay plausible.",
        models="Losses where a small number of enormous outcomes dominate the total. "
               "The classic large-claim model.",
        examples=(
            "Large liability or catastrophe claims.",
            "Wealth and income at the top of the distribution.",
            "City sizes, file sizes — anything with a fat upper tail.",
        ),
        tell="\"heavy tailed\", \"large losses\", or a survival function that decays like a "
             "power rather than an exponential.",
        caution="Moments can simply fail to exist: the mean needs α > 1 and the variance "
                "needs α > 2. An exam question can ask for a mean that is infinite.",
        related=(_r("exponential", "Contrast: the exponential tail dies far faster."),),
        off_syllabus=True,
    ),
    "weibull": Family(
        "weibull", "Weibull", "continuous",
        (
            _p("alpha", "α (shape)", 0.5, 4, 0.1, 1.5,
               "Bends the hazard rate. Below 1 the risk falls with age; at 1 it is "
               "constant; above 1 it rises."),
            _p("theta", "θ (scale)", 0.5, 5, 0.1, 2, "Stretches the time axis."),
        ),
        "Exponential with a bendable hazard: α<1 fails early, α=1 is\n"
        "exponential, α>1 wears out.",
        models="Lifetimes where the failure rate changes with age — the exponential's "
               "constant-risk assumption relaxed.",
        examples=(
            "Machinery that wears out (α > 1) — risk climbs with age.",
            "Manufacturing defects surfacing early (α < 1) — survivors get safer.",
            "Component life in reliability work generally.",
        ),
        tell="\"failure rate increases/decreases with time\", or an explicit hazard function.",
        caution="α is the only thing that decides whether risk rises or falls. θ just "
                "rescales time and cannot change that.",
        related=(_r("exponential", "α = 1 is exactly the exponential."),),
        off_syllabus=True,
    ),
    "chisquare": Family(
        "chisquare", "Chi-square", "continuous",
        (_p("k", "k (df)", 1, 12, 1, 3,
            "Degrees of freedom — how many squared Normals were added. Higher k moves "
            "the peak right and restores symmetry."),),
        "Sum of k squared standard Normals. Right-skewed at low k,\n"
        "symmetric as k grows.",
        models="What you get by squaring k independent standard Normals and adding them.",
        examples=(
            "Sampling distribution of a sample variance.",
            "Goodness-of-fit statistics.",
        ),
        tell="squared Normal quantities being summed, or degrees of freedom mentioned.",
        caution="Mean is k and variance is 2k. Positive only — squaring destroys the sign.",
        related=(
            _r("gamma", "It is a Gamma with α = k/2 and θ = 2."),
            _r("normal", "Built from squared standard Normals."),
        ),
        off_syllabus=True,
    ),
    "binomial": Family(
        "binomial", "Binomial", "discrete",
        (
            _p("n", "n (trials)", 1, 40, 1, 10,
               "How many independent trials. More trials shifts and widens the count."),
            _p("p", "p (success)", 0.05, 0.95, 0.05, 0.5,
               "Success chance per trial. At 0.5 it is symmetric; away from it the "
               "shape skews toward the rarer outcome."),
        ),
        "n independent coin flips. Symmetric at p=0.5, skewed toward the\n"
        "rarer outcome otherwise.",
        models="The number of successes in a *fixed* number of independent trials that "
               "each succeed with the same probability.",
        examples=(
            "How many of 100 policies file a claim this year.",
            "Number of defective items in a batch of 20, sampled with replacement.",
            "Heads in 10 coin tosses.",
        ),
        tell="a fixed n stated up front, independent trials, and a constant success "
             "probability.",
        caution="The count of trials is fixed and the count of successes is random. If "
                "it is the other way round you want Geometric or Negative binomial.",
        related=(
            _r("bernoulli", "n = 1 is a single Bernoulli trial."),
            _r("poisson", "Large n with small p, holding np = λ, becomes Poisson."),
            _r("hypergeometric", "The same setup *without* replacement."),
            _r("normal", "Large n approaches a Normal."),
        ),
    ),
    "poisson": Family(
        "poisson", "Poisson", "discrete",
        (_p("lam", "λ (rate)", 0.2, 20, 0.2, 3,
            "Expected count in the window. It is both the mean and the variance; "
            "raising it shifts and widens together."),),
        "Counts of rare events in a fixed window. Mean and variance are\n"
        "both λ.",
        models="The number of events in a fixed interval of time or space, when events "
               "occur independently at a constant average rate.",
        examples=(
            "Claims arriving at an insurer per month.",
            "Accidents at a junction per year.",
            "Defects per square metre of material.",
        ),
        tell="\"per hour\", \"per year\", \"on average λ events\" — a rate over a stated window.",
        caution="Rescale λ with the window. If it is 3 per hour and the question asks "
                "about 20 minutes, λ becomes 1.",
        related=(
            _r("exponential", "The gaps between Poisson events are exponential."),
            _r("binomial", "The limit of a Binomial with large n and small p."),
            _r("negbinomial", "Use this instead when the variance exceeds the mean."),
        ),
    ),
    "geometric": Family(
        "geometric", "Geometric", "discrete",
        (_p("p", "p (success)", 0.05, 0.9, 0.05, 0.3,
            "Success chance per trial. Higher p means the first success comes sooner "
            "and the decay is steeper."),),
        "Trials until the first success. Always decreasing — the first\n"
        "trial is the single likeliest.",
        models="How many independent trials until the first success, when each trial "
               "succeeds with the same probability.",
        examples=(
            "Policies inspected until the first fraudulent one is found.",
            "Coin tosses until the first head.",
            "Months until a device first fails.",
        ),
        tell="\"until the first\", \"how many attempts before\".",
        caution="Two conventions exist — counting trials (support 1,2,3…, mean 1/p) or "
                "failures (support 0,1,2…, mean (1−p)/p). This app counts trials.",
        related=(
            _r("negbinomial", "The r = 1 case."),
            _r("exponential", "The continuous analogue — also memoryless."),
        ),
    ),
    "negbinomial": Family(
        "negbinomial", "Negative binomial", "discrete",
        (
            _p("r", "r (successes)", 1, 10, 1, 3,
               "How many successes to wait for. Raising it pushes the hump right and "
               "away from a pure decay."),
            _p("p", "p (success)", 0.05, 0.9, 0.05, 0.4,
               "Success chance per trial. Lower p means a longer, flatter wait."),
        ),
        "Trials until the r-th success — the geometric repeated r times,\n"
        "so it humps rather than decays.",
        models="How many trials until the r-th success. Also the standard fix for count "
               "data whose variance exceeds its mean, which Poisson cannot represent.",
        examples=(
            "Calls made until the fifth sale.",
            "Claim counts across a heterogeneous portfolio, where some policyholders "
            "are far riskier than others.",
        ),
        tell="\"until the r-th\", or counts that are more variable than a Poisson allows.",
        caution="Variance is always greater than the mean here — that is precisely what "
                "it is chosen for.",
        related=(
            _r("geometric", "r = 1 is the geometric."),
            _r("poisson", "Reach for this when Poisson's variance = mean does not hold."),
        ),
    ),
    "hypergeometric": Family(
        "hypergeometric", "Hypergeometric", "discrete",
        (
            _p("N", "N (population)", 5, 60, 1, 30,
               "Population size. As N grows the draws stop interfering and this "
               "approaches a Binomial."),
            _p("K", "K (successes)", 1, 40, 1, 10, "How many successes exist in the population."),
            _p("n", "n (drawn)", 1, 20, 1, 6, "How many are drawn, without replacement."),
        ),
        "Binomial without replacement: each draw changes what is left, so\n"
        "the trials are not independent.",
        models="Successes in a sample drawn *without replacement* from a finite "
               "population, so each draw changes the odds for the next.",
        examples=(
            "Auditing 6 policies from a file of 30 that contains 10 errors.",
            "Drawing cards from a deck without putting them back.",
            "Quality inspection of a small finite batch.",
        ),
        tell="\"without replacement\", or a small finite population stated explicitly.",
        caution="If replacement is mentioned, or the population is huge relative to the "
                "sample, use the Binomial instead — that is the usual trap.",
        related=(_r("binomial", "The same question *with* replacement."),),
    ),
    "discrete_uniform": Family(
        "discrete_uniform", "Discrete uniform", "discrete",
        (_p("n", "n (outcomes)", 2, 20, 1, 6,
            "How many equally likely outcomes. Each carries exactly 1/n."),),
        "A fair die with n faces. Every outcome carries exactly 1/n.",
        models="A finite set of outcomes, none favoured over any other.",
        examples=(
            "A fair die roll.",
            "Picking one of n records at random.",
        ),
        tell="\"equally likely\", \"a fair die\", \"chosen at random from n\".",
        caution="Over 1..n the mean is (n+1)/2 and the variance (n²−1)/12. Both shift if "
                "the labels do not start at 1.",
        related=(_r("continuous_uniform", "The continuous version."),),
    ),
    "bernoulli": Family(
        "bernoulli", "Bernoulli", "discrete",
        (_p("p", "p (success)", 0.05, 0.95, 0.05, 0.5,
            "The whole distribution: mass p at 1 and 1−p at 0."),),
        "The building block every other count distribution is made of.",
        models="One trial with two outcomes. Everything that counts successes is built "
               "by repeating this.",
        examples=(
            "Does this policy file a claim this year — yes or no.",
            "A single coin toss.",
            "An indicator variable for whether an event happened.",
        ),
        tell="a single yes/no outcome, or an indicator variable.",
        caution="Mean p, variance p(1−p) — maximised at p = 0.5, and near zero when the "
                "outcome is nearly certain either way.",
        related=(
            _r("binomial", "n independent Bernoullis added together."),
            _r("geometric", "How many Bernoullis until the first success."),
        ),
    ),
}


def _frozen(key: str, params: dict[str, float]):
    """The scipy distribution object for a family, in *exam* parameterisation.

    scipy's own conventions differ from the exam's in several places — its
    `expon`/`gamma` take a scale where the syllabus quotes a rate, its `weibull_min`
    calls the shape `c` — so the translation happens once, here, rather than at
    each call site where it could be done inconsistently.
    """
    p = params

    if key == "normal":
        return stats.norm(loc=p["mu"], scale=max(p["sigma"], 1e-6))
    if key == "exponential":
        return stats.expon(scale=1.0 / max(p["lam"], 1e-6))
    if key == "gamma":
        return stats.gamma(a=max(p["alpha"], 1e-6), scale=max(p["theta"], 1e-6))
    if key == "beta":
        return stats.beta(a=max(p["alpha"], 1e-6), b=max(p["beta"], 1e-6))
    if key == "lognormal":
        return stats.lognorm(s=max(p["sigma"], 1e-6), scale=float(np.exp(p["mu"])))
    if key == "continuous_uniform":
        a, b = p["a"], p["b"]
        if b <= a:
            b = a + 1e-6
        return stats.uniform(loc=a, scale=b - a)
    if key == "pareto":
        return stats.pareto(b=max(p["alpha"], 1.0 + 1e-6), scale=max(p["theta"], 1e-6))
    if key == "weibull":
        return stats.weibull_min(c=max(p["alpha"], 1e-6), scale=max(p["theta"], 1e-6))
    if key == "chisquare":
        return stats.chi2(df=max(int(p["k"]), 1))
    if key == "binomial":
        return stats.binom(n=max(int(p["n"]), 1), p=p["p"])
    if key == "poisson":
        return stats.poisson(mu=max(p["lam"], 1e-6))
    if key == "geometric":
        return stats.geom(p=min(max(p["p"], 1e-6), 1.0))
    if key == "negbinomial":
        return stats.nbinom(n=max(int(p["r"]), 1), p=min(max(p["p"], 1e-6), 1.0))
    if key == "hypergeometric":
        N, K, n = max(int(p["N"]), 1), int(p["K"]), int(p["n"])
        K = min(max(K, 0), N)
        n = min(max(n, 1), N)
        return stats.hypergeom(M=N, n=K, N=n)
    if key == "discrete_uniform":
        return stats.randint(low=1, high=max(int(p["n"]), 1) + 1)
    if key == "bernoulli":
        return stats.bernoulli(p=min(max(p["p"], 0.0), 1.0))
    raise KeyError(f"unknown distribution '{key}'")


def _defaults(family: Family, params: dict[str, float] | None) -> dict[str, float]:
    merged = {p.name: p.default for p in family.params}
    for name, value in (params or {}).items():
        if name in merged:
            merged[name] = float(value)
    return merged


@dataclass(frozen=True)
class Curve:
    """Everything needed to draw one distribution and read it."""

    key: str
    name: str
    kind: str
    params: dict[str, float]
    xs: list[float]
    ys: list[float]
    mean: float | None
    variance: float | None
    #: Probability of the shaded interval, when one was asked for. The point of
    #: the shading: it makes "area under the curve" and "probability" the same
    #: object on screen instead of two facts to be connected later.
    shaded_prob: float | None = None
    lo: float | None = None
    hi: float | None = None

    def as_dict(self) -> dict:
        return asdict(self)


def curve(
    key: str,
    params: dict[str, float] | None = None,
    lo: float | None = None,
    hi: float | None = None,
) -> Curve:
    """Sample a family's density (or mass) over a sensible window.

    The window is the 0.1st–99.9th percentile rather than the full support: an
    exponential runs to infinity and a Normal to both, and a plot scaled to
    include a tail nobody can see wastes the whole width on empty space.
    """
    family = FAMILIES[key]
    values = _defaults(family, params)
    dist = _frozen(key, values)

    if family.kind == "discrete":
        left = int(max(dist.ppf(0.0005), 0))
        right = int(dist.ppf(0.9995))
        if right - left > MAX_STEMS:
            right = left + MAX_STEMS
        xs = list(range(left, right + 1))
        ys = [float(dist.pmf(x)) for x in xs]
    else:
        left, right = float(dist.ppf(0.001)), float(dist.ppf(0.999))
        if not np.isfinite(left) or not np.isfinite(right) or right <= left:
            left, right = 0.0, 1.0
        grid = np.linspace(left, right, CURVE_POINTS)
        xs = [float(x) for x in grid]
        ys = [float(v) for v in dist.pdf(grid)]

    shaded = None
    if lo is not None and hi is not None and hi >= lo:
        # cdf differencing on both kinds; for a discrete family the lower endpoint
        # is inclusive, matching how the exam states P(a <= X <= b).
        if family.kind == "discrete":
            shaded = float(dist.cdf(hi) - dist.cdf(lo - 1))
        else:
            shaded = float(dist.cdf(hi) - dist.cdf(lo))
        shaded = max(0.0, min(1.0, shaded))

    mean, var = float(dist.mean()), float(dist.var())
    return Curve(
        key=key,
        name=family.name,
        kind=family.kind,
        params=values,
        xs=xs,
        ys=ys,
        mean=mean if np.isfinite(mean) else None,
        variance=var if np.isfinite(var) else None,
        shaded_prob=shaded,
        lo=lo,
        hi=hi,
    )


def family_for_concept(concept) -> str | None:
    """The plottable family a concept teaches, if it teaches one.

    Read from the generator `kind`, so the catalogue is keyed by the same name the
    concept graph already uses and there is no second mapping to keep in step.
    """
    spec = getattr(concept, "generator", None)
    if not spec:
        return None
    kind = spec.get("kind")
    return kind if kind in FAMILIES else None
