"""Decides how much help a concept gets.

`study` shows the solution first and asks for the answer after it. `paired` shows a similar
solved problem. `solo` shows only the question. The stage is worked out from recent attempts
every time. A concept moves up when its accuracy at the current stage reaches its bar, and goes
back to `study` after repeated misses or an "I don't know".
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from engine.config import (
    ACCURACY_FLOOR,
    MAX_CONSECUTIVE_STUDY,
    PREREQ_ACCURACY_BONUS,
    PREREQ_REACH_SATURATION,
    STUCK_MIN_REPS,
    STUCK_MISSES,
    STUCK_STABILITY_DAYS,
)

STUDY = "study"
PAIRED = "paired"
SOLO = "solo"

#: Stages whose answers are the learner's own work, and so may be measured.
MEASURED_STAGES = (SOLO,)
#: Stages that advance the FSRS schedule (a study trial is teaching, not evidence).
SCHEDULED_STAGES = (SOLO, PAIRED)


@dataclass(frozen=True)
class Attempt:
    """One graded attempt on a concept, for deriving its stage. Most recent first."""

    stage: str
    correct: bool
    #: The learner declined to guess. A miss either way, but unambiguous about
    #: *why*; a wrong answer could be a slip, this could not be.
    dont_know: bool = False


def required_accuracy(
    reach: int,
    floor: float = ACCURACY_FLOOR,
    bonus: float = PREREQ_ACCURACY_BONUS,
    saturation: int = PREREQ_REACH_SATURATION,
) -> float:
    """The accuracy this concept needs. Higher when more concepts build on it."""
    if saturation <= 0:
        return min(0.99, floor + bonus)
    return min(0.99, floor + bonus * min(1.0, reach / saturation))


def _accuracy(attempts: Sequence[Attempt], stages: Sequence[str]) -> float | None:
    """Fraction correct over the attempts made at `stages`; None if there are none."""
    scoped = [a for a in attempts if a.stage in stages]
    if not scoped:
        return None
    return sum(1 for a in scoped if a.correct) / len(scoped)


def solo_accuracy(attempts: Sequence[Attempt]) -> float | None:
    """Measured accuracy: unscaffolded attempts only."""
    return _accuracy(attempts, MEASURED_STAGES)


def _trailing_misses(attempts: Sequence[Attempt]) -> int:
    """Misses in a row, counting from the latest attempt and ignoring study items."""
    misses = 0
    for attempt in attempts:
        if attempt.stage == STUDY:
            continue
        if attempt.correct:
            break
        misses += 1
    return misses


def is_stuck(
    reps: int,
    stability: float | None,
    attempts: Sequence[Attempt],
    required: float,
    misses: int = STUCK_MISSES,
    min_reps: int = STUCK_MIN_REPS,
    stability_floor: float = STUCK_STABILITY_DAYS,
) -> bool:
    """Whether the concept should go back to its worked solution.

    Either it was just missed several times in a row, or many reviews have not raised its
    stability.
    """
    if attempts and attempts[0].dont_know:
        return True
    if _trailing_misses(attempts) >= misses:
        return True
    if reps < min_reps:
        return False
    if stability is not None and stability >= stability_floor:
        return False
    accuracy = solo_accuracy(attempts)
    return accuracy is not None and accuracy < required


def graduated_from_paired(paired_accuracy: float | None, required: float) -> bool:
    """Whether accuracy at the current stage is high enough to move up."""
    return paired_accuracy is not None and paired_accuracy >= required


def _study_exhausted(attempts: Sequence[Attempt], cap: int = MAX_CONSECUTIVE_STUDY) -> bool:
    """Whether there have been too many study items in a row."""
    head = attempts[:cap]
    return len(head) == cap and all(a.stage == STUDY for a in head)


def stage_for(
    reps: int,
    stability: float | None,
    attempts: Sequence[Attempt],
    required: float,
    solo_acc: float | None = None,
    paired_acc: float | None = None,
) -> str:
    """The stage this concept needs next. `attempts` is most recent first."""
    if reps == 0 and not attempts:
        return STUDY  # a first contact is a worked example, not a test you fail

    if attempts and attempts[0].stage == STUDY:
        if attempts[0].correct or _study_exhausted(attempts):
            return PAIRED
        return STUDY

    if is_stuck(reps, stability, attempts, required):
        return STUDY

    if solo_acc is None:
        solo_acc = solo_accuracy(attempts)
    if solo_acc is not None and solo_acc >= required:
        return SOLO
    if graduated_from_paired(paired_acc, required):
        return SOLO
    return PAIRED
