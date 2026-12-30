"""Only answers given without help earn XP and records, and only the app's own page may write."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from engine import api
from engine.db import dao

SUBJECT = "examp"


@pytest.fixture
def answer(db):
    concept = dao.get_concepts(SUBJECT)[0].id
    session = dao.create_session(SUBJECT)

    def log(correct=True, elapsed_ms=9000, stage="solo", aided=False):
        item = dao.log_shown(session, concept, SUBJECT, kind="test", stage=stage)
        dao.log_answered(
            item, "1", is_correct=correct, grade=3 if correct else 1,
            elapsed_ms=elapsed_ms, aided=aided,
        )

    return log


def test_helped_answers_earn_no_lifetime_xp(answer):
    answer()
    before = dao.total_xp()
    assert before > 0
    answer(aided=True)
    assert dao.total_xp() == before


@pytest.mark.parametrize("helped", [{"aided": True}, {"stage": "study"}, {"stage": "paired"}])
def test_helped_answers_set_no_speed_or_run_record(answer, helped):
    answer()
    answer(elapsed_ms=1500, **helped)
    for bests in (dao.record_baselines(), dao.personal_bests()):
        assert (bests["fastest_ms"], bests["longest_run"]) == (9000, 1)


def test_quests_do_not_count_helped_answers_as_correct(answer):
    answer()
    answer(aided=True)
    assert [r["is_correct"] for r in dao.today_interactions()] == [1, 0]


def test_study_trials_stay_out_of_the_fsrs_fit(answer):
    answer()
    answer(stage="study")
    assert len(dao.graded_reviews()) == 1


@pytest.mark.parametrize(
    ("headers", "allowed"),
    [
        ({}, True),
        ({"host": "127.0.0.1:8000", "origin": "http://127.0.0.1:8000"}, True),
        ({"host": "localhost:5173", "origin": "http://localhost:5173"}, True),
        ({"host": "127.0.0.1:8000", "origin": "https://example.com"}, False),
        ({"host": "127.0.0.1:8000", "origin": "http://127.0.0.1:3000"}, False),
        ({"host": "example.com:8000", "origin": "http://example.com:8000"}, False),
        ({"host": "127.0.0.1:8000", "origin": "null"}, False),
        ({"host": "127.0.0.1:8000", "sec-fetch-site": "cross-site"}, False),
    ],
)
def test_other_websites_cannot_use_the_app(db, headers, allowed):
    client = TestClient(api.app)
    started = client.post("/api/session", json={"scope": "global"}, headers=headers)
    assert started.status_code == (200 if allowed else 403)
    assert client.get("/api/stats", headers=headers).status_code == started.status_code
    assert "access-control-allow-origin" not in started.headers
