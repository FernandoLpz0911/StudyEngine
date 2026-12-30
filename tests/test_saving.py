"""An answer is saved completely or not at all, and subject files decide which topics exist."""
import json
import sqlite3
from pathlib import Path

import pytest

from engine import quests
from engine.config import SUBJECTS_DIR
from engine.db import dao
from engine.db.connection import get_connection, transaction
from engine.db.seed import load_subject
from engine.loop import StudyLoop

TABLES = ("interaction", "card_state", "pending_retry", "quest_log")


def _saved() -> list:
    with get_connection() as conn:
        return [[tuple(r) for r in conn.execute(f"SELECT * FROM {t}")] for t in TABLES]


class TestTransaction:
    def test_a_failure_halfway_leaves_nothing_behind(self, db, monkeypatch):
        loop = StudyLoop.start("examp")
        turn = loop.next()
        before = _saved()

        def fail():
            raise sqlite3.OperationalError("disk full")

        with monkeypatch.context() as broken:
            broken.setattr(quests, "settle", fail)  # runs after the log and the schedule
            with pytest.raises(sqlite3.OperationalError):
                loop.settle(turn.item_id, turn.item.correct, 5000)
        assert _saved() == before

        assert loop.settle(turn.item_id, turn.item.correct, 5000).correct
        assert _saved() != before

    def test_blocks_can_be_nested(self, db):
        with pytest.raises(ZeroDivisionError), transaction():
            with transaction():
                dao.set_setting("daily_goal", "7")
            assert dao.get_setting("daily_goal") == "7"
            _ = 1 / 0
        assert dao.get_setting("daily_goal") is None


class TestSubjectFiles:
    @pytest.fixture
    def graph(self, db, tmp_path):
        data = json.loads((Path(SUBJECTS_DIR) / "examp" / "concept_graph.seed.json").read_text())

        def load(change):
            change(data["concepts"])
            path = tmp_path / "graph.json"
            path.write_text(json.dumps(data))
            load_subject("examp", path)
            return {c.id: c for c in dao.get_concepts("examp")}

        return load

    def test_a_removed_prerequisite_is_gone(self, graph):
        concept = next(c for c in dao.get_concepts("examp") if c.prerequisites)

        def remove(concepts):
            next(c for c in concepts if c["id"] == concept.id)["prerequisites"] = []

        assert graph(remove)[concept.id].prerequisites == []

    def test_a_removed_topic_is_hidden_but_keeps_its_answers(self, graph):
        loop = StudyLoop.start("examp")
        turn = loop.next()
        loop.settle(turn.item_id, "wrong", 5000)
        gone = turn.item.concept_id
        removed = []

        def remove(concepts):
            removed.extend(c for c in concepts if c["id"] == gone)
            concepts[:] = [c for c in concepts if c["id"] != gone]
            for c in concepts:
                c["prerequisites"] = [p for p in c.get("prerequisites", []) if p != gone]

        assert gone not in graph(remove)
        assert dao.pending_retries() == []
        assert gone in dao.suppressed_concept_ids()
        assert dao.count_answered_interactions() == 1
        assert gone in graph(lambda concepts: concepts.extend(removed))
        assert gone not in dao.suppressed_concept_ids()

    def test_your_own_cards_stay(self, graph):
        card = dao.create_user_card("examp", "Q", "A", ["B"])
        assert card in graph(lambda concepts: None)
