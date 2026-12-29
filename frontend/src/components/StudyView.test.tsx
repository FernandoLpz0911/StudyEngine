import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { api } from "../api";
import type { AnswerResult, NextItem, Profile } from "../types";
import StudyView from "./StudyView";

const ITEM: NextItem = {
  done: false,
  item_id: 7,
  concept_id: "databases.keys",
  concept_name: "Candidate keys",
  subject: "databases",
  stage: "solo",
  input_mode: "choices",
  question: "Which set is a key?",
  choices: ["AB", "BC", "CD", "AD"],
  theory: "A key determines every attribute.",
};

const RESULT: AnswerResult = {
  is_correct: false,
  correct_answer: "AB",
  grade: 1,
  label: "Again",
  steps: ["Find the closure of AB.", "It covers every attribute."],
  reward: "",
  records: [],
  combo_break: "",
  streak: 0,
  combo: "",
  xp_gained: 0,
  next_review_days: 1,
  ask_mnemonic: false,
  ask_reflection: false,
  stage: "solo",
  aided: false,
  item_id: 7,
};

const PROFILE: Profile = {
  xp: 10, level: 1, xp_into_level: 10, xp_for_next: 100, streak_days: 2, studied_today: true,
  answered_today: 1, daily_goal: 10, due_count: 3, freezes: 0,
};

const answered = () => vi.mocked(api.answer).mock.calls.map((call) => call[2]);
const press = (key: string, init = {}) => fireEvent.keyDown(document.body, { key, ...init });

async function open(item: Partial<NextItem> = {}, result: Partial<AnswerResult> = {}) {
  vi.spyOn(api, "next").mockResolvedValue({ ...ITEM, ...item });
  vi.spyOn(api, "answer").mockResolvedValue({ ...RESULT, ...result });
  render(<StudyView />);
  await screen.findByText("Which set is a key?");
}

beforeEach(() => {
  localStorage.clear();
  vi.spyOn(api, "subjects").mockResolvedValue([]);
  vi.spyOn(api, "stats").mockResolvedValue(PROFILE);
  vi.spyOn(api, "reflect").mockResolvedValue({ ok: true });
  vi.spyOn(api, "startSession").mockResolvedValue({
    session_id: 1, scope: "global", dkt_active: false,
  });
});

afterEach(cleanup);

it.each([["b", "BC"], ["4", "AD"]])("key %s picks a choice", async (key, choice) => {
  await open();
  press(key);
  expect((await screen.findByRole("status")).textContent).toContain("Incorrect; AB");
  expect(answered()).toEqual([choice]);
});

it("sends one answer when a key is pressed twice", async () => {
  await open();
  press("a");
  press("b");
  await screen.findByRole("status");
  expect(answered()).toEqual(["AB"]);
});

it("does not treat copying the question as an answer", async () => {
  await open();
  press("c", { ctrlKey: true });
  press("c", { metaKey: true });
  expect(answered()).toEqual([]);
});

it("Enter on a focused button presses that button", async () => {
  vi.spyOn(api, "suspendConcept").mockResolvedValue({ ok: true });
  await open();
  press("a");
  (await screen.findByRole("button", { name: "I know this" })).focus();
  await userEvent.keyboard("{Enter}");
  await waitFor(() => expect(screen.queryByRole("status")).toBeNull());
  expect(api.suspendConcept).toHaveBeenCalledWith("databases.keys");
  expect(api.next).toHaveBeenCalledTimes(2);
});

it("waits for the step that went wrong before moving on", async () => {
  await open({}, { ask_reflection: true });
  press("a");
  const next = await screen.findByRole<HTMLButtonElement>("button", { name: "Next →" });
  press("Enter");
  expect(next.disabled).toBe(true);
  expect(api.next).toHaveBeenCalledTimes(1);

  await userEvent.click(screen.getByRole("button", { name: "2" }));
  expect(api.reflect).toHaveBeenCalledWith(7, "databases.keys", 1);
  expect(next.disabled).toBe(false);
});

it("marks the answer as aided only after confirming", async () => {
  await open();
  await userEvent.click(screen.getByRole("button", { name: /I need the explanation/ }));
  expect(screen.queryByText("A key determines every attribute.")).toBeNull();
  await userEvent.click(screen.getByRole("button", { name: "Yes, I'm certain" }));
  await screen.findByText("A key determines every attribute.");
  press("a");
  await screen.findByRole("status");
  expect(vi.mocked(api.answer).mock.calls[0][4]).toBe(true);
});

it("sends a typed answer trimmed, and never a blank one", async () => {
  await open({ input_mode: "typed", choices: undefined });
  const box = screen.getByLabelText("Your answer");
  await userEvent.type(box, "   {Enter}");
  expect(answered()).toEqual([]);
  await userEvent.type(box, "0.25 {Enter}");
  await screen.findByRole("status");
  expect(answered()).toEqual(["0.25"]);
});

it("shows the next question by itself after a correct answer", async () => {
  await open({}, { is_correct: true });
  press("a");
  await screen.findByRole("status");
  await waitFor(() => expect(api.next).toHaveBeenCalledTimes(2), { timeout: 2500 });
});

it("starts a new session when the server has forgotten this one", async () => {
  await open();
  vi.mocked(api.next).mockRejectedValueOnce(new Error("GET /session/1/next → 404"));
  press("a");
  await userEvent.click(await screen.findByRole("button", { name: "Next →" }));
  await waitFor(() => expect(api.startSession).toHaveBeenCalledTimes(2));
  expect(screen.queryByText(/Backend error/)).toBeNull();
});
