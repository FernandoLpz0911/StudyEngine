"""Whether a subject is on course for its exam, and how many new concepts today needs.

Every concept should be seen CONSOLIDATION_DAYS before the exam, and the remaining ones are
spread over the days left. Only `subject_pace` reads the database.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, timedelta
from math import ceil

from engine.config import CONSOLIDATION_DAYS


def coverage_deadline(
    exam: date | None, consolidation_days: int = CONSOLIDATION_DAYS
) -> date | None:
    """The day by which every concept must have been seen once. Worked out from the exam date."""
    if exam is None:
        return None
    return exam - timedelta(days=consolidation_days)


def intro_quota(unseen: int, days_to_deadline: int | None, cap: int) -> int:
    """How many new concepts today needs, up to the daily cap.

    A skipped day raises the share of the days after it. Zero without an exam date or once
    everything has been seen.
    """
    if unseen <= 0 or days_to_deadline is None:
        return 0
    if days_to_deadline <= 0:
        return min(unseen, cap)  # deadline blown: introduce as fast as the cap allows
    return min(ceil(unseen / days_to_deadline), cap)


def intro_owed(subject: str, today: date | None = None) -> int:
    """New concepts still needed today.

    Runs for every item served, so it only does three queries.
    """
    from engine import settings
    from engine.db import dao

    today = today or dao.study_today()
    deadline = coverage_deadline(dao.get_exam_date(subject))
    if deadline is None:
        return 0
    done = dao.count_new_concepts_today(today=today, subject=subject)
    # Based on the backlog at the start of the day. Using the current count would shrink the
    # target as concepts are done: 28 left over 13 days needs 3 today, but after two of them 26
    # over 13 says 2.
    backlog = dao.count_unseen_concepts(subject) + done
    owed = intro_quota(backlog, (deadline - today).days, settings.get_int("new_per_day"))
    return max(0, owed - done)


@dataclass(frozen=True)
class Pace:
    """A subject's standing against its exam date; safe to serialise."""

    subject: str
    total: int
    seen: int
    mastered: int
    unseen: int
    exam_date: str | None
    coverage_deadline: str | None
    days_to_exam: int | None
    days_to_coverage: int | None
    intro_owed_today: int
    intro_done_today: int
    coverage_on_track: bool

    def as_dict(self) -> dict:
        return asdict(self)


def subject_pace(subject: str, today: date | None = None) -> Pace:
    """Read the subject's current standing: coverage, mastery, and what today owes."""
    from engine import settings
    from engine.analytics.readiness import concept_mastery, mastery_bar
    from engine.db import dao
    from engine.scheduler import store

    today = today or dao.study_today()
    concepts = dao.get_concepts(subject)
    states = {c.id: store.get_or_create(c.id) for c in concepts}
    seen = sum(1 for c in concepts if states[c.id].reps > 0)
    mastered = sum(
        1 for c in concepts if concept_mastery(c.id) >= mastery_bar(c.id, subject)
    )
    unseen = len(concepts) - seen

    exam = dao.get_exam_date(subject)
    deadline = coverage_deadline(exam)
    days_to_exam = None if exam is None else (exam - today).days
    days_to_coverage = None if deadline is None else (deadline - today).days

    cap = settings.get_int("new_per_day")
    owed = intro_quota(unseen, days_to_coverage, cap)
    done = dao.count_new_concepts_today(subject=subject, today=today)
    # Behind means the cap is now the binding constraint: even spending the full
    # daily allowance of introductions no longer clears the backlog in time.
    on_track = unseen == 0 or (
        days_to_coverage is not None
        and days_to_coverage > 0
        and unseen <= cap * days_to_coverage
    )

    return Pace(
        subject=subject,
        total=len(concepts),
        seen=seen,
        mastered=mastered,
        unseen=unseen,
        exam_date=None if exam is None else exam.isoformat(),
        coverage_deadline=None if deadline is None else deadline.isoformat(),
        days_to_exam=days_to_exam,
        days_to_coverage=days_to_coverage,
        intro_owed_today=owed,
        intro_done_today=done,
        coverage_on_track=on_track,
    )
