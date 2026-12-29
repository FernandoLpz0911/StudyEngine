"""Readiness numbers for the dashboard.

A concept's mastery combines recent accuracy, how likely it is to be remembered now, and how
many times it has been answered. A subject's readiness is the average weighted by exam weight.
"""
from __future__ import annotations

from datetime import UTC, datetime

from engine.config import (
    ENDOWED_BASELINE,
    MASTERY_ACCURACY_WINDOW,
    MASTERY_TARGET_REPS,
    MASTERY_THRESHOLD,
)
from engine.db import dao
from engine.scheduler import store
from engine.scheduler.availability import introduced, is_due
from engine.scheduler.fsrs_core import retrievability
from engine.scheduler.store import CardState


def mastery_score(
    reps: int,
    accuracy: float | None,
    retention: float,
    target_reps: int = MASTERY_TARGET_REPS,
) -> float:
    """Combine measured accuracy, FSRS retention, and rep-confidence into [0, 1]."""
    if reps <= 0 or accuracy is None:
        return 0.0
    confidence = min(1.0, reps / target_reps)
    return max(0.0, min(1.0, accuracy * retention * confidence))


def _retention_now(cs: CardState, now: datetime, since: datetime | None = None) -> float:
    """Current recall probability from FSRS, or 0.5 before stability is known.

    `since` changes the date the decay starts from. Readiness uses the last unaided answer.
    """
    if cs.stability and (origin := (since or cs.last_review)):
        if origin.tzinfo is None:
            origin = origin.replace(tzinfo=UTC)
        elapsed = max(0.0, (now - origin).total_seconds() / 86400)
        return retrievability(elapsed, cs.stability)
    return 0.5


def unaided_retention(concept_id: str, cs: CardState, now: datetime) -> float:
    """Recall probability since the last unaided answer, or zero if there has not been one."""
    last_solo = dao.last_solo_review(concept_id)
    if last_solo is None:
        return 0.0
    return _retention_now(cs, now, since=last_solo)


def concept_mastery(concept_id: str, now: datetime | None = None) -> float:
    """Accuracy, retention and number of reviews combined, using only unaided answers."""
    now = now or datetime.now(UTC)
    cs = store.get_or_create(concept_id)
    accuracy = dao.get_concept_accuracy(concept_id, window=MASTERY_ACCURACY_WINDOW)
    return mastery_score(
        dao.solo_reps(concept_id), accuracy, unaided_retention(concept_id, cs, now)
    )


def mastery_bar(concept_id: str, subject: str) -> float:
    """The mastery a concept needs to count as mastered.

    Higher for concepts that others build on.
    """
    from engine.service import concept_reach
    from engine.teaching import required_accuracy

    reach = concept_reach(subject).get(concept_id, 0)
    return max(MASTERY_THRESHOLD, required_accuracy(reach))


def subject_readiness(subject: str) -> dict:
    """Per-concept mastery plus the exam-weighted readiness for one subject."""
    concepts = dao.get_concepts(subject)
    now = datetime.now(UTC)
    suppressed = dao.suppressed_concept_ids()

    rows = []
    weight_sum = 0.0
    weighted_mastery = 0.0
    for concept in concepts:
        cs = store.get_or_create(concept.id)
        mastery = concept_mastery(concept.id, now)
        # Endowed progress: the displayed value never drops below the baseline,
        # so the map glows faintly from the start rather than reading 0%.
        displayed = max(mastery, ENDOWED_BASELINE)
        due = is_due(cs.reps, cs.due, now, concept.id in suppressed)
        rows.append({
            "id": concept.id,
            "name": concept.name,
            "mode": concept.mode,
            "mastery": round(mastery, 3),
            "displayed": round(displayed, 3),
            "reps": cs.reps,
            "due": due,
        })
        weight_sum += concept.exam_weight
        weighted_mastery += concept.exam_weight * displayed

    readiness = weighted_mastery / weight_sum if weight_sum else 0.0
    stats = dao.subject_stats(subject)
    seen = sum(1 for r in rows if r["reps"] > 0)
    # A suspended concept that was never studied will not be served, so it should not add to the
    # daily pace.
    suspended = dao.suspended_concept_ids()
    coverable_unseen = sum(
        1 for c, r in zip(concepts, rows, strict=True)
        if not introduced(r["reps"], c.id in suspended)
    )
    return {
        "subject": subject,
        "domain": concepts[0].domain if concepts else None,
        "readiness": round(readiness, 3),
        "n_concepts": len(concepts),
        "seen": seen,
        "mastered": sum(
            1 for r in rows if r["mastery"] >= mastery_bar(r["id"], subject)
        ),
        "due": sum(1 for r in rows if r["due"]),
        "answered": stats["answered"],
        "accuracy": stats["accuracy"],
        **_exam_countdown(subject, coverable_unseen),
        "concepts": rows,
    }


def _exam_countdown(subject: str, unseen: int) -> dict:
    """Days to the exam and how many new concepts per day that means."""
    exam = dao.get_exam_date(subject)
    if exam is None:
        return {"exam_date": None, "days_left": None, "pace_new_per_day": None}
    # Same local-day boundary as streaks/goals, so the countdown flips at the
    # learner's midnight rather than UTC's.
    days_left = (exam - dao._local_today()).days
    pace = None
    if days_left > 0 and unseen > 0:
        pace = round(unseen / days_left, 1)
    return {
        "exam_date": exam.isoformat(),
        "days_left": days_left,
        "pace_new_per_day": pace,
    }


def overall_progress(subjects: list[str]) -> dict:
    """Readiness summary for every subject plus a combined, concept-weighted figure."""
    per_subject = [subject_readiness(s) for s in subjects]
    total_concepts = sum(s["n_concepts"] for s in per_subject)
    combined = (
        sum(s["readiness"] * s["n_concepts"] for s in per_subject) / total_concepts
        if total_concepts
        else 0.0
    )
    return {"combined_readiness": round(combined, 3), "subjects": per_subject}
