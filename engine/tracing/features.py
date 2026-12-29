"""Time features added to the one-hot input at each step."""
from __future__ import annotations

import math

N_DKT_FEATURES = 2
_LAG_SCALE = 6.0        # ≈ log1p(400 days)
_ATTEMPTS_SCALE = 5.0   # ≈ log1p(150 attempts)


def step_features(lag_days: float, prior_attempts: int) -> list[float]:
    """Temporal feature vector for a single step (see module docstring)."""
    lag = math.log1p(max(0.0, lag_days)) / _LAG_SCALE
    attempts = math.log1p(max(0, prior_attempts)) / _ATTEMPTS_SCALE
    return [lag, attempts]


def encode_features(steps: list[tuple[int, float]]) -> list[list[float]]:
    """Time features for a sequence of (concept_idx, time_days)."""
    last_seen: dict[int, float] = {}
    attempts: dict[int, int] = {}
    out: list[list[float]] = []
    for concept_idx, t in steps:
        previous = last_seen.get(concept_idx)
        lag_days = 0.0 if previous is None else t - previous
        out.append(step_features(lag_days, attempts.get(concept_idx, 0)))
        last_seen[concept_idx] = t
        attempts[concept_idx] = attempts.get(concept_idx, 0) + 1
    return out
