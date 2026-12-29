"""HTTP API used by the web frontend.

Every endpoint calls the same code as the CLI, through engine.service.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from ipaddress import ip_address
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import engine.subjects  # noqa: F401  (registers generators + solvers)
from engine import mock
from engine.analytics.readiness import (
    concept_mastery,
    overall_progress,
    subject_readiness,
)
from engine.config import COLD_START_MASTERY
from engine.db import dao
from engine.db.seed import load_all
from engine.loop import Done, StudyLoop, Turn
from engine.mathfmt import latexify
from engine.service import GRADE_LABEL
from engine.stats import profile
from engine.subjects import SUBJECTS

# Live sessions keyed by DB id, so a GET next / POST answer pair resolves against
# the same in-memory StudyLoop; evicted on Done or rebuilt after a restart.
_sessions: dict[int, StudyLoop] = {}


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    load_all()
    yield


app = FastAPI(title="StudyEngine API", lifespan=_lifespan)


def _is_own_page(request: Request) -> bool:
    """Whether a request comes from the app's own page, or from no page at all, like curl.

    There is no sign-in, so without this any website open in the browser could change the data.
    """
    if request.headers.get("sec-fetch-site") == "cross-site":
        return False
    origin = request.headers.get("origin")
    if origin is None:
        return True
    page = urlsplit(origin)
    if page.netloc != request.headers.get("host"):
        return False
    # A website can point its own name at this computer, but not localhost or a plain address.
    if page.hostname == "localhost":
        return True
    try:
        ip_address(page.hostname or "")
    except ValueError:
        return False
    return True


@app.middleware("http")
async def refuse_other_sites(request: Request, call_next):
    if request.url.path.startswith("/api") and not _is_own_page(request):
        return JSONResponse({"detail": "Only the app's own page can do this."}, 403)
    return await call_next(request)


# All JSON endpoints live under /api; the built frontend (mounted at the end of
# this module) is served from / so one process serves the whole app.
api = APIRouter(prefix="/api")


class StartIn(BaseModel):
    scope: str = "global"  # "global" or a subject key


class AnswerIn(BaseModel):
    session_id: int
    item_id: int
    answer: str = ""
    elapsed_ms: int = 0
    #: The learner opened the explanation before answering. Reported by the client.
    aided: bool = False


class MnemonicIn(BaseModel):
    concept_id: str
    text: str


class ReflectionIn(BaseModel):
    item_id: int
    concept_id: str
    #: Which numbered step of the worked solution first went wrong; None means
    #: "not sure", stored as its own answer rather than discarded.
    step_index: int | None = None


class SettingIn(BaseModel):
    key: str
    value: str


class ExamDateIn(BaseModel):
    subject: str
    date: str | None = None  # ISO YYYY-MM-DD, or null to clear


class MockIn(BaseModel):
    subject: str


class MockAnswerIn(BaseModel):
    choice: int | None = None
    flagged: bool = False
    seconds: int = 0


class CardIn(BaseModel):
    subject: str
    question: str
    answer: str
    distractors: list[str]
    theory: str | None = None


@api.get("/subjects")
def get_subjects() -> list[dict]:
    return [
        {"key": s.key, "title": s.title, "blurb": s.blurb} for s in SUBJECTS.values()
    ]


@api.post("/session")
def start_session(body: StartIn) -> dict:
    if body.scope != "global" and body.scope not in SUBJECTS:
        raise HTTPException(422, f"unknown scope '{body.scope}'")
    loop = StudyLoop.start(body.scope)
    _sessions[loop.db_id] = loop
    return {
        "session_id": loop.db_id, "scope": body.scope, "dkt_active": loop.dkt_active
    }


def _get_or_rebuild(session_id: int) -> StudyLoop | None:
    """The resident StudyLoop, or one rebuilt from the DB after a server restart."""
    loop = _sessions.get(session_id)
    if loop is None:
        loop = StudyLoop.rebuild(session_id)
        if loop is not None:
            _sessions[session_id] = loop
    return loop


@api.get("/session/{session_id}/next")
def next_item(session_id: int) -> dict:
    loop = _get_or_rebuild(session_id)
    if loop is None:
        raise HTTPException(404, "unknown session")

    step = loop.next()
    if isinstance(step, Done):
        # The loop already closed the session in the database, so drop the copy in memory too.
        _sessions.pop(loop.db_id, None)
        return {"done": True, "summary": {**step.summary, **profile()}}
    return _serve_json(step)


def _family_for(concept_id: str) -> str | None:
    """The plottable distribution a concept is about, or None."""
    from engine.distributions import family_for_concept
    concept = dao.get_concept(concept_id)
    return family_for_concept(concept) if concept else None


def _serve_json(turn: Turn) -> dict:
    """Render one served item as the /next payload; transport only; the StudyLoop
    has already built, logged, and stored it."""
    from engine.config import LEECH_LAPSES
    item = turn.item
    is_generator = item.kind != "recall"
    fmt = latexify if is_generator else (lambda s: s)
    lapses = dao.get_lapses(item.concept_id)
    return {
        # Leech: repeatedly forgotten; the UI slows the learner down (theory forced
        # open, lapse count shown) because more raw reps demonstrably aren't working.
        "leech": lapses >= LEECH_LAPSES,
        "lapses": lapses,
        "done": False,
        "item_id": turn.item_id,
        "concept_id": item.concept_id,
        "concept_name": item.concept_name,
        "subject": item.subject,
        "reason": item.reason,
        "mode": "generator" if is_generator else "recall",
        # Generator problems are always free response; recall cards keep
        # their options, having no computed answer to type.
        "input_mode": "typed" if is_generator and not item.choices else "choices",
        "question": fmt(item.question),
        "choices": item.choices,  # raw; compared on grade + echoed back as the answer
        "note": dao.get_mnemonic(item.concept_id),
        # Theory is authored markdown/LaTeX (rendered client-side); never latexify it.
        "theory": item.theory,
        # Cold start: not yet learned -> the UI opens the explanation up front.
        "cold": concept_mastery(item.concept_id) < COLD_START_MASTERY,
        # At `study` this is the solution to this problem, shown before answering. At `paired`
        # it solves the similar problem in `example_statement`.
        "stage": item.stage,
        "distribution": _family_for(item.concept_id),
        "example": [fmt(s) for s in item.example],
        "example_statement": fmt(item.example_statement) if item.example_statement else "",
    }


@api.post("/answer")
def submit_answer(body: AnswerIn) -> dict:
    loop = _get_or_rebuild(body.session_id)
    if loop is None:
        raise HTTPException(404, "unknown session")
    item = loop.items.get(body.item_id)
    if item is None:
        # Already answered, or served before a restart, so it can't be graded.
        # The client just asks for the next item on the same (rebuilt) session.
        raise HTTPException(404, "unknown item for this session")

    outcome = loop.settle(
        body.item_id, body.answer, body.elapsed_ms, aided=body.aided
    )

    from engine.config import FATIGUE_THRESHOLD, FATIGUE_WINDOW
    window = loop.recent[-FATIGUE_WINDOW:]
    fatigued = (
        len(window) >= FATIGUE_WINDOW
        and sum(window) / len(window) < FATIGUE_THRESHOLD
    )
    fmt = latexify if item.kind != "recall" else (lambda s: s)
    return {
        "is_correct": outcome.correct,
        "correct_answer": item.correct,  # raw; frontend matches it against a choice
        "grade": outcome.grade,
        "label": GRADE_LABEL[outcome.grade],
        "steps": [fmt(s) for s in item.explain],
        "reward": outcome.reward,
        "records": outcome.records,
        "combo_break": outcome.combo_break,
        "streak": outcome.streak,
        "combo": outcome.combo,
        "xp_gained": outcome.xp,
        "next_review_days": outcome.next_review_days,
        "theory": item.theory,  # authored markdown/LaTeX; rendered client-side, not latexified
        "why_wrong": outcome.why_wrong,
        "fatigued": fatigued,
        "ask_mnemonic": outcome.ask_mnemonic,
        "ask_reflection": outcome.ask_reflection,
        "stage": outcome.stage,
        "aided": outcome.aided,
        # Post-answer only, so it cannot give the question away: the shape the
        # problem was actually about, with the parameters it actually used.
        "distribution": _family_for(item.concept_id),
        "distribution_params": {
            k: v for k, v in item.params.items() if isinstance(v, (int, float))
        },
        "item_id": body.item_id,  # the reflection posts back against this answer
    }


@api.get("/distributions")
def list_distributions() -> list[dict]:
    """Every plottable family with its tunable parameters."""
    from engine.distributions import FAMILIES
    return [f.as_dict() for f in FAMILIES.values()]


@api.get("/distributions/{key}")
def get_distribution(
    key: str,
    lo: float | None = None,
    hi: float | None = None,
    request: Request = None,  # noqa: RUF013 - FastAPI fills this
) -> dict:
    """Points for plotting one distribution, plus the shaded probability when `lo` or `hi` is
    given. Unknown parameter names are ignored, so an old bookmark still draws the default
    shape.
    """
    from engine.distributions import FAMILIES, curve

    if key not in FAMILIES:
        raise HTTPException(404, f"unknown distribution '{key}'")
    params: dict[str, float] = {}
    for name, raw in (request.query_params if request else {}).items():
        if name in {"lo", "hi"}:
            continue
        try:
            params[name] = float(raw)
        except ValueError:
            continue
    return curve(key, params, lo=lo, hi=hi).as_dict()


@api.get("/ascent/{subject}")
def get_ascent(subject: str) -> dict:
    """How far the subject has climbed the teaching ladder; the number guided
    work moves, kept separate from the projected score, which only unaided work
    moves."""
    from engine.analytics.ascent import subject_ascent
    return subject_ascent(subject).as_dict()


@api.get("/slogs/{subject}")
def get_slogs(subject: str) -> list[dict]:
    """Concepts costing disproportionate time, slowest first. Authoring
    diagnostic: feeds no schedule, no accuracy and no projection."""
    from engine.analytics.slog import subject_slogs
    return [s.as_dict() for s in subject_slogs(subject)]


@api.post("/reflect")
def submit_reflection(body: ReflectionIn) -> dict:
    """Record which solution step the learner first went wrong at."""
    dao.record_reflection(body.item_id, body.concept_id, body.step_index)
    return {"ok": True}


@api.post("/mnemonic")
def save_mnemonic(body: MnemonicIn) -> dict:
    dao.save_mnemonic(body.concept_id, body.text)
    return {"ok": True}


@api.get("/settings")
def get_settings() -> list[dict]:
    """User-tunable settings with current values, defaults, and descriptions."""
    from engine import settings
    return settings.all_settings()


@api.post("/settings")
def put_setting(body: SettingIn) -> dict:
    from engine import settings
    try:
        settings.set_value(body.key, body.value)
    except (KeyError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"ok": True, "settings": settings.all_settings()}


@api.get("/cards")
def list_cards() -> list[dict]:
    """Learner-authored recall cards (IKEA effect: own content sticks harder)."""
    return dao.list_user_cards()


@api.post("/cards")
def create_card(body: CardIn) -> dict:
    if body.subject not in SUBJECTS:
        raise HTTPException(422, f"unknown subject '{body.subject}'")
    question = body.question.strip()
    answer = body.answer.strip()
    distractors = [d.strip() for d in body.distractors if d.strip()]
    if not question or not answer:
        raise HTTPException(422, "question and answer are required")
    if not distractors:
        raise HTTPException(422, "at least one distractor is required")
    if answer in distractors:
        raise HTTPException(422, "a distractor equals the answer")
    concept_id = dao.create_user_card(
        body.subject, question, answer, distractors[:3],
        (body.theory or "").strip() or None,
    )
    return {"ok": True, "concept_id": concept_id}


@api.delete("/cards/{concept_id}")
def delete_card(concept_id: str) -> dict:
    if not dao.delete_user_card(concept_id):
        raise HTTPException(404, "not a user card or not found")
    return {"ok": True}


def _known_concept_or_404(concept_id: str) -> None:
    if dao.get_concept(concept_id) is None:
        raise HTTPException(404, f"unknown concept '{concept_id}'")


@api.post("/concepts/{concept_id}/suspend")
def suspend(concept_id: str) -> dict:
    """'I know this': out of rotation until resumed from settings."""
    _known_concept_or_404(concept_id)
    dao.suspend_concept(concept_id)
    return {"ok": True}


@api.post("/concepts/{concept_id}/bury")
def bury(concept_id: str) -> dict:
    """'Not today': hidden until tomorrow, then back automatically."""
    _known_concept_or_404(concept_id)
    dao.bury_concept(concept_id)
    return {"ok": True}


@api.post("/concepts/{concept_id}/resume")
def resume(concept_id: str) -> dict:
    _known_concept_or_404(concept_id)
    dao.resume_concept(concept_id)
    return {"ok": True}


@api.get("/concepts/suspended")
def suspended() -> list[dict]:
    return dao.list_suspended()


@api.post("/exam_date")
def set_exam_date(body: ExamDateIn) -> dict:
    """Set or clear a subject's exam date; drives the countdown and daily pace."""
    if body.subject not in SUBJECTS:
        raise HTTPException(422, f"unknown subject '{body.subject}'")
    try:
        dao.set_exam_date(body.subject, body.date)
    except ValueError as exc:
        raise HTTPException(422, f"bad date '{body.date}' (want YYYY-MM-DD)") from exc
    return {"ok": True}


@api.get("/gate")
def gate_status() -> dict:
    """Is the study gate open, and what would it take to open it."""
    from engine.gate import quota
    return quota.status().as_dict()


@api.post("/gate/bail")
def gate_bail() -> dict:
    """Spend one rationed emergency bail, opening the gate for the rest of the day."""
    from engine.gate import quota
    try:
        return quota.spend_bail().as_dict()
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@api.get("/stats")
def stats() -> dict:
    """Streak, level, XP, daily-goal progress, reviews waiting; the home HUD."""
    return profile()


@api.get("/quests")
def quests() -> list[dict]:
    """Today's rotating quests with live progress (bonus XP banks automatically)."""
    from engine.quests import todays_quests
    return todays_quests()


@api.get("/me")
def me_endpoint() -> dict:
    """Full learner profile: stats, achievements, personal bests, leeches, heatmap."""
    from engine.stats import me
    return me()


@api.get("/progress")
def progress() -> dict:
    from engine.config import DKT_MIN_INTERACTIONS
    from engine.tracing import infer

    result = overall_progress(list(SUBJECTS))
    result["dkt"] = {
        "active": infer.dkt_is_active(),
        "answered": dao.count_answered_interactions(),
        "gate": DKT_MIN_INTERACTIONS,
    }
    from engine.config import FSRS_MIN_REVIEWS
    from engine.scheduler.optimize import stored_parameters
    result["fsrs_fit"] = {
        "fitted": stored_parameters() is not None,
        "reviews": dao.count_answered_interactions(),
        "gate": FSRS_MIN_REVIEWS,
    }
    return result


@api.get("/progress/{subject}")
def subject_progress(subject: str) -> dict:
    if subject not in SUBJECTS:
        raise HTTPException(404, f"unknown subject '{subject}'")
    return subject_readiness(subject)


def _mock_json(exam_id: int) -> dict:
    try:
        exam = mock.view(exam_id)
    except KeyError as exc:
        raise HTTPException(404, "unknown exam") from exc
    for question in exam["questions"]:
        question["question"] = latexify(question["question"])
        question["steps"] = [latexify(step) for step in question.get("steps", [])]
    return exam


@api.get("/mock")
def list_mocks() -> dict:
    """The exams on offer, the one that is running, and earlier results."""
    return {
        "formats": [
            {
                "subject": key, "title": SUBJECTS[key].title,
                "questions": f.questions, "minutes": f.minutes,
            }
            for key, f in mock.FORMATS.items()
        ],
        "open": mock.open_exam(),
        "history": mock.history(),
    }


@api.post("/mock")
def start_mock(body: MockIn) -> dict:
    if body.subject not in mock.FORMATS:
        raise HTTPException(422, f"no mock exam for '{body.subject}'")
    if mock.open_exam() is not None:
        raise HTTPException(409, "another exam is still running")
    return _mock_json(mock.start(body.subject))


@api.get("/mock/{exam_id}")
def get_mock(exam_id: int) -> dict:
    return _mock_json(exam_id)


@api.post("/mock/{exam_id}/answers/{position}")
def answer_mock(exam_id: int, position: int, body: MockAnswerIn) -> dict:
    try:
        mock.save_answer(exam_id, position, body.choice, body.flagged, body.seconds)
    except KeyError as exc:
        raise HTTPException(404, "unknown question") from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except mock.ExamOver as exc:
        raise HTTPException(409, "this exam is over") from exc
    return {"ok": True}


@api.post("/mock/{exam_id}/finish")
def finish_mock(exam_id: int) -> dict:
    try:
        mock.finish(exam_id)
    except KeyError as exc:
        raise HTTPException(404, "unknown exam") from exc
    return _mock_json(exam_id)


app.include_router(api)

# Serve the built frontend if it exists. In development Vite serves it instead.
_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if _DIST.is_dir():
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="frontend")
