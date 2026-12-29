"""The score the learner would get if they took the exam today.

For each concept, the chance of solving a question is accuracy times retention, both from
unaided answers. A blind guess on five options is right one time in five, so that is the lowest
chance any concept gets. The total is weighted by exam weight. Only `projected_score` reads the
database.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from engine.config import (
    EXAM_GUESS_P,
    EXAM_PASS_MARK,
    EXAM_QUESTIONS,
    EXAM_TARGET_MARGIN,
)


def p_skill(accuracy: float | None, retention: float) -> float:
    """Probability of solving a question on this concept unaided. Never answered counts as zero."""
    if accuracy is None:
        return 0.0
    return max(0.0, min(1.0, accuracy * retention))


def p_exam(skill: float, guess: float = EXAM_GUESS_P) -> float:
    """Probability of marking the right choice, by skill or by guessing."""
    skill = max(0.0, min(1.0, skill))
    return skill + (1.0 - skill) * guess


def concept_p_exam(concept_id: str, now=None) -> float:
    """One concept's chance of being marked right. Also used to choose what to drill."""
    from datetime import UTC, datetime

    from engine.analytics.readiness import unaided_retention
    from engine.config import MASTERY_ACCURACY_WINDOW
    from engine.db import dao
    from engine.scheduler import store

    now = now or datetime.now(UTC)
    state = store.get_or_create(concept_id)
    if state.reps == 0:
        return p_exam(0.0)
    accuracy = dao.get_concept_accuracy(concept_id, window=MASTERY_ACCURACY_WINDOW)
    # Both numbers only use unaided answers. Retention decays from the last solo answer.
    return p_exam(p_skill(accuracy, unaided_retention(concept_id, state, now)))


@dataclass(frozen=True)
class Projection:
    """The score the learner would be expected to earn today."""

    subject: str
    score: float
    questions: int
    pass_mark: int
    target: int
    margin: float
    passing: bool
    ready: bool
    weakest: list[tuple[str, float]]

    def as_dict(self) -> dict:
        return asdict(self)


def projected_score(subject: str) -> Projection:
    """Expected raw score from each concept's accuracy and retention.

    Concepts not studied yet count at the guessing chance, since the exam asks about them too.
    """
    from datetime import UTC, datetime

    from engine.db import dao

    now = datetime.now(UTC)
    concepts = dao.get_concepts(subject)
    total_weight = sum(c.exam_weight for c in concepts) or 1

    score = 0.0
    per_concept: list[tuple[str, float]] = []
    for concept in concepts:
        marked = concept_p_exam(concept.id, now)
        # A concept's share of the paper is its share of the exam weight.
        score += marked * EXAM_QUESTIONS * concept.exam_weight / total_weight
        per_concept.append((concept.name, marked))

    per_concept.sort(key=lambda row: row[1])
    target = EXAM_PASS_MARK + EXAM_TARGET_MARGIN
    return Projection(
        subject=subject,
        score=round(score, 1),
        questions=EXAM_QUESTIONS,
        pass_mark=EXAM_PASS_MARK,
        target=target,
        margin=round(score - EXAM_PASS_MARK, 1),
        passing=score >= EXAM_PASS_MARK,
        ready=score >= target,
        weakest=[(name, round(p, 2)) for name, p in per_concept[:5]],
    )
