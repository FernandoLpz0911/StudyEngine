"""Settings the user can change, saved in SQLite. Defaults come from engine.config."""
from __future__ import annotations

from engine import config
from engine.db import dao

# key -> (default from config, type caster, human description, (min, max))
USER_SETTINGS: dict[str, tuple[object, type, str, tuple[float, float]]] = {
    "daily_goal": (
        config.DAILY_GOAL, int,
        "Items answered per day to fill the goal ring", (1, 500),
    ),
    "new_per_day": (
        config.NEW_PER_DAY, int,
        "Max brand-new concepts introduced per day (0 = reviews only)", (0, 100),
    ),
    # No typed-answer threshold: generator problems are always free response
    #, so there is no lever here to expose.
    "accuracy_floor": (
        config.ACCURACY_FLOOR, float,
        "Unaided accuracy required before new concepts are introduced", (0.0, 1.0),
    ),
}


def _in_range(value: float, bounds: tuple[float, float]) -> bool:
    lo, hi = bounds
    return lo <= value <= hi


def get_int(key: str) -> int:
    return int(_get(key))


def get_float(key: str) -> float:
    return float(_get(key))


def _get(key: str) -> object:
    """The saved value if it is valid, otherwise the default."""
    default, caster, _, bounds = USER_SETTINGS[key]
    raw = dao.get_setting(key)
    if raw is None:
        return default
    try:
        cast = caster(raw)
    except ValueError:
        return default
    return cast if _in_range(cast, bounds) else default


def set_value(key: str, value: object) -> None:
    """Check the type and range, then save. Raises on unknown keys or bad values."""
    if key not in USER_SETTINGS:
        raise KeyError(f"unknown setting '{key}'")
    _, caster, _, bounds = USER_SETTINGS[key]
    cast = caster(value)
    if not _in_range(cast, bounds):
        raise ValueError(
            f"'{key}' must be between {bounds[0]} and {bounds[1]}, got {cast}"
        )
    dao.set_setting(key, str(cast))


def all_settings() -> list[dict]:
    """Every user setting with its current (possibly overridden) value."""
    return [
        {
            "key": key,
            "value": _get(key),
            "default": default,
            "description": desc,
        }
        for key, (default, _, desc, _) in USER_SETTINGS.items()
    ]
