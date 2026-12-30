"""Objective grading: answer checking, time-derived FSRS grade, recall MC items."""
import numpy as np
import pytest

from engine import config, service
from engine.db import dao
from engine.grading import derive_grade, format_answer, grade_answer, typed_tolerance
from engine.recall.cards import as_question


class TestGradeAnswer:
    def test_exact_string_match(self):
        assert grade_answer("2.000", "2.000")

    def test_numeric_within_tolerance(self):
        assert grade_answer("2.0", "2.000004")
        assert not grade_answer("2.0", "2.5")

    def test_default_tolerance_is_tight(self):
        # The default is deliberately strict (1e-5); wider tolerances are passed
        # explicitly by callers that know the answer's precision (typed answers).
        assert not grade_answer("2.0", "2.0004")
        assert grade_answer("2.0", "2.0004", tolerance=1e-3)

    def test_non_numeric_mismatch_is_false(self):
        assert not grade_answer("", "1.000")
        assert not grade_answer("abc", "1.000")


class TestDeriveGrade:
    def test_incorrect_is_always_again(self):
        assert derive_grade(False, 1000) == 1
        assert derive_grade(False, 999999) == 1

    def test_correct_and_fast_is_easy(self):
        assert derive_grade(True, 3000, fast_ms=8000, slow_ms=30000) == 4

    def test_correct_and_slow_is_hard(self):
        assert derive_grade(True, 40000, fast_ms=8000, slow_ms=30000) == 2

    def test_correct_and_normal_is_good(self):
        assert derive_grade(True, 15000, fast_ms=8000, slow_ms=30000) == 3

    def test_unknown_time_defaults_to_good(self):
        assert derive_grade(True, 0) == 3


class TestAbandonedAnswerTime:
    """Time away from the desk must not count as a slow answer."""

    def _item(self):
        return service.StudyItem(
            concept_id="gp.axioms", concept_name="Axioms", subject="examp",
            reason="review", kind="test", question="q", choices=[], correct="1",
            explain=[], seed=0, params={},
        )

    def test_grade_is_clamped_before_it_reaches_fsrs(self, db, monkeypatch):
        item = self._item()
        session = dao.create_session("examp")
        item_id = dao.log_shown(session, item.concept_id, "examp", kind="test")

        class _Tracker:
            def refresh(self): pass
            def detect(self, *a): return []

        day_ms = 43 * 60 * 60 * 1000
        result = service.settle_answer(item_id, item, "1", day_ms, _Tracker())
        assert result.correct
        assert result.grade != 1

        logged = dao.graded_reviews()[-1]
        assert logged[3] <= config.MAX_ANSWER_MS, "the log kept the abandoned time"

    def test_an_honest_slow_answer_is_untouched(self):
        # Well inside the ceiling, so clamping cannot rewrite a real struggle.
        honest = 4 * 60 * 1000
        assert honest < config.MAX_ANSWER_MS
        assert derive_grade(True, honest, fast_ms=30000, slow_ms=150000) == 2


class TestRecallQuestion:
    def test_builds_multiple_choice(self, db):
        rng = np.random.default_rng(0)
        concept = dao.get_concept("econ.incentives")
        q = as_question(concept, rng)
        assert q.concept_id == "econ.incentives"
        assert q.correct in q.choices
        assert len(q.choices) == 1 + len(concept.card_distractors)
        assert len(set(q.choices)) == len(q.choices)  # no duplicate options

    def test_correct_option_matches_answer(self, db):
        rng = np.random.default_rng(1)
        concept = dao.get_concept("proofs.induction")
        q = as_question(concept, rng)
        assert q.correct == concept.card_answer


class TestTypedAnswers:
    @pytest.mark.parametrize("typed, key", [
        ("1,234.56", "1234.560"), ("$1,234.56", "1234.560"), ("3/8", "0.375"),
        ("37.5%", "0.375"), ("5.25%", "5.250"), ("-1/4", "-0.250"), ("−0.25", "-0.250"),
    ])
    def test_other_ways_to_write_a_number(self, typed, key):
        assert grade_answer(typed, key, 1e-3)

    @pytest.mark.parametrize("typed", ["1/0", "3/8/2", "1,23", "%", "$", "nan", "3/7"])
    def test_what_is_still_wrong(self, typed):
        assert not grade_answer(typed, "0.375", 1e-3)

    @pytest.mark.parametrize("value, text", [
        (2.0, "2.000"), (0.0424, "0.0424"), (0.0004, "0.0004"), (1234.56, "1234.560"),
        (0.0, "0.000"), (1 / 3, "0.333333"),
    ])
    def test_the_key_keeps_the_decimals_the_question_asks_for(self, value, text):
        assert format_answer(value) == text

    @pytest.mark.parametrize("typed, key, right", [
        ("0", "0.0004", False), ("0.0004", "0.0004", True), ("0.00042", "0.0004", True),
        ("0.001", "0.0004", False), ("0.0025", "0.002", True), ("0", "0.002", False),
        ("-0.002", "0.002", False), ("0.42", "0.424", True), ("0", "0.000", True),
    ])
    def test_small_answers_need_a_real_value(self, typed, key, right):
        assert grade_answer(typed, key, typed_tolerance(key, 1e-3, 0.01)) is right
