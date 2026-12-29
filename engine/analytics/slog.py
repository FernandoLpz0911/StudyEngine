"""Finds concepts that take much longer than the rest of the subject.

"Time to understand" is slow with a worked example on screen, which usually means the
explanation needs work. "Time to solve" is slow without help, which means more practice is
needed. Times are compared with the subject's own median. This is only a report.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from statistics import median

from engine.config import SLOG_MIN_SAMPLES, SLOG_MULTIPLE


@dataclass(frozen=True)
class Slog:
    """One concept's time cost against its subject's norm."""

    concept_id: str
    name: str
    #: Median seconds at the scaffolded rungs; None below the sample floor.
    understand_s: float | None
    #: Median seconds unaided; None below the sample floor.
    solve_s: float | None
    slow_to_understand: bool
    slow_to_solve: bool

    def as_dict(self) -> dict:
        return asdict(self)


def _median_or_none(values: list[float], min_samples: int) -> float | None:
    """The median, once there are enough attempts for it to mean anything."""
    return median(values) if len(values) >= min_samples else None


def flagged(
    value: float | None, norm: float | None, multiple: float = SLOG_MULTIPLE
) -> bool:
    """No flag until there is something to compare with."""
    return value is not None and norm is not None and norm > 0 and value >= norm * multiple


def subject_slogs(
    subject: str,
    multiple: float = SLOG_MULTIPLE,
    min_samples: int = SLOG_MIN_SAMPLES,
) -> list[Slog]:
    """Every concept's time cost, slowest first, with the two flags set."""
    from engine.db import dao

    times = dao.stage_times(subject)
    names = {c.id: c.name for c in dao.get_concepts(subject)}

    understand = {
        cid: m
        for cid, buckets in times.items()
        if (m := _median_or_none(buckets["understand"], min_samples)) is not None
    }
    solve = {
        cid: m
        for cid, buckets in times.items()
        if (m := _median_or_none(buckets["solve"], min_samples)) is not None
    }
    understand_norm = median(understand.values()) if understand else None
    solve_norm = median(solve.values()) if solve else None

    rows = [
        Slog(
            concept_id=cid,
            name=names.get(cid, cid),
            understand_s=None if (u := understand.get(cid)) is None else round(u),
            solve_s=None if (s := solve.get(cid)) is None else round(s),
            slow_to_understand=flagged(understand.get(cid), understand_norm, multiple),
            slow_to_solve=flagged(solve.get(cid), solve_norm, multiple),
        )
        for cid in times
    ]
    rows.sort(key=lambda r: max(r.solve_s or 0, r.understand_s or 0), reverse=True)
    return rows
