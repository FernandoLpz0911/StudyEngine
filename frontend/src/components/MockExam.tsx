import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../api";
import type { FinishedMock, Mock, MockList, MockQuestion, RunningMock } from "../types";
import MathText from "./Math";
import "./MockExam.css";

const LETTERS = ["A", "B", "C", "D", "E"];

function clock(seconds: number): string {
  const pad = (n: number) => n.toString().padStart(2, "0");
  const minutes = Math.floor(seconds / 60);
  return `${Math.floor(minutes / 60)}:${pad(minutes % 60)}:${pad(seconds % 60)}`;
}

const day = (iso: string) => new Date(iso).toLocaleDateString(undefined, { dateStyle: "medium" });

export default function MockExam() {
  const [exam, setExam] = useState<Mock | null>(null);
  const [list, setList] = useState<MockList | null>(null);
  const [error, setError] = useState("");

  const open = useCallback(async (request: Promise<Mock>) => {
    try {
      setExam(await request);
      setError("");
      window.scrollTo(0, 0);
    } catch {
      setError("The exam could not be loaded. Check that the app is running and try again.");
    }
  }, []);

  const showList = useCallback(async () => {
    setExam(null);
    try {
      const found = await api.mocks();
      setList(found);
      setError("");
      return found;
    } catch {
      setError("The exams could not be loaded. Check that the app is running and reload.");
    }
  }, []);

  // An exam that is still running opens by itself, so a refresh goes straight back to it.
  useEffect(() => {
    showList().then((found) => {
      if (found?.open != null) open(api.mock(found.open));
    });
  }, [open, showList]);

  return (
    <div className="mock">
      {error && <p className="error" role="alert">{error}</p>}
      {exam === null && list && <Start list={list} onOpen={open} />}
      {exam && !exam.finished && <Running key={exam.id} exam={exam} onOpen={open} />}
      {exam?.finished && <Result exam={exam} onBack={showList} />}
    </div>
  );
}

type Open = (request: Promise<Mock>) => Promise<void>;

function Start({ list, onOpen }: { list: MockList; onOpen: Open }) {
  return (
    <>
      <h2>Mock exam</h2>
      <p className="muted">
        The same number of questions, topics and minutes as the real exam. The clock cannot be paused, but
        your answers are saved if you close the page.
      </p>
      <div className="mock-formats">
        {list.formats.map((f) => (
          <section key={f.subject} className="mock-card">
            <h3>{f.title}</h3>
            <p className="muted">
              {f.questions} questions, {f.minutes / 60} hours, five options
            </p>
            <button className="btn" onClick={() => onOpen(api.startMock(f.subject))}>
              Start
            </button>
          </section>
        ))}
      </div>
      {list.history.length > 0 && (
        <>
          <h3>Earlier exams</h3>
          <ul className="mock-history">
            {list.history.map((past) => (
              <li key={past.id}>
                <button onClick={() => onOpen(api.mock(past.id))}>
                  <span>{list.formats.find((f) => f.subject === past.subject)?.title ?? past.subject}</span>
                  <span className="muted">{day(past.started_at)}</span>
                  <strong>{past.score} of {past.total}</strong>
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </>
  );
}

function Running({ exam, onOpen }: { exam: RunningMock; onOpen: Open }) {
  const [questions, setQuestions] = useState(exam.questions);
  const [current, setCurrent] = useState(() => {
    const first = exam.questions.findIndex((q) => q.choice === null);
    return first < 0 ? 0 : first;
  });
  const [left, setLeft] = useState(exam.seconds_left);
  const [confirming, setConfirming] = useState(false);
  const [unsaved, setUnsaved] = useState<number[]>([]);
  const opened = useRef(Date.now());

  const finish = useCallback(() => onOpen(api.finishMock(exam.id)), [exam.id, onOpen]);

  useEffect(() => {
    const end = Date.now() + exam.seconds_left * 1000;
    const timer = setInterval(() => {
      const seconds = Math.max(0, Math.round((end - Date.now()) / 1000));
      setLeft(seconds);
      if (seconds === 0) {
        clearInterval(timer);
        finish();
      }
    }, 500);
    return () => clearInterval(timer);
  }, [exam.seconds_left, finish]);

  /** Saves the question together with the time since it was opened. */
  const save = async (question: MockQuestion) => {
    const { position, choice } = question;
    const seconds = Math.round((Date.now() - opened.current) / 1000);
    opened.current = Date.now();
    setQuestions((all) => all.map((q) => (q.position === position ? question : q)));
    try {
      await api.answerMock(exam.id, position, { choice, flagged: Boolean(question.flagged), seconds });
      setUnsaved((all) => all.filter((p) => p !== position));
    } catch {
      setUnsaved((all) => [...new Set([...all, position])]);
    }
  };

  const question = questions[current];
  const go = (position: number) => {
    save(question);
    setCurrent(position);
    setConfirming(false);
  };

  const retry = () => unsaved.forEach((position) => save(questions[position]));
  const blank = questions.filter((q) => q.choice === null).length;

  return (
    <>
      <div className="mock-bar">
        <strong>Question {current + 1} of {questions.length}</strong>
        <span className={left <= 600 ? "mock-clock low" : "mock-clock"} role="timer">{clock(left)}</span>
      </div>
      {unsaved.length > 0 && (
        <p className="error" role="alert">
          {unsaved.length === 1 ? "One answer is" : `${unsaved.length} answers are`} not saved.{" "}
          <button className="btn ghost" onClick={retry}>Try again</button>
        </p>
      )}

      <div className="question"><MathText>{question.question}</MathText></div>
      <fieldset className="mock-options">
        <legend className="sr-only">Options</legend>
        {question.options.map((option, i) => (
          <label key={i} className={question.choice === i ? "choice selected" : "choice"}>
            <input
              type="radio"
              name={`question-${current}`}
              checked={question.choice === i}
              onChange={() => save({ ...question, choice: i })}
            />
            <span className="mock-letter">{LETTERS[i]}</span> {option}
          </label>
        ))}
      </fieldset>

      <div className="mock-actions">
        <button className="btn ghost" disabled={current === 0} onClick={() => go(current - 1)}>Previous</button>
        <button
          className="btn ghost"
          aria-pressed={Boolean(question.flagged)}
          onClick={() => save({ ...question, flagged: !question.flagged })}
        >
          {question.flagged ? "Remove flag" : "Flag for later"}
        </button>
        <button className="btn" disabled={current === questions.length - 1} onClick={() => go(current + 1)}>
          Next
        </button>
      </div>

      <nav className="mock-grid" aria-label="Questions">
        {questions.map((q) => {
          const state = [q.choice === null ? "not answered" : "answered", q.flagged ? "flagged" : ""];
          return (
            <button
              key={q.position}
              className={`${q.choice === null ? "" : "answered"} ${q.flagged ? "flagged" : ""}`}
              aria-current={q.position === current}
              aria-label={`Question ${q.position + 1}, ${state.filter(Boolean).join(", ")}`}
              onClick={() => go(q.position)}
            >
              {q.position + 1}
            </button>
          );
        })}
      </nav>

      {confirming ? (
        <div className="mock-card" role="alertdialog" aria-label="Finish the exam">
          <p>
            {blank === 0
              ? "You answered every question. Finish now?"
              : `${blank} ${blank === 1 ? "question has" : "questions have"} no answer. A wrong answer costs nothing, so a guess is worth it.`}
          </p>
          <div className="mock-actions">
            <button className="btn ghost" onClick={() => setConfirming(false)}>Keep working</button>
            <button className="btn" onClick={async () => { await save(question); await finish(); }}>
              Finish and see my score
            </button>
          </div>
        </div>
      ) : (
        <button className="btn ghost" onClick={() => setConfirming(true)}>Finish exam</button>
      )}
    </>
  );
}

function Result({ exam, onBack }: { exam: FinishedMock; onBack: () => void }) {
  const [onlyMissed, setOnlyMissed] = useState(true);
  const shown = exam.questions.filter((q) => !onlyMissed || q.choice !== q.correct);
  const gap = exam.score - exam.projected;
  return (
    <>
      <h2>{exam.score} of {exam.total}</h2>
      <p>
        {exam.score >= exam.goal
          ? `That reaches your goal of ${exam.goal}.`
          : `Your goal is ${exam.goal}, so ${exam.goal - exam.score} more to go.`}{" "}
        You used {exam.minutes_used} minutes and answered {exam.answered} questions.
      </p>
      <p className="muted">
        StudyEngine expected {exam.projected.toFixed(1)}.{" "}
        {exam.answered < exam.total
          ? "Answer every question next time to see whether that holds up."
          : Math.abs(gap) <= 3
          ? "That is close, so the projected score looks about right."
          : gap > 0
            ? "You did better than your study history suggests."
            : "Your study history looked better than this exam, so trust the exam."}{" "}
        The goal is this app's own. The SOA does not publish how many right answers you need.
      </p>

      <h3>By topic</h3>
      <ul className="mock-topics">
        {exam.categories.map((c) => (
          <li key={c.name}>
            <span>{c.name}</span>
            <span className="bar"><span className="bar-fill" style={{ width: `${(100 * c.right) / c.total}%` }} /></span>
            <strong>{c.right} of {c.total}</strong>
          </li>
        ))}
      </ul>

      <div className="mock-bar">
        <h3>Questions</h3>
        <label><input type="checkbox" checked={onlyMissed} onChange={() => setOnlyMissed(!onlyMissed)} /> Only the ones I missed</label>
      </div>
      {shown.length === 0 && <p>You got every question right.</p>}
      {shown.map((q) => (
        <section key={q.position} className="mock-card">
          <p className="muted small">
            Question {q.position + 1}, {q.concept_name}, {clock(q.seconds ?? 0)}
          </p>
          <div className="question"><MathText>{q.question}</MathText></div>
          <p>
            {q.choice === null
              ? "You left this blank."
              : `You chose ${LETTERS[q.choice]}, ${q.options[q.choice]}.`}{" "}
            {q.choice === q.correct
              ? "That is right."
              : `The answer is ${LETTERS[q.correct!]}, ${q.options[q.correct!]}.`}
          </p>
          <details>
            <summary>Worked solution</summary>
            <ol className="steps">
              {q.steps.map((step, i) => <li key={i}><MathText>{step}</MathText></li>)}
            </ol>
          </details>
        </section>
      ))}
      <button className="btn" onClick={onBack}>Back to mock exams</button>
    </>
  );
}
