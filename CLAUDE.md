# CLAUDE.md — Project Context for Claude Code

> Read at session start. Keep current.

## What this is

**Multi-subject adaptive study engine**. One shared core (FSRS spaced repetition
+ prerequisite concept graph + SQLite persistence) serves several university
courses, each plugged in as **subject module** in one of two modes:

- **generator** — algorithmic problems, closed-form answers, auto-graded, deterministic worked solution. No LLM in loop.
- **recall** — objective multiple-choice items (question + correct answer + distractors), auto-graded against key.

**Grading data-based only — no self-rating.** Correctness from computed key; FSRS grade derived from correctness + response time
(`engine/grading.derive_grade`).

**The loop teaches, not just tests (ADR-0013).** Every item is served at a
teaching stage derived from the log (`engine/teaching.py`): `study` (worked
solution shown first, then reproduced), `paired` (a solved sibling problem, then
a fresh one solved unaided), `solo` (bare).

**Readiness is unaided in every factor (ADR-0014).** Accuracy (solo only,
guessing-corrected), retention (decaying from `last_solo_review`), and
rep-confidence (`solo_reps`) — all three. Filtering only the obvious one is how
guided answers once moved the projected score by 1.4 marks. **Generator problems
are always free response**; recall cards keep options because they have no
computed answer. **"I don't know"** is a first-class answer that demotes a concept
a rung on its own, and **opening the explanation on a bare item is declared**
(`interaction.aided`) behind a confirmation — it forfeits that answer's readiness
credit, XP and combo. Guided work is credited by **Ascent**
(`engine/analytics/ascent.py`), a separate number that moves when you are being
taught — one number cannot honestly say both "you worked through this" and "you
would pass on Sunday".

Sibling project `../LearningModel` = single-subject ancestor (SOA Exam P);
this generalizes its architecture to many subjects.

## Subjects

| key | course | mode |
|---|---|---|
| `diffeq` | MATH 220 Differential Equations | generator |
| `databases` | CS 480 Database Systems | generator (FD/normalization) + recall |
| `proofs` | MATH 215 Introduction to Proofs | generator (logic, number theory, sets, functions, counting, floor) + recall |
| `econ` | ECON 111 Freakonomics | generator (decision math) + recall |

**`examp` is checked against the SOA syllabus** (May 2026) and the official sample
questions, not against intuition. `tests/test_syllabus_coverage.py` holds the map
from each lettered learning outcome to the concepts answering it, and enforces it
**both ways**: every outcome needs a live concept, and every live concept needs an
outcome. Adding a topic the exam does not test now fails the suite.

Seven concepts carry `exam_weight: 0` and are suspended — chi-square and MGF are
excluded *by name* in the syllabus; lognormal, Pareto, Weibull, Chebyshev/Markov
and the multivariate Jacobian appear nowhere in it nor in 277 pages of sample
questions. The code stays (Exam FAM/STAM tests them); only the weight goes.

Multivariate is **discrete** — outcome 3(a) says so, the text references exclude
continuous multivariate distributions, and the sample set has 23 "joint probability
function" questions against zero "joint density" ones. `joint_basics` (continuous
double integrals) is retained but wired to nothing, and a test keeps it that way.

`exam_weight` totals are fitted to SOA's published topic ranges (General Probability
23-30%, Univariate 44-50%, Multivariate 23-30%) — it drives both the projected score
and drill targeting, so a split outside those ranges aims practice at the wrong third
of the paper.

Generator subjects register `generators.py` (kinds). Each generator produces its
own worked solution on `Problem.explain` (ADR-0003). Legacy `solve.py` files
(central `engine.feedback.solve` registry) still back the not-yet-migrated
subjects; `build_item` prefers `Problem.explain` and falls back to the registry.
Migrated: `databases`. Remaining on the registry: `diffeq`, `econ`, `examfm`,
`proofs`, `examp`.

## Hard constraints

- **Local-first.** Pure Python + SQLite; no cloud services, no LLM in core.
- **Answers computed, never improvised.** A generator and its worked solution
  (`Problem.explain`) share one closed-form computation in the same function, so the
  shown solution cannot diverge from the graded answer. (Unmigrated subjects still
  split this across `solve.py` — being retired per ADR-0003.)
- **Reproducibility.** Generators take explicit `seed`; seed + params logged with every interaction.
  Anything drawn from the rng that the statement depends on must land in `params`, or a
  solution rebuilt from `params` answers a different question than the one asked.
- **The day turns over at `DAY_ROLLOVER_HOUR`** (3am local), not midnight — a 1am answer
  belongs to the day before. Anything day-scoped must go through `dao.study_today()` or
  `dao.local_day()`, never `local_now().date()`.
- **Kinds are globally unique** across subjects — `register`/`register_solver` raise on a
  duplicate. Two subjects once shared `combinatorics` and one silently served the other's
  problems (ADR-0011). Prefix anything generic: `proofs_combinatorics`.
- **Bare statements.** A question says what is given and what to find, never how — no method
  names, no restated closed forms, no derivable intermediates (ADR-0010). A worked
  example attached by the teaching stage is shown *beside* the statement, never folded
  into it — the question itself stays bare.
- **Never widen a readiness read to scaffolded evidence.** `get_concept_accuracy`,
  `recent_accuracy`, `unaided_retention` and `solo_reps` all filter on stage on purpose
  (ADR-0014). Dropping a filter to "get more data" silently inflates readiness — and
  the failure mode is that you fix the obvious factor and leave another one open, which
  is exactly what happened the first time. If you add a factor to `p_skill` or
  `mastery_score`, it must be unaided too.
- **Readiness reads go through `dao.MEASURED`** (`stage='solo' AND aided=0`), never a
  hand-rolled `stage = 'solo'`. The failure mode is a read that filters one condition
  and forgets the other.
- **A distribution plot never appears beside an unanswered bare question.** The
  served item names its *family* (the concept name already does); the problem's
  own parameters ship only in the answer response, and a shaded region would hand
  over the answer outright (ADR-0010). Plots live in the explanation panel (so at
  `solo` they cost, like any other use of it), in the post-answer feedback, and in
  the penalty-free Distributions explorer.
- **A worked solution derives, it does not assert.** `E[X] = 1/λ = 0.3521` is
  correct, short, and teaches nothing — and nothing failed when it shipped, which
  is why this is a written rule rather than only a test. Every solution owes two
  things: where the formula comes from, and the arithmetic between the formula and
  the answer. `tests/test_solution_depth.py` enforces the mechanical half across
  every subject (≥3 steps, ends on the graded key); the explanatory half is a
  judgement, and an early keyword-based check for it flagged a correct Euclid
  walkthrough as unexplained, so it was removed rather than weakened.
- **Derivations live beside their subject** — `subjects/<key>/derivations.py`,
  registered into `feedback/derive.DERIVATIONS` and attached centrally by
  `generation.base.generate` when a generator did not build its own. A generator
  that *does* build its own always wins (ADR-0003). Exam P's moment derivations
  (`subjects/examp/moments.py`) predate the shared table and attach inline; both
  routes end up on `Problem.explain`.
- **`choices_n` is load-bearing, not metadata.** It is what the guessing correction
  reads. Logging 0 for an item that offered options declares a guess to be knowledge.

## Layout

```
engine/
  config.py             runtime config (env-overridable defaults)
  settings.py           user-adjustable settings (SQLite `setting` table over config defaults)
  db/                   connection (closing ctx-manager), schema.sql, dao, seed
  scheduler/            fsrs_core (pure), store (py-fsrs), policy (next concept),
                        optimize (personal FSRS weight fit: engine.cli.fsrs_fit)
  generation/base.py    Problem (carries explain) + @register registry + make_mc_choices
  feedback/solve.py     legacy worked-solution registry (retiring, ADR-0003)
  feedback/derive.py    shared derivation table; generate() attaches what it holds
  subjects/             registry (SUBJECTS) + per-subject generators
    databases/          generators.py (explain inline)  ← template for generator subjects
    diffeq/             generators.py, solve.py         ← legacy split (unmigrated)
  recall/cards.py       flashcard model for recall subjects
  analytics/            readiness (mastery), pace (coverage deadline + intro quota)
  grading.py            numeric/string answer grading
  teaching.py           teaching ladder: stage per concept + the reach-scaled bar (pure)
  analytics/ascent.py   how far a concept has climbed the ladder (guided work counts)
  analytics/slog.py     concepts costing disproportionate time (diagnostic only)
  distributions.py      plottable shapes (scipy), keyed by generator kind
  gate/                 study gate: quota + schedule (pure), keys + window (desktop)
  cli/study.py          interactive study loop (python -m engine.cli.study)
  cli/gate.py           study gate (python -m engine.cli.gate --status/--run/--install)
data/subjects/<key>/concept_graph.seed.json   concept graph + content per subject
tests/                  answer-key correctness, FSRS, policy, seed, recall
```

## Study gate

Blocks the whole X11 desktop until the day's quota of **correct** answers in
`GATE_SUBJECT` is paid, then stays out of the way for the rest of the local day.
Quota is the `daily_goal` number read against correct answers — the goal ring
still counts answers settled, so the two legitimately disagree (ADR-0005).
Quota supply is topped up by **drills** (extra reps of the weakest concepts) once
scheduled work runs out, or a perfect day strands the learner short of quota with
nothing left to answer; a correct drill leaves FSRS alone, a missed one
reschedules (ADR-0008).

## Exam pacing

A subject with an `exam_date.<key>` setting is paced toward it. Introductions are
driven by a **coverage deadline** (`exam_date - CONSOLIDATION_DAYS`) rather than by
what reviews leave over — reviews used to preempt the frontier unconditionally,
which froze coverage at 16/44 concepts (ADR-0007).

A concept far above the bar is **rested** — skipped for review, freeing the day for
what decides the exam. No stored flag: mastery decays, so it returns by itself
(`availability.is_rested`, off inside `REST_STOP_DAYS` of the sitting). And when
recent accuracy clears `AHEAD_ACCURACY`, the deadline stops capping introductions
so the rest of the syllabus can be met early.

Frontier order is downstream reach, then exam weight. The **exam taper** ramps desired retention
0.90 → 0.96 over the final month and clamps every interval to the day before the
sitting (ADR-0009). `engine/analytics/pace.py` holds the arithmetic; the gate
carries the readout.

**Readiness is a projected exam score**, not a count of mastered concepts
(`engine/analytics/projection.py`, ADR-0012): `p_skill = accuracy × retention`, then
a 1-in-5 guessing floor, weighted by `exam_weight` over `EXAM_QUESTIONS` and read
against `EXAM_PASS_MARK`. Unseen concepts still score the floor — which is why
trimming the syllabus *loses* marks. Drills target `exam_weight × (1 − p_exam)`.
`exam_weight` is therefore load-bearing, not decorative.

Calibration assumes a **harder** exam than expected (ADR-0010): free response
always — the real sitting is 5-option MC, so typing is strictly harder than the
exam — confidence saturating at 6 unaided reps, mastery threshold 0.85. Daily volume is an
*output*, not a lever — a correct-denominated quota already turns low accuracy
into more questions on its own (simulated: 20 correct cost 41 questions a day at
flat accuracy vs 24 when it improves).

The bar is **not flat across concepts** (ADR-0013). Required accuracy scales with
downstream reach — `ACCURACY_FLOOR` 0.80 for a leaf up to 0.92 for a gateway —
because a shaky prerequisite costs its dependents' marks as well as its own. The
same ramp raises the mastery threshold (`readiness.mastery_bar`) and drives stage
promotion. Introductions stop below the floor, *except* inside
`COVERAGE_BACKSTOP_DAYS` of the coverage deadline, since coverage alone cannot be
repaired late.

Runs as the user with no root: `Gtk.WindowType.POPUP` (override-redirect) +
`Gdk.Seat.grab`, with GNOME's compositor shortcuts snapshotted to disk and
cleared while it is up. Ctrl+Alt+F2 and SSH stay open on purpose, and every
failure path releases the desktop rather than blocking on a bug (ADR-0004).

- Needs the system GTK bindings — `python3-gi`, `gir1.2-webkit2-4.1` from apt.
  PyGObject is not pip-installable into a venv, so `gate/window.py` locates the
  distro copy and appends it to `sys.path` (append, never prepend — venv packages
  keep priority). No symlink to maintain; survives a venv rebuild.
  `engine/gate/{quota,schedule}.py` import none of it, so the whole decision is
  tested headlessly in `tests/test_gate.py`.
- X11 only — a Wayland session has no gate, which makes the login screen's
  session picker the one real bypass. `WaylandEnable=false` under `[daemon]` in
  `/etc/gdm3/custom.conf` closes it; `--status` warns when it is not set.
- `--dev` for a windowed no-grab run; Xephyr (`DISPLAY=:2`) contains grab
  testing; `--max-seconds` self-releases. Never debug grabs on a live session.
- `--repair` restores keybindings after an unclean death; a stale snapshot on
  disk is also replayed automatically by the next run.

## Conventions

- Type hints everywhere; `ruff` (line-length 100) clean; `pytest` green.
- **Tests first for math:** new generator needs answer-key test that
  independently recomputes answer across many seeds (see `tests/test_diffeq.py`).
- Pure functions for math (FSRS curve, generator answers) — unit-testable.
- No section-divider comments; prefer self-documenting names. Comments for
  *why* only (derivations, non-obvious choices).

## Adding a subject

- recall: add `data/subjects/<key>/concept_graph.seed.json` with `card` nodes
  (`question`, `answer`, `distractors`), register in
  `engine/subjects/__init__.py` SUBJECTS.
- generator: also add `engine/subjects/<key>/generators.py` (`@register("kind")`),
  each generator building its worked steps on `Problem.explain` from the same
  computation as the answer; import in `engine/subjects/__init__.py`, point concepts
  at kinds. Mirror `engine/subjects/databases/`. (No `solve.py` — that is the legacy
  path, ADR-0003.)