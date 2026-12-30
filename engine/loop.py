"""The study loop used by both the CLI and the API.

It picks the next item, handles retries, and keeps the session's state: streak, combo, XP and
recent answers.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from engine import service
from engine.config import GLOBAL_COOLDOWN, GLOBAL_WARMUP, RETRY_GAP
from engine.db import dao
from engine.db.connection import transaction
from engine.engagement import (
    RecordTracker,
    combo_break_message,
    combo_label,
    reward_message,
)
from engine.scheduler import policy
from engine.service import AnswerOutcome, StudyItem
from engine.subjects import SUBJECTS


@dataclass
class Turn:
    """One served item, awaiting an answer. `mode` is the selection mode that
    produced it (``None`` for a retry): front ends use it for framing only."""
    item_id: int
    item: StudyItem
    mode: str | None = None


@dataclass
class Done:
    """The loop is over; the DB session is already closed. Carries the summary."""
    summary: dict


class StudyLoop:
    """Live driver for one study session. Rebuildable from the DB after a restart."""

    def __init__(self, db_id: int, scope: str, n: int | None) -> None:
        self.db_id = db_id
        self.scope = scope  # "global" or a subject key
        self.n = n  # item budget; None = open-ended (the web API), ends on nothing-due
        self.index = 0
        self.recent: list[bool] = []
        self.retry_queue: list[tuple[str, int]] = []
        self.items: dict[int, StudyItem] = {}
        self.streak = 0
        self.best = 0
        self.xp = 0
        self.last_subject: str | None = None
        self.touched: set[str] = set()
        self.tracker: RecordTracker | None = None
        self.dkt_active = False
        self.p_correct: dict | None = None
        self._mode: str | None = None  # selection mode of the last global pick
        self._rng = np.random.default_rng()

    @classmethod
    def start(cls, scope: str, n: int | None = None) -> StudyLoop:
        """Open a fresh session and its live state."""
        loop = cls(dao.create_session(scope), scope, n)
        loop._init_live_state()
        return loop

    @classmethod
    def rebuild(cls, session_id: int) -> StudyLoop | None:
        """Rebuild a session from the database after a server restart by replaying its answers."""
        row = dao.get_session(session_id)
        if row is None or row["ended_at"]:
            return None  # never resurrect a finished session; the client starts fresh
        loop = cls(session_id, row["subject"], n=None)
        for r in dao.session_results(session_id):
            loop._fold_result(
                bool(r["is_correct"]), r["grade"] or 0, r["exam_weight"],
                r["subject"], aided=bool(r["aided"]),
            )
        loop.index = dao.count_shown(session_id)
        loop._init_live_state()
        return loop

    def _init_live_state(self) -> None:
        """Set up the state every session needs, new or rebuilt."""
        if self.scope == "global":
            pending = dao.pending_retries()
        else:
            subject_ids = {c.id for c in dao.get_concepts(self.scope)}
            pending = [cid for cid in dao.pending_retries() if cid in subject_ids]
        self.retry_queue = [(cid, 0) for cid in pending]
        self.tracker = RecordTracker.snapshot()
        from engine.tracing import infer
        self.dkt_active = infer.dkt_is_active()
        if self.dkt_active:
            self.p_correct = infer.predict(dao.get_interaction_history_timed())

    def next(self) -> Turn | Done:
        """Advance the loop by one Turn: select, serve, log. Ends when the budget
        is spent or nothing is available (draining pending re-tests first)."""
        if self.n is not None and self.index >= self.n:
            return self._finish()

        concept = service.next_retry(self.retry_queue, self.index, force=False)
        if concept is not None:
            return self._serve(concept, "retry", mode=None)

        if self.scope == "global":
            selection = self._select_global()
        else:
            selection = policy.select_next(self.scope)

        if selection is None:
            concept = service.next_retry(self.retry_queue, self.index, force=True)
            if concept is not None:
                return self._serve(concept, "retry", mode=None)  # drain re-tests first
            drill = self._drill()
            if drill is None:
                return self._finish()
            return self._serve(drill.concept, "drill", mode=None)
        return self._serve(selection.concept, selection.reason, mode=self._mode)

    def _drill(self) -> policy.Selection | None:
        """An extra review when nothing is due but the gate's quota is not met yet."""
        from engine import config
        from engine.gate import quota
        if self.scope != config.GATE_SUBJECT or quota.status().is_open:
            return None
        return policy.select_drill(self.scope)

    def _select_global(self) -> policy.Selection | None:
        """Weakest-first across subjects, with warmup/cooldown/stall confidence
        builders and a DKT re-prediction every 5 items."""
        if self.dkt_active and self.index > 0 and self.index % 5 == 0:
            from engine.tracing import infer
            self.p_correct = infer.predict(dao.get_interaction_history_timed())
        warm = self.index < GLOBAL_WARMUP
        cool = self.n is not None and self.index >= self.n - GLOBAL_COOLDOWN
        stalling = self.recent[-2:] == [False, False]
        self._mode = "confidence" if (warm or cool or stalling) else "weak"
        return policy.select_global(
            list(SUBJECTS), avoid_subject=self.last_subject,
            mode=self._mode, p_correct=self.p_correct,
        )

    def _serve(self, concept, reason: str, mode: str | None) -> Turn:
        item = service.build_item(concept, self._rng, reason)
        item_id = service.log_item_shown(self.db_id, item)
        self.items[item_id] = item
        self.index += 1
        return Turn(item_id, item, mode)

    def settle(
        self, item_id: int, raw_answer: str, elapsed_ms: int, aided: bool = False
    ) -> AnswerOutcome:
        """Grade and save one answer, and update the session."""
        # Removed so that sending the same answer again cannot count as another review.
        item = self.items.pop(item_id)
        try:
            with transaction():
                res = service.settle_answer(
                    item_id, item, raw_answer, elapsed_ms, self.tracker, aided=aided
                )
        except Exception:
            self.items[item_id] = item  # nothing was saved, so it can be sent again
            raise

        concept = dao.get_concept(item.concept_id)
        exam_weight = concept.exam_weight if concept else 1
        prev_streak = self.streak
        if not res.correct and item.reason != "retry":
            # If a weaker prerequisite caused the miss, it is asked before the concept itself.
            repair = policy.prereq_repair(concept) if concept else None
            if repair is not None:
                self.retry_queue.append((repair.id, self.index + 1))
            self.retry_queue.append((item.concept_id, self.index + RETRY_GAP))
        self._fold_result(
            res.correct, res.grade, exam_weight, item.subject, aided=aided
        )
        xp = res.grade * exam_weight if res.correct and not aided else 0
        combo_break = "" if res.correct else combo_break_message(prev_streak, self.best)
        return AnswerOutcome(
            correct=res.correct,
            grade=res.grade,
            records=res.records,
            reward=reward_message(res.correct, self.streak, self._rng),
            combo=combo_label(self.streak),
            combo_break=combo_break,
            streak=self.streak,
            best_streak=self.best,
            xp=xp,
            next_review_days=res.next_review_days,
            why_wrong=res.why_wrong,
            ask_mnemonic=res.ask_mnemonic,
            ask_reflection=res.ask_reflection,
            stage=item.stage,
            aided=res.aided,
        )

    def _fold_result(
        self,
        correct: bool,
        grade: int,
        exam_weight: int,
        subject: str,
        aided: bool = False,
    ) -> None:
        """Update the session's counters from one result.

        Used when answering and when rebuilding.
        """
        earned = correct and not aided
        self.recent.append(earned)
        self.streak = self.streak + 1 if earned else 0
        self.best = max(self.best, self.streak)
        if earned:
            self.xp += grade * exam_weight
        self.last_subject = subject
        self.touched.add(subject)

    def _finish(self) -> Done:
        dao.close_session(self.db_id)
        return Done(self.summary())

    def summary(self) -> dict:
        answered = len(self.recent)
        correct = sum(self.recent)
        return {
            "answered": answered,
            "correct": correct,
            "accuracy": round(correct / answered, 3) if answered else 0.0,
            "best_streak": self.best,
            "xp_gained": self.xp,
            "subjects": len(self.touched),
        }
