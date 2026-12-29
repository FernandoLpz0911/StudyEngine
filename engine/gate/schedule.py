"""Decides from the exam date whether the gate should run at all."""
from __future__ import annotations

from datetime import date, datetime, timedelta


def days_until(exam: date, today: date) -> int:
    """Whole days from `today` to the exam. Negative once the exam has passed."""
    return (exam - today).days


def is_retired(exam: date | None, today: date) -> bool:
    """True once the exam is over."""
    return exam is not None and today > exam


def is_eve_suppressed(exam: date | None, now: datetime, eve_hour: int) -> bool:
    """True from `eve_hour` the night before the exam until the end of exam day."""
    if exam is None:
        return False
    eve = datetime.combine(exam - timedelta(days=1), datetime.min.time()).replace(
        hour=eve_hour
    )
    end_of_exam_day = datetime.combine(exam + timedelta(days=1), datetime.min.time())
    return eve <= now < end_of_exam_day


def suspension_reason(exam: date | None, now: datetime, eve_hour: int) -> str | None:
    """Why the gate must not fire right now, or None if it is free to fire."""
    if is_retired(exam, now.date()):
        return "retired"
    if is_eve_suppressed(exam, now, eve_hour):
        return "exam_eve"
    return None
