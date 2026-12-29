"""Timed mock exams in the format of the real ones.

The server keeps the clock and the answers, so a refresh or a closed tab loses nothing.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import numpy as np

from engine.db import dao
from engine.db.connection import get_connection
from engine.db.dao import Concept
from engine.feedback.solve import worked_solution
from engine.generation.base import Problem, asked_decimals, generate, random_seed


@dataclass(frozen=True)
class Format:
    questions: int
    minutes: int


#: From the SOA syllabi. Both have five options and no penalty for a wrong answer.
FORMATS = {"examp": Format(30, 180), "examfm": Format(30, 150)}

OPTIONS = 5

CATEGORY_NAMES = {
    "general": "General probability",
    "univariate": "Univariate random variables",
    "multivariate": "Multivariate random variables",
    "interest_theory": "Time value of money",
    "annuities": "Annuities",
    "loans": "Loans",
    "bonds": "Bonds",
    "alm": "Cash flows and asset-liability management",
}


class ExamOver(Exception):
    """The exam has ended, so its answers cannot change."""


def questions_per_category(concepts: list[Concept], total: int) -> dict[str, int]:
    """Split the questions by exam weight. Leftovers go to the largest remainders."""
    weight = Counter()
    for concept in concepts:
        weight[concept.category] += concept.exam_weight
    has_problems = {c.category for c in concepts if c.mode == "generator" and c.exam_weight}
    weight = {cat: w for cat, w in weight.items() if cat in has_problems}
    share = {cat: total * w / sum(weight.values()) for cat, w in weight.items()}
    counts = {cat: int(s) for cat, s in share.items()}
    by_remainder = sorted(share, key=lambda cat: counts[cat] - share[cat])
    for cat in by_remainder[: total - sum(counts.values())]:
        counts[cat] += 1
    return counts


def pick_questions(
    concepts: list[Concept], total: int, rng: np.random.Generator
) -> list[tuple[Concept, str]]:
    """The topic and question type of each question, in random order.

    No question type comes twice until every type in its category has been used.
    """
    picked = []
    for category, count in questions_per_category(concepts, total).items():
        types = [
            (c, ask)
            for c in concepts
            if c.category == category and c.mode == "generator" and c.exam_weight
            for ask in c.generator["params"]["ask"]
        ]
        # Share a topic's weight between its question types, or the topic with the most types
        # would come up most often.
        weights = np.array([c.exam_weight / len(c.generator["params"]["ask"]) for c, _ in types])
        while count > 0:
            size = min(count, len(types))
            chosen = rng.choice(len(types), size, replace=False, p=weights / weights.sum())
            picked += [types[i] for i in chosen]
            count -= size
    return [picked[i] for i in rng.permutation(len(picked))]


def exam_options(problem: Problem, rng: np.random.Generator) -> tuple[list[str], int]:
    """Five options from smallest to largest, like the real exam, and the index of the right one.

    Known wrong methods come first, then the generator's own options, then numbers near the
    answer. Every option is far enough from the answer that rounding cannot decide it.
    """
    key = problem.correct_answer
    asked = asked_decimals(problem.statement)
    given = [float(c) for c in problem.choices or []]
    whole = asked is None and all(float(v).is_integer() for v in [key, *given])
    decimals = 0 if whole else 3 if asked is None else asked
    if not whole and 0 < abs(key) < 0.01:
        decimals = max(decimals, 6)
    # Not a probability just because it is below 1, but then the limits do no harm.
    top = 1.0 if 0 <= key <= 1 and re.search(r"probab|P\(", problem.statement) else np.inf
    bottom = 0.0 if key >= 0 else -np.inf
    gap = max(1.0 if whole else 2 * 10.0**-decimals, 0.02 * abs(key))

    values = [key]

    def add(value: float) -> bool:
        value = round(float(value), decimals)
        fits = bottom <= value <= top and all(abs(value - v) >= gap * 0.999 for v in values)
        if fits:
            values.append(value)
        return fits

    # Decide first how many options are below the answer. Otherwise the answer is usually the
    # middle one, and a guess is right far more often than one time in five.
    room = {-1: int(rng.integers(OPTIONS)), 1: 0}
    room[1] = OPTIONS - 1 - room[-1]
    for value in [*problem.mistakes, *(given[i] for i in rng.permutation(len(given)))]:
        side = 1 if value > key else -1
        if room[side] and add(value):
            room[side] -= 1

    reach = max(abs(key), 5.0 if whole else 0.1)
    for side in (-1, 1, -1):
        for spread in range(1, 13):
            if not room[side]:
                break
            if add(key + side * reach * spread * rng.uniform(0.08, 0.2)):
                room[side] -= 1
        # There may be no room, such as below a count of 1. The other side takes the rest.
        room[-side] += room[side]
        room[side] = 0
    if len(values) < OPTIONS:
        raise ValueError(f"could not make {OPTIONS} options for {problem.kind}:{problem.ask}")
    ordered = sorted(values)
    # Whole numbers can be large, so they get separators. Nothing else needs them.
    return [f"{v:,.{decimals}f}" for v in ordered], ordered.index(key)


def start(subject: str, now: datetime | None = None) -> int:
    """Write a new exam and start its clock. Returns the exam's id."""
    from engine.analytics.projection import projected_score

    exam = FORMATS[subject]
    now = now or datetime.now(UTC)
    rng = np.random.default_rng()
    rows, seen = [], set()
    for concept, ask in pick_questions(dao.get_concepts(subject), exam.questions, rng):
        spec = concept.generator
        for _ in range(50):
            seed = random_seed()
            problem = generate(spec["kind"], ask, spec["params"], seed)
            if problem.statement not in seen:
                break
        seen.add(problem.statement)
        options, correct = exam_options(problem, rng)
        steps = problem.explain or worked_solution(spec["kind"], ask, problem.params)
        rows.append((
            concept.id, concept.category, f"{spec['kind']}:{ask}", seed,
            problem.statement, json.dumps(options), correct, json.dumps(steps),
        ))

    ends = now + timedelta(minutes=exam.minutes)
    with get_connection() as conn:
        exam_id = conn.execute(
            "INSERT INTO mock_exam (subject, started_at, ends_at, projected) VALUES (?, ?, ?, ?)",
            (subject, now.isoformat(), ends.isoformat(), projected_score(subject).score),
        ).lastrowid
        conn.executemany(
            "INSERT INTO mock_answer (exam_id, position, concept_id, category, kind, seed, "
            "question, options, correct, steps) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(exam_id, i, *row) for i, row in enumerate(rows)],
        )
    return exam_id


def _exam(exam_id: int) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM mock_exam WHERE id = ?", (exam_id,)).fetchone()
    if row is None:
        raise KeyError(exam_id)
    return dict(row)


def _answers(exam_id: int) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM mock_answer WHERE exam_id = ? ORDER BY position", (exam_id,)
        ).fetchall()
    return [
        {**dict(r), "options": json.loads(r["options"]), "steps": json.loads(r["steps"])}
        for r in rows
    ]


def seconds_left(exam: dict, now: datetime | None = None) -> int:
    now = now or datetime.now(UTC)
    return max(0, round((datetime.fromisoformat(exam["ends_at"]) - now).total_seconds()))


def save_answer(
    exam_id: int,
    position: int,
    choice: int | None,
    flagged: bool,
    seconds: int = 0,
    now: datetime | None = None,
) -> None:
    """Save the choice and the flag, and add the seconds spent since the last save."""
    now = now or datetime.now(UTC)
    if choice is not None and not 0 <= choice < OPTIONS:
        raise ValueError(f"choice must be 0 to {OPTIONS - 1}")
    exam = _exam(exam_id)
    if exam["finished_at"] or seconds_left(exam, now) == 0:
        raise ExamOver
    with get_connection() as conn:
        saved = conn.execute(
            "UPDATE mock_answer SET choice = ?, flagged = ?, seconds = seconds + ? "
            "WHERE exam_id = ? AND position = ?",
            (choice, int(flagged), max(0, seconds), exam_id, position),
        ).rowcount
    if not saved:
        raise KeyError(position)


def finish(exam_id: int, now: datetime | None = None) -> None:
    """End the exam. Topics that were missed come back in the next study session."""
    from engine.scheduler import store

    now = now or datetime.now(UTC)
    exam = _exam(exam_id)
    if exam["finished_at"]:
        return
    ended = min(now, datetime.fromisoformat(exam["ends_at"]))
    with get_connection() as conn:
        conn.execute(
            "UPDATE mock_exam SET finished_at = ? WHERE id = ?", (ended.isoformat(), exam_id)
        )
    answers = _answers(exam_id)
    if all(a["choice"] is None for a in answers):
        return
    for answer in answers:
        # A topic that was never studied starts with its lesson instead.
        if answer["choice"] != answer["correct"] and store.get_or_create(answer["concept_id"]).reps:
            dao.add_pending_retry(answer["concept_id"])


def view(exam_id: int, now: datetime | None = None) -> dict:
    """The exam as the page shows it. The answers are only included once it is over."""
    exam = _exam(exam_id)
    if not exam["finished_at"] and seconds_left(exam, now) == 0:
        finish(exam_id, now)
        exam = _exam(exam_id)
    answers = _answers(exam_id)
    shown = ("position", "question", "options", "choice", "flagged")
    if not exam["finished_at"]:
        return {
            "id": exam_id,
            "subject": exam["subject"],
            "finished": False,
            "seconds_left": seconds_left(exam, now),
            "questions": [{k: a[k] for k in shown} for a in answers],
        }

    names = {c.id: c.name for c in dao.get_concepts(exam["subject"])}
    categories: dict[str, dict] = {}
    for a in answers:
        row = categories.setdefault(
            a["category"],
            {"name": CATEGORY_NAMES.get(a["category"], a["category"]), "right": 0, "total": 0},
        )
        row["total"] += 1
        row["right"] += a["choice"] == a["correct"]
    return {
        **_summary(exam, answers),
        "finished": True,
        "categories": sorted(categories.values(), key=lambda c: c["name"]),
        "questions": [
            {k: a[k] for k in (*shown, "correct", "steps", "seconds")}
            | {"concept_name": names.get(a["concept_id"], a["concept_id"])}
            for a in answers
        ],
    }


def _summary(exam: dict, answers: list[dict]) -> dict:
    from engine.config import EXAM_PASS_MARK

    used = datetime.fromisoformat(exam["finished_at"]) - datetime.fromisoformat(exam["started_at"])
    return {
        "id": exam["id"],
        "subject": exam["subject"],
        "started_at": exam["started_at"],
        "score": sum(a["choice"] == a["correct"] for a in answers),
        "answered": sum(a["choice"] is not None for a in answers),
        "total": len(answers),
        "goal": EXAM_PASS_MARK,
        "projected": exam["projected"],
        "minutes_used": round(used.total_seconds() / 60),
    }


def open_exam(now: datetime | None = None) -> int | None:
    """The exam that is still running, if any. Exams whose time ran out are closed first."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM mock_exam WHERE finished_at IS NULL ORDER BY id DESC"
        ).fetchall()
    running = None
    for row in rows:
        if seconds_left(dict(row), now) == 0:
            finish(row["id"], now)
        else:
            running = running or row["id"]
    return running


def history() -> list[dict]:
    """Finished exams, newest first. Exams left without any answer are skipped."""
    with get_connection() as conn:
        exams = conn.execute(
            "SELECT * FROM mock_exam WHERE finished_at IS NOT NULL ORDER BY id DESC"
        ).fetchall()
    done = [_summary(dict(e), _answers(e["id"])) for e in exams]
    return [e for e in done if e["answered"]]
