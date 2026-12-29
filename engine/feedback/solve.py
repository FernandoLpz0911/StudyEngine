"""Registry mapping a generator `kind` to its worked solution steps."""
from __future__ import annotations

from collections.abc import Callable

Solver = Callable[[str, str, dict], list[str]]
_solvers: dict[str, Solver] = {}


def register_solver(kind: str) -> Callable[[Solver], Solver]:
    """Decorator registering a solver `fn(kind, ask, params) -> steps` for `kind`.

    Raises if the kind is already taken, so one subject cannot show another's solution.
    """
    def decorator(fn: Solver) -> Solver:
        existing = _solvers.get(kind)
        if existing is not None and existing is not fn:
            raise ValueError(
                f"solver kind '{kind}' is already registered by "
                f"{existing.__module__}; kinds are global, so pick a distinct name "
                f"(tried to register {fn.__module__})"
            )
        _solvers[kind] = fn
        return fn
    return decorator


def worked_solution(kind: str, ask: str, params: dict) -> list[str]:
    """Return the worked-solution steps for a problem, or [] if none is registered."""
    fn = _solvers.get(kind)
    return fn(kind, ask, params) if fn else []
