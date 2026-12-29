import { act, cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { api } from "../api";
import type { FinishedMock, RunningMock } from "../types";
import MockExam from "./MockExam";

const question = (position: number, choice: number | null = null) => ({
  position, choice, question: `Question text ${position}`, flagged: 0, steps: [],
  options: ["1", "2", "3", "4", "5"],
});

const RUNNING: RunningMock = {
  id: 3, subject: "examp", finished: false, seconds_left: 5400,
  questions: [question(0, 1), question(1), question(2)],
};

const FINISHED: FinishedMock = {
  id: 3, subject: "examp", finished: true, started_at: "2027-01-09T15:00:00Z",
  score: 1, answered: 2, total: 3, goal: 21, projected: 2.5, minutes_used: 12,
  categories: [{ name: "General probability", right: 1, total: 3 }],
  questions: [
    { ...question(0, 1), correct: 1, concept_name: "Bayes", steps: ["Step one"] },
    { ...question(1, 0), correct: 2, concept_name: "Counting", steps: ["Step one"] },
    { ...question(2), correct: 4, concept_name: "Poisson", steps: ["Step one"] },
  ],
};

beforeEach(() => {
  vi.spyOn(window, "scrollTo").mockImplementation(() => {});
  vi.spyOn(api, "mocks").mockResolvedValue({
    formats: [{ subject: "examp", title: "Exam P", questions: 30, minutes: 180 }],
    open: 3,
    history: [],
  });
  vi.spyOn(api, "mock").mockResolvedValue(RUNNING);
  vi.spyOn(api, "answerMock").mockResolvedValue({ ok: true });
  vi.spyOn(api, "finishMock").mockResolvedValue(FINISHED);
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

it("goes back to a running exam at the first blank question", async () => {
  render(<MockExam />);
  await screen.findByText("Question text 1");
  expect(screen.getByRole("timer").textContent).toBe("1:30:00");
  await userEvent.click(screen.getByRole("radio", { name: /C/ }));
  expect(api.answerMock).toHaveBeenCalledWith(3, 1, expect.objectContaining({ choice: 2 }));
});

it("says when an answer was not saved and can try again", async () => {
  vi.mocked(api.answerMock).mockRejectedValueOnce(new Error("offline"));
  render(<MockExam />);
  await screen.findByText("Question text 1");
  await userEvent.click(screen.getByRole("radio", { name: /A/ }));
  await userEvent.click(await screen.findByRole("button", { name: "Try again" }));
  expect(screen.queryByRole("alert")).toBeNull();
  expect(vi.mocked(api.answerMock).mock.lastCall?.[2].choice).toBe(0);
});

it("asks before finishing with blanks, then shows what was missed", async () => {
  render(<MockExam />);
  await screen.findByText("Question text 1");
  await userEvent.click(screen.getByRole("button", { name: "Finish exam" }));
  screen.getByText(/2 questions have no answer/);
  await userEvent.click(screen.getByRole("button", { name: /see my score/ }));
  await screen.findByText("1 of 3", { selector: "h2" });
  expect(screen.queryByText("Question text 0")).toBeNull();
  screen.getByText(/You chose A, 1. The answer is C, 3./);
  screen.getByText(/You left this blank. The answer is E, 5./);
});

it("finishes by itself when the time is up", async () => {
  vi.mocked(api.mock).mockResolvedValue({ ...RUNNING, seconds_left: 2 });
  vi.useFakeTimers();
  render(<MockExam />);
  await act(() => vi.advanceTimersByTimeAsync(0));
  await act(() => vi.advanceTimersByTimeAsync(3000));
  expect(api.finishMock).toHaveBeenCalledOnce();
});
