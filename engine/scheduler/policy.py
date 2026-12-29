"""Next-concept selection for a subject: overdue reviews first, then new frontier."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from engine.db import dao
from engine.db.dao import Concept
from engine.scheduler import store
from engine.scheduler.availability import introduced, is_due, is_rested
from engine.scheduler.fsrs_core import retrievability
from engine.scheduler.store import CardState


@dataclass
class Selection:
    concept: Concept
    reason: str  # "review" | "new" | "drill"


def downstream_reach(concepts: list[Concept]) -> dict[str, int]:
    """How many concepts each one unlocks, directly or not.

    Many high-weight topics in Exam P sit behind low-weight ones, so ranking new concepts by
    weight alone opens them too late.
    """
    children: dict[str, list[str]] = {}
    for concept in concepts:
        for prereq in concept.prerequisites:
            children.setdefault(prereq, []).append(concept.id)

    reach: dict[str, int] = {}

    def walk(cid: str, visiting: frozenset[str]) -> set[str]:
        if cid in visiting:  # a malformed cycle must not recurse forever
            return set()
        out: set[str] = set()
        for child in children.get(cid, []):
            out.add(child)
            out |= walk(child, visiting | {cid})
        return out

    for concept in concepts:
        # A cycle would otherwise let a concept reach itself and inflate its rank.
        reach[concept.id] = len(walk(concept.id, frozenset()) - {concept.id})
    return reach


def _frontier_key(concept: Concept, reach: dict[str, int]) -> tuple[int, int]:
    return (reach.get(concept.id, 0), concept.exam_weight)


def _intro_owed(subject: str) -> int:
    """Brand-new concepts the coverage deadline still wants from today."""
    from engine.analytics import pace
    return pace.intro_owed(subject)


def _paced(subject: str) -> bool:
    """Whether new concepts in this subject follow a coverage deadline.

    Without an exam date they open whenever nothing is due.
    """
    from engine.db import dao
    return dao.get_exam_date(subject) is not None


def _rested(concept: Concept, cs: CardState) -> bool:
    """Whether this concept is strong enough to skip reviewing for now.

    Only called for cards that are due, to save the query.
    """
    from engine.analytics.readiness import concept_mastery
    from engine.config import MASTERY_TARGET_REPS, REST_MASTERY, REST_STOP_DAYS
    from engine.scheduler.store import _days_to_exam

    return is_rested(
        concept_mastery(concept.id),
        cs.reps,
        _days_to_exam(concept.subject),
        rest_mastery=REST_MASTERY,
        min_reps=MASTERY_TARGET_REPS,
        stop_days=REST_STOP_DAYS,
    )


def _running_ahead(subject: str) -> bool:
    """Whether recent accuracy justifies reaching past the deadline's pace."""
    from engine.config import AHEAD_ACCURACY, AHEAD_WINDOW
    accuracy = dao.recent_accuracy(subject, AHEAD_WINDOW)
    return accuracy is not None and accuracy >= AHEAD_ACCURACY


def _coverage_backstop(subject: str) -> bool:
    """Whether the coverage deadline is close enough to ignore the accuracy floor."""
    from engine.analytics.pace import coverage_deadline
    from engine.config import COVERAGE_BACKSTOP_DAYS

    deadline = coverage_deadline(dao.get_exam_date(subject))
    if deadline is None:
        return False
    return (deadline - dao.study_today()).days <= COVERAGE_BACKSTOP_DAYS


def _above_accuracy_floor(subject: str) -> bool:
    """Whether recent unaided accuracy is high enough to add new concepts.

    With only a few answers so far, the answer is yes.
    """
    from engine.config import ACCURACY_FLOOR, AHEAD_WINDOW
    accuracy = dao.recent_accuracy(subject, AHEAD_WINDOW)
    return accuracy is None or accuracy >= ACCURACY_FLOOR


def _may_introduce(subject: str) -> bool:
    """Whether new concepts may be introduced for this subject at all today."""
    return _above_accuracy_floor(subject) or _coverage_backstop(subject)


def prereq_repair(concept: Concept) -> Concept | None:
    """The prerequisite to re-test before the concept that was just missed.

    Returns None unless some prerequisite is weaker than that concept. Only looks one level
    down, so the session stays on topic.
    """
    from engine.analytics.readiness import concept_mastery

    if not concept.prerequisites:
        return None
    suppressed = dao.suppressed_concept_ids()
    here = concept_mastery(concept.id)
    weakest: tuple[float, Concept] | None = None
    for prereq_id in concept.prerequisites:
        if prereq_id in suppressed:
            continue
        prereq = dao.get_concept(prereq_id)
        if prereq is None or store.get_or_create(prereq_id).reps == 0:
            continue  # never introduced: the frontier's job, not the repair's
        mastery = concept_mastery(prereq_id)
        if mastery < here and (weakest is None or mastery < weakest[0]):
            weakest = (mastery, prereq)
    return None if weakest is None else weakest[1]


def _new_budget_left() -> bool:
    """Whether today's cap on new concepts still has room. Reviews are never limited."""
    from engine import settings
    return dao.count_new_concepts_today() < settings.get_int("new_per_day")


def select_next(subject: str) -> Selection | None:
    """Pick the next concept to study for `subject`, and why.

    New concepts the coverage deadline needs today come first, then overdue reviews ranked by
    urgency times exam weight, then other new concepts if the daily cap has room. New ones used
    to wait for every review to finish, which meant they were never reached.
    """
    concepts = dao.get_concepts(subject)
    states = {c.id: store.get_or_create(c.id) for c in concepts}
    suppressed = dao.suppressed_concept_ids()
    suspended = dao.suspended_concept_ids()
    introduced_map = {
        cid: introduced(cs.reps, cid in suspended) for cid, cs in states.items()
    }
    available = [
        c for c in concepts
        if c.id not in suppressed
        and all(introduced_map.get(p, False) for p in c.prerequisites)
    ]
    if not available:
        return None

    now = datetime.now(UTC)
    overdue: list[tuple[float, Concept]] = []
    frontier: list[Concept] = []

    for concept in available:
        cs = states[concept.id]
        if cs.reps == 0:
            frontier.append(concept)
        elif is_due(cs.reps, cs.due, now, suppressed=False) and not _rested(concept, cs):
            overdue.append((_urgency(cs, now) * concept.exam_weight, concept))

    def best_new() -> Concept:
        reach = downstream_reach(concepts)
        return max(frontier, key=lambda c: _frontier_key(c, reach))

    can_introduce = frontier and _new_budget_left() and _may_introduce(subject)
    if can_introduce and _intro_owed(subject) > 0:
        return Selection(best_new(), "new")
    if overdue:
        return Selection(max(overdue, key=lambda x: x[0])[1], "review")
    # With the day's work done and accuracy high, new concepts can open ahead of the deadline.
    if can_introduce and (not _paced(subject) or _running_ahead(subject)):
        return Selection(best_new(), "new")
    return None


def select_drill(subject: str) -> Selection | None:
    """The weakest concept worth an extra review.

    Used when nothing is due but the day's quota is not met yet.
    """
    from engine.analytics.projection import concept_p_exam

    suppressed = dao.suppressed_concept_ids()
    now = datetime.now(UTC)
    candidates = [
        c for c in dao.get_concepts(subject)
        if c.id not in suppressed and store.get_or_create(c.id).reps > 0
    ]
    if not candidates:
        return None

    def marks_at_stake(concept: Concept) -> float:
        """Marks gained if this concept were perfect.

        A weight-3 concept at 0.70 is worth more practice than a weight-1 at 0.50.
        """
        return concept.exam_weight * (1.0 - concept_p_exam(concept.id, now))

    # Least-drilled-today first, then most marks at stake: everything gets one
    # before anything gets two, so a long top-up spaces rather than masses.
    taken = dao.drills_today(subject)
    best = max(candidates, key=lambda c: (-taken.get(c.id, 0), marks_at_stake(c)))
    return Selection(best, "drill")


def select_global(
    subjects: list[str],
    avoid_subject: str | None = None,
    mode: str = "weak",
    p_correct: dict[str, float] | None = None,
) -> Selection | None:
    """Pick the next item across all subjects.

    "weak" takes the due review with the lowest mastery, weighted by exam weight. "confidence"
    takes the one most likely to be answered correctly, for warming up and cooling down.
    `avoid_subject` is ranked lower so subjects alternate. `p_correct` replaces the FSRS
    estimate when the trained model is in use.
    """
    from engine.analytics.readiness import concept_mastery
    from engine.config import INTERLEAVE_PENALTY

    now = datetime.now(UTC)

    def mastery_of(concept: Concept) -> float:
        if p_correct is not None:
            return p_correct.get(concept.id, 0.5)
        return concept_mastery(concept.id, now)
    reviews: list[Concept] = []
    frontier: list[Concept] = []
    all_concepts: list[Concept] = []
    may_introduce: dict[str, bool] = {}
    suppressed = dao.suppressed_concept_ids()
    suspended = dao.suspended_concept_ids()
    for subject in subjects:
        concepts = dao.get_concepts(subject)
        all_concepts.extend(concepts)
        states = {c.id: store.get_or_create(c.id) for c in concepts}
        introduced_map = {
            cid: introduced(cs.reps, cid in suspended) for cid, cs in states.items()
        }
        for concept in concepts:
            if concept.id in suppressed:
                continue
            if not all(introduced_map.get(p, False) for p in concept.prerequisites):
                continue
            cs = states[concept.id]
            if cs.reps == 0:
                # Applied per subject, so one weak subject does not stop new concepts in the
                # others.
                if may_introduce.setdefault(subject, _may_introduce(subject)):
                    frontier.append(concept)
            elif is_due(cs.reps, cs.due, now, suppressed=False):
                reviews.append(concept)

    def penalty(concept: Concept) -> float:
        return INTERLEAVE_PENALTY if concept.subject == avoid_subject else 1.0

    def best_new(pool: list[Concept]) -> Concept:
        reach = downstream_reach(all_concepts)
        return max(
            pool, key=lambda c: (reach.get(c.id, 0), c.exam_weight * penalty(c))
        )

    # A subject with an exam date owes introductions on a schedule; those come
    # before reviews, or the coverage deadline is never met.
    owed = {s for s in subjects if _intro_owed(s) > 0}
    behind = [c for c in frontier if c.subject in owed]
    if behind and _new_budget_left():
        return Selection(best_new(behind), "new")

    if reviews:
        def review_key(concept: Concept) -> float:
            mastery = mastery_of(concept)
            if mode == "confidence":
                return mastery * penalty(concept)
            return (1.0 - mastery) * concept.exam_weight * penalty(concept)

        return Selection(max(reviews, key=review_key), "review")
    unpaced = [c for c in frontier if not _paced(c.subject)]
    if unpaced and _new_budget_left():
        return Selection(best_new(unpaced), "new")
    return None


def _urgency(cs: CardState, now: datetime) -> float:
    """1 - retrievability, so the most-forgotten overdue card ranks highest."""
    if cs.stability is None or cs.stability <= 0 or cs.due is None:
        return 1.0
    elapsed = (now - cs.due).total_seconds() / 86400
    return max(0.0, 1.0 - retrievability(elapsed + cs.stability, cs.stability))
