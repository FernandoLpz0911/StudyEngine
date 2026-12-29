"""How far a concept has climbed the teaching stages.

Guided work moves this number, while the projected score only counts unaided answers. A
concept's value is (stage + progress within the stage) / 3, where progress is its accuracy
against the bar it has to reach. It is only shown on the dashboard and does not affect
scheduling.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from engine.teaching import PAIRED, SOLO, STUDY

#: The stages in order. The position in this list is the number of stages already passed.
RUNGS = (STUDY, PAIRED, SOLO)


def rung_progress(accuracy: float | None, required: float) -> float:
    """Progress through the current stage, from 0 to 1. No answers yet counts as no progress."""
    if accuracy is None or required <= 0:
        return 0.0
    return max(0.0, min(1.0, accuracy / required))


def concept_ascent(stage: str, accuracy: float | None, required: float) -> float:
    """One concept's position on the ladder, from 0 to 1.

    A concept at `solo` that meets its bar reads 1.0. One that dropped back to `study` reads
    near 0.
    """
    try:
        index = RUNGS.index(stage)
    except ValueError:
        index = 0
    return min(1.0, (index + rung_progress(accuracy, required)) / len(RUNGS))


@dataclass(frozen=True)
class ConceptAscent:
    """One concept's climb, with the parts it was computed from."""

    concept_id: str
    name: str
    stage: str
    ascent: float
    accuracy: float | None
    required: float

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class SubjectAscent:
    """A subject's climb: the exam-weighted mean over its concepts."""

    subject: str
    ascent: float
    at_study: int
    at_paired: int
    at_solo: int
    concepts: list[ConceptAscent]

    def as_dict(self) -> dict:
        return {
            "subject": self.subject,
            "ascent": self.ascent,
            "at_study": self.at_study,
            "at_paired": self.at_paired,
            "at_solo": self.at_solo,
            "concepts": [c.as_dict() for c in self.concepts],
        }


def subject_ascent(subject: str) -> SubjectAscent:
    """Every concept's climb, plus an average weighted by exam weight.

    Concepts not started yet count as zero.
    """
    from engine.config import MASTERY_ACCURACY_WINDOW, PAIRED_PROMOTE_WINDOW
    from engine.db import dao
    from engine.service import concept_reach, stage_for_concept
    from engine.teaching import required_accuracy

    concepts = dao.get_concepts(subject)
    reach = concept_reach(subject)
    rows: list[ConceptAscent] = []
    weighted = 0.0
    total_weight = sum(c.exam_weight for c in concepts) or 1

    for concept in concepts:
        stage = stage_for_concept(concept, reach=reach.get(concept.id, 0))
        required = required_accuracy(reach.get(concept.id, 0))
        if stage == SOLO:
            accuracy = dao.get_concept_accuracy(concept.id, MASTERY_ACCURACY_WINDOW)
        elif stage == PAIRED:
            accuracy = dao.stage_accuracy(concept.id, PAIRED, PAIRED_PROMOTE_WINDOW)
        else:
            accuracy = dao.stage_accuracy(concept.id, STUDY, PAIRED_PROMOTE_WINDOW)
        value = concept_ascent(stage, accuracy, required)
        rows.append(
            ConceptAscent(
                concept_id=concept.id,
                name=concept.name,
                stage=stage,
                ascent=round(value, 3),
                accuracy=None if accuracy is None else round(accuracy, 3),
                required=round(required, 3),
            )
        )
        weighted += value * concept.exam_weight

    return SubjectAscent(
        subject=subject,
        ascent=round(weighted / total_weight, 3),
        at_study=sum(1 for r in rows if r.stage == STUDY),
        at_paired=sum(1 for r in rows if r.stage == PAIRED),
        at_solo=sum(1 for r in rows if r.stage == SOLO),
        concepts=rows,
    )
