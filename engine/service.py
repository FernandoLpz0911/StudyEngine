"""Builds a study item and grades the answer, for both the CLI and the API."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

import numpy as np

from engine import teaching
from engine.db import dao
from engine.db.dao import Concept
from engine.feedback.solve import worked_solution
from engine.generation.base import generate, pick_ask, random_seed
from engine.grading import derive_grade, format_answer, grade_answer, typed_tolerance
from engine.recall.cards import as_question

LETTERS = ["a", "b", "c", "d"]
GRADE_LABEL = {1: "Again", 2: "Hard", 3: "Good", 4: "Easy"}


@dataclass
class StudyItem:
    concept_id: str
    concept_name: str
    subject: str
    reason: str
    kind: str
    question: str
    choices: list[str]
    correct: str
    explain: list[str]
    seed: int
    params: dict
    theory: str | None = None
    explanations: dict = field(default_factory=dict)
    tolerance: float = 1e-3
    stage: str = teaching.SOLO
    #: The worked example shown before the question. At `study` it is this problem's own
    #: solution, at `paired` a similar solved problem, and at `solo` it is empty.
    example: list[str] = field(default_factory=list)
    example_statement: str = ""
    #: Options offered; 0 for free response. Logged so the guessing correction
    #: knows how much of a correct answer could have been luck.
    choices_n: int = 0
    #: What the known wrong methods give, so a near miss is not taken for the right answer.
    mistakes: tuple[float, ...] = ()


def stage_for_concept(concept: Concept, reach: int | None = None) -> str:
    """The teaching stage this concept needs next, worked out from the log each time."""
    from engine.config import (
        MASTERY_ACCURACY_WINDOW,
        PAIRED_PROMOTE_WINDOW,
        TEACHING_WINDOW,
    )
    from engine.scheduler import store

    if reach is None:
        reach = concept_reach(concept.subject).get(concept.id, 0)
    state = store.get_or_create(concept.id)
    attempts = [
        teaching.Attempt(stage, correct, dont_know)
        for stage, correct, dont_know in dao.recent_attempts(
            concept.id, TEACHING_WINDOW
        )
    ]
    return teaching.stage_for(
        state.reps,
        state.stability,
        attempts,
        teaching.required_accuracy(reach),
        solo_acc=dao.get_concept_accuracy(concept.id, MASTERY_ACCURACY_WINDOW),
        paired_acc=dao.stage_accuracy(
            concept.id, teaching.PAIRED, PAIRED_PROMOTE_WINDOW
        ),
    )


def concept_reach(subject: str) -> dict[str, int]:
    """How many concepts each one unlocks.

    Cached, because the graph does not change while the engine runs.
    """
    cached = _REACH_CACHE.get(subject)
    if cached is None:
        from engine.scheduler.policy import downstream_reach
        cached = downstream_reach(dao.get_concepts(subject))
        _REACH_CACHE[subject] = cached
    return cached


_REACH_CACHE: dict[str, dict[str, int]] = {}


def build_item(
    concept: Concept, rng: np.random.Generator, reason: str = "", stage: str | None = None
) -> StudyItem:
    """Build an item from a concept.

    At `study` it includes its own solution, at `paired` a similar solved problem, and at `solo`
    nothing.
    """
    stage = stage or stage_for_concept(concept)
    if concept.mode == "generator" and concept.generator:
        spec = concept.generator
        ask = pick_ask(spec["params"]["ask"])
        seed = random_seed()
        problem = generate(spec["kind"], ask, spec["params"], seed)
        # Always free response, because options let you work backwards to the answer.
        choices: list[str] = []
        # Prefer the generator's own worked solution (shares the closed form);
        # fall back to the legacy solver registry for unmigrated subjects.
        explain = problem.explain or worked_solution(spec["kind"], ask, problem.params)
        example, example_statement = _example_for(spec, ask, stage, explain, problem)
        return StudyItem(
            concept.id, concept.name, concept.subject, reason,
            f"{spec['kind']}:{ask}", problem.statement, choices,
            format_answer(problem.correct_answer),
            explain, seed, problem.params,
            theory=concept.theory_md, tolerance=problem.tolerance,
            stage=stage, example=example, example_statement=example_statement,
            mistakes=problem.mistakes,
        )
    question = as_question(concept, rng)
    # A recall card has no steps to show, so its study item is just the answer. It skips
    # `paired`, which would look the same as `solo` but not be counted.
    if stage == teaching.PAIRED:
        stage = teaching.SOLO
    example = [f"Answer: {question.correct}"] if stage == teaching.STUDY else []
    return StudyItem(
        concept.id, concept.name, concept.subject, reason, "recall",
        question.question, question.choices, question.correct,
        [f"Correct answer: {question.correct}"], 0, {},
        theory=concept.theory_md, explanations=concept.card_explanations,
        stage=stage, example=example, choices_n=len(question.choices),
    )


def _example_for(
    spec: dict, ask: str, stage: str, explain: list[str], problem
) -> tuple[list[str], str]:
    """The worked example to show before the question, if the stage has one.

    At `study` it is this problem's solution. At `paired` it is another problem from the same
    generator, so the method can be copied but not the answer.
    """
    if stage == teaching.STUDY:
        return list(explain), ""
    if stage != teaching.PAIRED:
        return [], ""
    for _ in range(20):
        sibling = generate(spec["kind"], ask, spec["params"], random_seed())
        if sibling.statement != problem.statement:
            break
    else:
        return [], ""  # some topics have few variants, and the same question would show its answer
    worked = sibling.explain or worked_solution(spec["kind"], ask, sibling.params)
    if not worked:
        return [], ""
    return (
        [*worked, f"Answer: {format_answer(sibling.correct_answer)}"],
        sibling.statement,
    )


def next_retry(
    retry_queue: list[tuple[str, int]], index: int, force: bool
) -> Concept | None:
    """Take the next missed concept whose wait is over.

    Hidden concepts are skipped, because retries do not go through the policy.
    """
    if not retry_queue:
        return None
    suppressed = dao.suppressed_concept_ids()
    for i, (cid, ready) in enumerate(retry_queue):
        if cid in suppressed:
            continue
        if force or index >= ready:
            concept = dao.get_concept(cid)
            retry_queue.pop(i)
            if concept is not None:
                return concept
    return None


def explanation_for(answer: str, item: StudyItem) -> str:
    """Why the learner's wrong choice is wrong, if the author supplied one."""
    if not item.explanations:
        return ""
    answer = answer.strip()
    if answer.lower() in LETTERS and LETTERS.index(answer.lower()) < len(item.choices):
        answer = item.choices[LETTERS.index(answer.lower())]
    return item.explanations.get(answer, "")


def log_item_shown(session_id: int, item: StudyItem) -> int:
    """Persist that an item was served; return the interaction id."""
    return dao.log_shown(
        session_id, item.concept_id, item.subject, item.kind,
        seed=item.seed, params_json=json.dumps(item.params), correct_answer=item.correct,
        reason=item.reason, stage=item.stage, choices_n=item.choices_n,
    )


#: Sent when the learner chooses "I don't know", to tell it apart from a blank answer.
DONT_KNOW = "__dont_know__"


def is_dont_know(answer: str) -> bool:
    return answer.strip() == DONT_KNOW


def is_correct(answer: str, item: StudyItem) -> bool:
    """Grade a chosen answer: a letter, the option text, or a typed numeric value."""
    answer = answer.strip()
    if is_dont_know(answer):
        return False
    if answer.lower() in LETTERS and LETTERS.index(answer.lower()) < len(item.choices):
        return item.choices[LETTERS.index(answer.lower())] == item.correct
    tolerance = item.tolerance
    if not item.choices:
        # The learner may round differently from the key.
        from engine.config import TYPED_REL_TOLERANCE
        tolerance = typed_tolerance(
            item.correct, tolerance, TYPED_REL_TOLERANCE,
            rounded="round" in item.question.lower(),
        )
    return grade_answer(answer, item.correct, tolerance, item.mistakes)


@dataclass
class SettleResult:
    """The log-wide result of settling one answer; the canonical Settle (see
    CONTEXT.md). No session-local state: `StudyLoop.settle` folds streak, combo,
    reward, and XP on top of this."""
    correct: bool
    grade: int
    records: list[str]
    next_review_days: int | None
    why_wrong: str
    ask_mnemonic: bool
    ask_reflection: bool
    #: The explanation was opened before answering. Echoed back rather than
    #: recomputed so the front ends render the same fact the log recorded.
    aided: bool = False


@dataclass
class AnswerOutcome:
    """Everything an answer produces for rendering, assembled by `StudyLoop.settle`
    from a `SettleResult` plus the session-local framing. The front ends only
    render these (JSON vs stdout)."""
    correct: bool
    grade: int
    records: list[str]
    reward: str
    combo: str
    combo_break: str
    streak: int
    best_streak: int
    xp: int
    next_review_days: int | None
    why_wrong: str
    ask_mnemonic: bool
    ask_reflection: bool
    stage: str
    #: The explanation was opened before answering, so this answer bought no
    #: readiness; it is credited to ascent and to the quota, and nothing else.
    aided: bool


def settle_answer(
    item_id: int,
    item: StudyItem,
    raw_answer: str,
    elapsed_ms: int,
    tracker,
    aided: bool = False,
) -> SettleResult:
    """Save one answer and everything that follows from it.

    Updates the log, the FSRS state, quests, the retry queue and personal bests. Streak, combo
    and XP for the session live in StudyLoop.
    """
    from engine.config import LEECH_LAPSES, MAX_ANSWER_MS
    from engine.quests import settle

    # Clamped before it reaches the grade, the log or the records, since a tab left open would
    # report hours.
    elapsed_ms = max(0, min(elapsed_ms, MAX_ANSWER_MS))
    declined = is_dont_know(raw_answer)
    correct, grd = grade(raw_answer, elapsed_ms, item, aided=aided)
    # Read before this answer lands in the log, or it can never beat the record.
    answered_today_before = dao.count_answered_today()
    dao.log_answered(
        item_id, None if declined else (raw_answer or None),
        correct, grd, elapsed_ms, dont_know=declined, aided=aided,
    )

    tracker.refresh()  # re-snapshot baselines if the local day rolled over
    # Only unaided answers can set records. With the answer on screen, a "correct" answer takes
    # two seconds.
    records = (
        tracker.detect(correct, elapsed_ms, answered_today_before)
        if item.stage == teaching.SOLO and not aided
        else []
    )

    new_state = _apply_schedule(item, correct, grd)
    # Bank any quest this answer completed, after store.save, so a clean-queue
    # quest can bank on the very answer that clears the last due review.
    settle()

    if correct:
        dao.remove_pending_retry(item.concept_id)  # debt paid, if any
    else:
        dao.add_pending_retry(item.concept_id)  # owed a re-test even across sessions

    is_leech = dao.get_lapses(item.concept_id) >= LEECH_LAPSES
    no_mnemonic = dao.get_mnemonic(item.concept_id) is None
    return SettleResult(
        correct=correct,
        grade=grd,
        records=records,
        next_review_days=_days_until(new_state.due),
        why_wrong="" if correct else explanation_for(raw_answer, item),
        ask_mnemonic=no_mnemonic and (not correct or is_leech),
        # Only asked after a miss on a problem the learner tried on their own, with numbered
        # steps to point at.
        ask_reflection=(
            not correct
            and item.stage in teaching.SCHEDULED_STAGES
            and len(item.explain) > 1
        ),
        aided=aided,
    )


def _apply_schedule(item: StudyItem, correct: bool, grade: int):
    """Update the concept's FSRS state for this answer.

    Study items never change the schedule, since the solution was on screen. A drill is a review
    of a card that was not due, so only a miss changes the schedule.
    """
    from engine.scheduler import store

    state = store.get_or_create(item.concept_id)
    if item.stage not in teaching.SCHEDULED_STAGES:
        return state
    if item.reason == "drill":
        if correct:
            return state
        state = store.apply_rating(state, 1, subject=item.subject, count_rep=False)
    else:
        state = store.apply_rating(state, grade, subject=item.subject)
    store.save(state)
    return state


def _days_until(due) -> int | None:
    """Whole days until a card's next review (the 'back in N days' open loop)."""
    if due is None:
        return None
    from datetime import UTC, datetime
    now = datetime.now(UTC)
    d = due if due.tzinfo else due.replace(tzinfo=UTC)
    return max(0, (d - now).days)


def grade(
    answer: str, elapsed_ms: int, item: StudyItem, aided: bool = False
) -> tuple[bool, int]:
    """Return (is_correct, FSRS grade) for an answer.

    Response time only counts for unaided solo answers, with separate thresholds for cards and
    problems. Otherwise a correct answer is Good and a miss is Again.
    """
    from engine.config import (
        GRADE_FAST_MS,
        GRADE_FAST_MS_GEN,
        GRADE_SLOW_MS,
        GRADE_SLOW_MS_GEN,
    )
    correct = is_correct(answer, item)
    if item.stage != teaching.SOLO or aided:
        return correct, 3 if correct else 1
    if item.kind == "recall":
        fast, slow = GRADE_FAST_MS, GRADE_SLOW_MS
    else:
        fast, slow = GRADE_FAST_MS_GEN, GRADE_SLOW_MS_GEN
    return correct, derive_grade(correct, elapsed_ms, fast, slow)
