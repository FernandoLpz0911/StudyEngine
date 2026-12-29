import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Time spent on the current question. Only counts while the page is visible and focused. It
 * keeps counting without any typing, because most of the work is on paper.
 */

// A tick longer than this means the laptop was asleep, so it is dropped.
const MAX_TICK_MS = 2000;
const TICK_MS = 250;

export function useActiveElapsed(frozen: boolean): {
  elapsedMs: number;
  read: () => number;
  reset: () => void;
} {
  const accumulated = useRef(0);
  const lastTick = useRef(Date.now());
  const [, forceRender] = useState(0);

  const engaged = () =>
    typeof document === "undefined" ||
    (document.visibilityState === "visible" && document.hasFocus());

  const settle = useCallback(() => {
    const now = Date.now();
    const delta = now - lastTick.current;
    lastTick.current = now;
    if (engaged() && delta > 0 && delta < MAX_TICK_MS) {
      accumulated.current += delta;
    }
  }, []);

  // Add the time so far before the page is hidden, and restart the clock when it is back.
  useEffect(() => {
    const onChange = () => settle();
    document.addEventListener("visibilitychange", onChange);
    window.addEventListener("blur", onChange);
    window.addEventListener("focus", onChange);
    return () => {
      document.removeEventListener("visibilitychange", onChange);
      window.removeEventListener("blur", onChange);
      window.removeEventListener("focus", onChange);
    };
  }, [settle]);

  useEffect(() => {
    if (frozen) return;
    lastTick.current = Date.now();
    const id = setInterval(() => {
      settle();
      forceRender((n) => n + 1);
    }, TICK_MS);
    return () => clearInterval(id);
  }, [frozen, settle]);

  const read = useCallback(() => {
    settle();
    return Math.round(accumulated.current);
  }, [settle]);

  const reset = useCallback(() => {
    accumulated.current = 0;
    lastTick.current = Date.now();
  }, []);

  return { elapsedMs: Math.round(accumulated.current), read, reset };
}
