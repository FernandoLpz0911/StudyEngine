"""Table of derivations for worked solutions, keyed by (kind, ask).

Each entry returns the steps from a definition to the number, including the arithmetic. If one
raises an error, the solution from `solve.py` is used instead.
"""
from __future__ import annotations

from collections.abc import Callable

Steps = list[str]
Builder = Callable[[dict, float], Steps]


class DerivationTable:
    """(kind, ask) -> builder, for every subject.

    Kinds are unique, so no subject prefix is needed.
    """

    def __init__(self, subject: str = "all") -> None:
        self.subject = subject
        self._builders: dict[tuple[str, str], Builder] = {}

    def register(self, kind: str, *asks: str) -> Callable[[Builder], Builder]:
        """Register one builder for one or more asks of the same generator kind."""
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


#: The table every subject registers into. Exam P's moment derivations are attached in their
#: generators instead.
DERIVATIONS = DerivationTable()


def num(x: float, places: int = 4) -> str:
    """Trim trailing zeros so a derivation reads like arithmetic, not output."""
    s = f"{round(float(x), places):.{places}f}".rstrip("0").rstrip(".")
    return s or "0"
