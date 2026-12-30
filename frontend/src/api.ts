/** Client for the StudyEngine FastAPI backend (proxied at /api by Vite). */
import type {
  AnswerResult,
  DailyQuest,
  GateStatus,
  Me,
  Mock,
  MockList,
  NextItem,
  Profile,
  Progress,
  Curve,
  DistFamily,
  Setting,
  SlogRow,
  Subject,
  SubjectAscent,
  SubjectProgress,
  UserCard,
} from "./types";

const BASE = "/api";

async function get<T>(path: string): Promise<T> {
  const resp = await fetch(`${BASE}${path}`);
  if (!resp.ok) throw new Error(`GET ${path} → ${resp.status}`);
  return resp.json() as Promise<T>;
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const resp = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!resp.ok) throw new Error(`POST ${path} → ${resp.status}`);
  return resp.json() as Promise<T>;
}

export const api = {
  subjects: () => get<Subject[]>("/subjects"),
  startSession: (scope: string) =>
    post<{ session_id: number; scope: string; dkt_active: boolean }>("/session", { scope }),
  next: (sessionId: number) => get<NextItem>(`/session/${sessionId}/next`),
  answer: (
    sessionId: number,
    itemId: number,
    answer: string,
    elapsedMs: number,
    aided = false,
  ) =>
    post<AnswerResult>("/answer", {
      aided,
      session_id: sessionId,
      item_id: itemId,
      answer,
      elapsed_ms: elapsedMs,
    }),
  mnemonic: (conceptId: string, text: string) =>
    post<{ ok: boolean }>("/mnemonic", { concept_id: conceptId, text }),
  ascent: (subject: string) => get<SubjectAscent>(`/ascent/${subject}`),
  distributions: () => get<DistFamily[]>("/distributions"),
  distribution: (
    key: string,
    params: Record<string, number>,
    range?: { lo: number; hi: number },
  ) => {
    const q = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) q.set(k, String(v));
    if (range) {
      q.set("lo", String(range.lo));
      q.set("hi", String(range.hi));
    }
    return get<Curve>(`/distributions/${key}?${q}`);
  },
  slogs: (subject: string) => get<SlogRow[]>(`/slogs/${subject}`),
  reflect: (itemId: number, conceptId: string, stepIndex: number | null) =>
    post<{ ok: boolean }>("/reflect", {
      item_id: itemId,
      concept_id: conceptId,
      step_index: stepIndex,
    }),
  stats: () => get<Profile>("/stats"),
  quests: () => get<DailyQuest[]>("/quests"),
  suspendConcept: (id: string) =>
    post<{ ok: boolean }>(`/concepts/${encodeURIComponent(id)}/suspend`, {}),
  buryConcept: (id: string) =>
    post<{ ok: boolean }>(`/concepts/${encodeURIComponent(id)}/bury`, {}),
  resumeConcept: (id: string) =>
    post<{ ok: boolean }>(`/concepts/${encodeURIComponent(id)}/resume`, {}),
  suspendedConcepts: () =>
    get<{ id: string; name: string; subject: string }[]>("/concepts/suspended"),
  settings: () => get<Setting[]>("/settings"),
  setExamDate: (subject: string, date: string | null) =>
    post<{ ok: boolean }>("/exam_date", { subject, date }),
  cards: () => get<UserCard[]>("/cards"),
  addCard: (card: {
    subject: string;
    question: string;
    answer: string;
    distractors: string[];
    theory?: string;
  }) => post<{ ok: boolean; concept_id: string }>("/cards", card),
  deleteCard: async (id: string): Promise<void> => {
    const resp = await fetch(`${BASE}/cards/${encodeURIComponent(id)}`, {
      method: "DELETE",
    });
    if (!resp.ok) throw new Error(`DELETE /cards/${id} → ${resp.status}`);
  },
  setSetting: (key: string, value: string) =>
    post<{ ok: boolean; settings: Setting[] }>("/settings", { key, value }),
  me: () => get<Me>("/me"),
  progress: () => get<Progress>("/progress"),
  subjectProgress: (subject: string) => get<SubjectProgress>(`/progress/${subject}`),
  mocks: () => get<MockList>("/mock"),
  mock: (id: number) => get<Mock>(`/mock/${id}`),
  startMock: (subject: string) => post<Mock>("/mock", { subject }),
  answerMock: (
    id: number,
    position: number,
    answer: { choice: number | null; flagged: boolean; seconds: number },
  ) => post<{ ok: boolean }>(`/mock/${id}/answers/${position}`, answer),
  finishMock: (id: number) => post<Mock>(`/mock/${id}/finish`, {}),
  gate: () => get<GateStatus>("/gate"),
  gateBail: () => post<GateStatus>("/gate/bail", {}),
};
