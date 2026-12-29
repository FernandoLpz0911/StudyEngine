"""Which concepts can be served.

Used by the policy, the dashboard and the counts, so they all agree.
"""
from __future__ import annotations

from datetime import UTC, datetime


def introduced(reps: int, suspended: bool) -> bool:
    """Whether a concept counts as known, which unlocks the ones that depend on it.

    True after one review, or if it was suspended as already known.
    """
    return reps >= 1 or suspended


def is_rested(
    mastery: float,
    reps: int,
    days_to_exam: int | None,
    rest_mastery: float,
    min_reps: int,
    stop_days: int,
) -> bool:
    """Whether a concept is strong enough to skip reviewing for now.

    Mastery decays, so it comes back on its own. Off in the last REST_STOP_DAYS before the exam.
    """
    if days_to_exam is not None and days_to_exam <= stop_days:
        return False
    return reps >= min_reps and mastery >= rest_mastery


def is_due(reps: int, due: datetime | None, now: datetime, suppressed: bool) -> bool:
    """Whether a concept has a review waiting now. Hidden ones do not."""
    if suppressed or reps <= 0 or due is None:
        return False
    aware = due if due.tzinfo else due.replace(tzinfo=UTC)
    return aware <= now
