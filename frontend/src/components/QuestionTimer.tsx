// Turns amber after 3 minutes. Keep in sync with EXAM_TIMER_TARGET_S in engine/config.py.
const TARGET_S = 180;

function fmt(s: number): string {
  const m = Math.floor(s / 60);
  const sec = s % 60;
  return `${m}:${sec.toString().padStart(2, "0")}`;
}

/** Question timer. It stops while the tab is hidden, like the time that gets graded. */
export default function QuestionTimer({ elapsedMs }: { elapsedMs: number }) {
  const elapsed = Math.max(0, Math.floor(elapsedMs / 1000));
  const over = elapsed >= TARGET_S;
  return (
    <span className={over ? "qtimer over" : "qtimer"} title="Exam P pace · target 3:00 of active time">
      {fmt(elapsed)}
    </span>
  );
}
