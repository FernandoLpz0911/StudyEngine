"""Gives every concept across all subjects a fixed integer index."""
from __future__ import annotations


def load() -> dict[str, int]:
    """Return {concept_id: index} for all concepts, ordered by id (stable)."""
    from engine.db.dao import all_concept_ids

    return {cid: i for i, cid in enumerate(all_concept_ids())}
