"""Mock exams: the paper, the clock, the score, and what is kept from the learner."""
import json
from collections import Counter
from datetime import UTC, datetime, timedelta

import numpy as np
import pytest
from fastapi.testclient import TestClient

from engine import api, mock
from engine.db import dao
from engine.db.connection import get_connection
from engine.generation.base import generate
from engine.scheduler import store

START = datetime(2027, 1, 9, 15, 0, tzinfo=UTC)


def _key(exam_id: int) -> list[int]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT correct FROM mock_answer WHERE exam_id = ? ORDER BY position", (exam_id,)
        ).fetchall()
    return [r["correct"] for r in rows]


def _problems(subject: str, seeds: int):
    for concept in dao.get_concepts(subject):
        if concept.mode != "generator" or not concept.exam_weight:
            continue
        spec = concept.generator
        for ask in spec["params"]["ask"]:
            for seed in range(seeds):
                yield generate(spec["kind"], ask, spec["params"], seed)


class TestPaper:
    # Ranges from the January 2027 Exam P and February 2027 Exam FM syllabi.
    @pytest.mark.parametrize("subject, ranges", [
        ("examp", {"general": (23, 30), "univariate": (44, 50), "multivariate": (23, 30)}),
        ("examfm", {
            "interest_theory": (5, 15), "annuities": (20, 30), "loans": (15, 25),
            "bonds": (15, 25), "alm": (20, 30),
        }),
    ])
    def test_topics_follow_the_syllabus(self, db, subject, ranges):
        counts = mock.questions_per_category(dao.get_concepts(subject), 30)
        assert sum(counts.values()) == 30
        assert counts.keys() == ranges.keys()
        for category, (low, high) in ranges.items():
            assert low - 1 <= 100 * counts[category] / 30 <= high + 1, category

    def test_topics_off_the_syllabus_are_not_asked(self, db):
        concepts = dao.get_concepts("examp")
        rng = np.random.default_rng(1)
        for _ in range(20):
            assert all(c.exam_weight for c, _ in mock.pick_questions(concepts, 30, rng))

    def test_no_question_twice(self, db):
        for subject in mock.FORMATS:
            questions = [q["question"] for q in mock.view(mock.start(subject))["questions"]]
            assert len(set(questions)) == 30

    @pytest.mark.parametrize("subject", mock.FORMATS)
    def test_five_different_options_and_one_right(self, db, subject):
        places = Counter()
        rng = np.random.default_rng(1)
        for problem in _problems(subject, 25):
            options, correct = mock.exam_options(problem, rng)
            values = [float(o.replace(",", "")) for o in options]
            assert len(set(options)) == 5
            assert values == sorted(values)
            key = problem.correct_answer
            assert min(range(5), key=lambda i: abs(values[i] - key)) == correct
            others = [v for i, v in enumerate(values) if i != correct]
            assert all(abs(v - key) > 0.015 * abs(key) for v in others), problem.statement
            places[correct] += 1
        # Always picking the same letter should not work much better than a guess.
        assert max(places.values()) / places.total() < 0.3, places


class TestClock:
    def test_the_clock_and_answers_survive_a_refresh(self, db):
        exam = mock.start("examp", START)
        mock.save_answer(exam, 4, 2, True, 90, START + timedelta(minutes=10))
        seen = mock.view(exam, START + timedelta(minutes=30))
        assert seen["seconds_left"] == 150 * 60
        assert seen["questions"][4]["choice"] == 2
        assert seen["questions"][4]["flagged"]

    def test_the_exam_ends_by_itself(self, db):
        exam = mock.start("examfm", START)
        mock.save_answer(exam, 0, _key(exam)[0], False, 60, START + timedelta(minutes=1))
        late = START + timedelta(minutes=151)
        with pytest.raises(mock.ExamOver):
            mock.save_answer(exam, 1, 0, False, 60, late)
        result = mock.view(exam, late)
        assert result["finished"]
        assert result["score"] == 1
        assert result["minutes_used"] == 150

    def test_one_exam_at_a_time(self, db):
        exam = mock.start("examp", START)
        assert mock.open_exam(START + timedelta(hours=1)) == exam
        assert mock.open_exam(START + timedelta(hours=4)) is None


class TestResult:
    def test_score_by_topic(self, db):
        exam = mock.start("examp")
        for position, right in enumerate(_key(exam)):
            mock.save_answer(exam, position, right if position < 20 else (right + 1) % 5, False)
        mock.finish(exam)
        result = mock.view(exam)
        assert (result["score"], result["answered"], result["total"]) == (20, 30, 30)
        assert sum(c["right"] for c in result["categories"]) == 20
        assert mock.history()[0]["score"] == 20

    def test_missed_topics_come_back_if_they_were_studied(self, db):
        exam = mock.start("examp")
        with get_connection() as conn:
            concepts = [r["concept_id"] for r in conn.execute(
                "SELECT concept_id FROM mock_answer WHERE exam_id = ? ORDER BY position", (exam,)
            )]
        state = store.get_or_create(concepts[0])
        state.reps = 1
        store.save(state)
        mock.save_answer(exam, 0, (_key(exam)[0] + 1) % 5, False)
        mock.finish(exam)
        assert dao.pending_retries() == [concepts[0]]

    def test_an_exam_does_not_change_the_projected_score(self, db):
        from engine.analytics.projection import projected_score
        before = projected_score("examp").score
        exam = mock.start("examp")
        for position, right in enumerate(_key(exam)):
            mock.save_answer(exam, position, right, False)
        mock.finish(exam)
        assert projected_score("examp").score == before
        assert dao.count_answered_interactions() == 0

    def test_an_exam_without_answers_is_not_listed(self, db):
        mock.finish(mock.start("examp"))
        assert mock.history() == []


class TestApi:
    def test_whole_exam(self, db):
        with TestClient(api.app) as client:
            exam = client.post("/api/mock", json={"subject": "examp"}).json()
            assert len(exam["questions"]) == 30
            # Nothing about the right answer may reach the page before the end.
            for question in exam["questions"]:
                assert "correct" not in question
                assert not question["steps"]
            assert client.post("/api/mock", json={"subject": "examp"}).status_code == 409

            path = f"/api/mock/{exam['id']}"
            body = {"choice": _key(exam["id"])[0], "flagged": False, "seconds": 5}
            assert client.post(f"{path}/answers/0", json=body).status_code == 200
            assert client.post(f"{path}/answers/99", json=body).status_code == 404
            assert client.post(f"{path}/answers/0", json={"choice": 5}).status_code == 422
            assert client.get("/api/mock").json()["open"] == exam["id"]

            result = client.post(f"{path}/finish").json()
            assert result["score"] == 1
            assert all(q["steps"] for q in result["questions"])
            assert client.post(f"{path}/answers/1", json=body).status_code == 409
            assert json.dumps(client.get(path).json()) == json.dumps(result)

    def test_unknown_exam(self, db):
        with TestClient(api.app) as client:
            assert client.get("/api/mock/7").status_code == 404
            assert client.post("/api/mock/7/finish").status_code == 404
            assert client.post("/api/mock", json={"subject": "econ"}).status_code == 422
