# StudyEngine

[![CI](https://github.com/FernandoLpz0911/StudyEngine/actions/workflows/ci.yml/badge.svg)](https://github.com/FernandoLpz0911/StudyEngine/actions/workflows/ci.yml)

Adaptive study tool for several university courses at once. One engine — **FSRS
spaced repetition** + a **prerequisite concept graph** — decides what you should
review next, every day, across all your subjects. Everything is auto-graded from a
computed key; there is no self-rating.

![Exam P study screen: a short lesson, a worked solution, and a box for typing the answer](docs/screenshot.png)

## How it decides what comes next

1. **When a concept is due.** FSRS estimates how likely you are to still remember each
   concept. Whether you were right and how long you took set the next review date.
2. **Which review comes first.** Overdue concepts are ranked by how likely you are to have
   forgotten them, times how much they count on the exam.
3. **When something new opens.** A concept unlocks once its prerequisites have been seen.
   Among unlocked ones, those that unlock the most later concepts go first, because
   ranking by exam weight alone left whole topics stuck behind low-weight basics.
4. **When to hold back.** New concepts stop while recent accuracy is low, so a struggling
   learner is not handed more to forget. Close to an exam the coverage deadline overrides
   this, since a topic never seen cannot be recovered later.

The code is in [`engine/scheduler/policy.py`](engine/scheduler/policy.py). The reasons behind
each rule are in the [decision records](docs/adr/).

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python -m engine.cli.app        # → opens http://127.0.0.1:8000 in your browser
```

`requirements.txt` is all you need — the engine runs fully on FSRS alone. That one
command builds the app (first run needs [Node](https://nodejs.org)), serves it, and
opens it. Pick a subject, answer by typing a value or choosing `a`–`d`, and it schedules your next review for you. Progress is saved in
`data/app.db`, so you can close it and pick up where you left off.

Three tabs:

- **Study** — the session. Answer items; get the worked solution or correct answer
  every time. Fast + correct is treated as easier and pushed further out; wrong
  comes back sooner.
- **Dashboard** — readiness per subject and per concept.
- **Knowledge Map** — every concept as a glyph that brightens `░▒▓█` as you master it.

## What you can study

| Key | Course | Type |
|---|---|---|
| `diffeq` | MATH 220 Differential Equations | computational problems |
| `databases` | CS 480 Database Systems | problems + concept cards |
| `proofs` | MATH 215 Intro to Advanced Math | problems + concept cards |
| `econ` | ECON 111 Freakonomics | problems + concept cards |
| `examfm` | Exam FM (Financial Mathematics) | problems + concept cards |
| `examp` | Exam P (Probability) | computational problems |

Two kinds of items. **Problems** are generated algorithmically with closed-form
answers and a deterministic worked solution — no LLM. **Concept cards** are
multiple-choice for topics that have no formula (proof techniques, ACID, economic
intuitions).

## Prefer the terminal?

The CLI *is* the engine — the app is a thin layer over it.

```bash
python -m engine.cli.study --n 12               # mixed session across all subjects
python -m engine.cli.study --subject diffeq     # cram one subject before an exam
python -m engine.cli.dashboard                  # readiness per subject
python -m engine.cli.dashboard --map            # knowledge map
```

## Add your own content

Edit a subject's seed file at `data/subjects/<key>/concept_graph.seed.json`. A
concept is either a generator or a recall card, with optional `prerequisites` and
`exam_weight`. Re-running re-seeds concepts without wiping your review history.

For a new **generator** subject, write generators in `engine/subjects/<key>/`
(register with `@register("kind")`) and point concepts at them —
`engine/subjects/diffeq/` is the template.

## Going further

- **Neural knowledge tracing (optional).** The engine runs fine on FSRS alone. To
  add the DKT model that sharpens weak-concept selection:
  ```bash
  pip install -r requirements-dkt.txt --extra-index-url https://download.pytorch.org/whl/cpu
  python -m engine.cli.train
  ```
- **Dev mode** with hot reload (two terminals):
  ```bash
  uvicorn engine.api:app --port 8000
  cd frontend && npm install && npm run dev      # → http://localhost:5173
  ```
  API is served under `/api/*`: `/api/subjects`, `/api/session`,
  `/api/session/{id}/next`, `/api/answer`, `/api/mnemonic`, `/api/stats`,
  `/api/me`, `/api/progress`, `/api/progress/{subject}`.
- **Tests.**
  ```bash
  pytest
  ruff check engine tests
  ```
- **Design & roadmap** — `docs/ROADMAP.md`, `docs/ARCHITECTURE.md`.
