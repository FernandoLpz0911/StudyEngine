"""Shared plumbing for worked derivations that show their working.

`engine/subjects/examp/moments.py` proved the shape: a table keyed by
(kind, ask), each entry returning the steps that get from a definition to the
number, with the graded key handed in so the closing line states it verbatim.
This is that mechanism with the Exam P content lifted out, so every subject can
use it without copying the machinery.

Two failures it exists to prevent, both of which shipped:

  no derivation    the formula is asserted and substituted. Correct, short, and
                   it teaches nothing — the reader cannot tell where it came from.
  no substitution  the formula is stated and the answer appears, with the
                   arithmetic in between missing entirely. Worse: the reader
                   cannot even check their own numbers against it.

A registry entry that raises falls back to whatever the legacy `solve.py` would
have produced, so a content bug degrades to the old solution rather than taking
down the question.
"""
from __future__ import annotations

from collections.abc import Callable

Steps = list[str]
Builder = Callable[[dict, float], Steps]


class DerivationTable:
    """(kind, ask) -> builder. One table for every subject.

    Keyed by generator kind, which `generation.base.register` already guarantees
    is globally unique (ADR-0011) — so one table needs no subject prefix, and
    `generate` can attach a derivation without knowing which subject it came
    from. That is what keeps this out of forty generator functions.
    """

    def __init__(self, subject: str = "all") -> None:
        self.subject = subject
        self._builders: dict[tuple[str, str], Builder] = {}

    def register(self, kind: str, *asks: str) -> Callable[[Builder], Builder]:
        """Attach one builder to one or more asks of the same generator kind.

        Several asks usually share a derivation and differ only in the final
        line — the Laplace transforms all start from the same integral — so a
        builder may serve a family rather than a single question.
        """
        def decorator(fn: Builder) -> Builder:
            for ask in asks:
                key = (kind, ask)
                if key in self._builders:
                    raise ValueError(f"{self.subject}: {kind}:{ask} registered twice")
                self._builders[key] = fn
            return fn
        return decorator

    def __contains__(self, key: object) -> bool:
        return key in self._builders

    def keys(self):
        return self._builders.keys()

    def steps(self, kind: str, ask: str, params: dict, answer: float) -> Steps:
        """Worked steps, or [] when there is no entry or the entry cannot run."""
        fn = self._builders.get((kind, ask))
        if fn is None:
            return []
        try:
            return fn(params, answer)
        except (KeyError, ZeroDivisionError, ValueError, TypeError, IndexError):
            # Never let an explanation break the question it explains.
            return []


#: The one table every subject registers into. Exam P's moment derivations
#: predate it and attach inline in their generators instead; both routes end up
#: on `Problem.explain`, which `service.build_item` prefers over the registry.
DERIVATIONS = DerivationTable()


def num(x: float, places: int = 4) -> str:
    """Trim trailing zeros so a derivation reads like arithmetic, not output."""
    s = f"{round(float(x), places):.{places}f}".rstrip("0").rstrip(".")
    return s or "0"
