# StudyEngine

[![CI](https://github.com/FernandoLpz0911/StudyEngine/actions/workflows/ci.yml/badge.svg)](https://github.com/FernandoLpz0911/StudyEngine/actions/workflows/ci.yml)

A study app for several of my courses at once. It decides what to review each day using FSRS spaced
repetition and a map of which topics depend on which, and it grades every answer itself.

![Exam P study screen: a short lesson, a worked solution, and a box for typing the answer](docs/screenshot.png)

## How it decides what comes next

1. FSRS estimates how likely you are to still remember each topic. Whether you were right, and how long
   you took, sets the next review.
2. Overdue topics are ordered by how likely you are to have forgotten them and how much they count on
   the exam.
3. A new topic opens once you have seen its prerequisites. The ones that unlock the most other topics
   go first.
4. New topics pause while your recent accuracy is low, unless the exam is close.

The code is in [`engine/scheduler/policy.py`](engine/scheduler/policy.py).

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python -m engine.cli.app        # opens http://127.0.0.1:8000 in your browser
```

The first run needs [Node](https://nodejs.org) to build the web page. Pick a subject, type your answer
(or choose a to d on a card), and the next review is scheduled for you. Progress is saved in `data/app.db`.

Besides the study page there is a dashboard with your readiness per subject, a map of every topic, and
a page for exploring probability distributions.

Exam P and Exam FM also have timed mock exams with 30 questions in the real format. The result shows your
score by topic next to the score the app expected from you.

## Subjects

- `diffeq`: MATH 220 Differential Equations
- `databases`: CS 480 Database Systems
- `proofs`: MATH 215 Introduction to Proofs
- `econ`: ECON 111 Freakonomics
- `examfm`: Exam FM (Financial Mathematics)
- `examp`: Exam P (Probability)

Most questions are generated with new numbers each time and come with a worked solution. Topics without a
formula, like proof techniques, use multiple choice cards.

## Use it in the terminal

```bash
python -m engine.cli.study --n 12               # mixed session across all subjects
python -m engine.cli.study --subject diffeq     # one subject
python -m engine.cli.dashboard                  # readiness per subject
```

## Add your own content

Edit `data/subjects/<key>/concept_graph.seed.json`. Each concept is a generator or a recall card, with
optional `prerequisites` and `exam_weight`. Your review history is kept when it reloads.

A topic you remove from the file disappears from the app, and its
old answers stay in the database.

For a new subject with generated problems, add a folder in `engine/subjects/`. `databases` is a good one to
copy.

## Development

```bash
uvicorn engine.api:app --port 8000
cd frontend && npm install && npm run dev       # http://localhost:5173
```

```bash
pytest
ruff check engine tests
cd frontend && npm test
```

There is also an optional PyTorch model that predicts which topics you would get wrong. Install
`requirements-dkt.txt` and run `python -m engine.cli.train`. The app works fine without it.

[docs/design.md](docs/design.md) explains how it works in more detail.
