import { act, cleanup, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { useActiveElapsed } from "./useActiveElapsed";

let focused = true;

beforeEach(() => {
  focused = true;
  vi.useFakeTimers();
  vi.spyOn(document, "hasFocus").mockImplementation(() => focused);
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

const wait = (ms: number) => act(() => vi.advanceTimersByTime(ms));

it("counts while the page is in use", () => {
  const { result } = renderHook(() => useActiveElapsed(false));
  wait(5000);
  expect(result.current.read()).toBe(5000);
});

it("does not count while the page is in the background", () => {
  const { result } = renderHook(() => useActiveElapsed(false));
  wait(1000);
  focused = false;
  wait(60_000);
  focused = true;
  wait(1000);
  expect(result.current.read()).toBe(2000);
});

it("drops the time the laptop was asleep", () => {
  const { result } = renderHook(() => useActiveElapsed(false));
  wait(1000);
  vi.setSystemTime(Date.now() + 3_600_000);
  wait(1000);
  expect(result.current.read()).toBeLessThanOrEqual(2000);
});

it("stops while the feedback is shown and starts again from zero", () => {
  const { result, rerender } = renderHook(({ frozen }) => useActiveElapsed(frozen), {
    initialProps: { frozen: false },
  });
  wait(1000);
  rerender({ frozen: true });
  wait(30_000);
  act(() => result.current.reset());
  rerender({ frozen: false });
  wait(500);
  expect(result.current.read()).toBe(500);
});
