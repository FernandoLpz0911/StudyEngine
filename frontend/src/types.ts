export interface Subject {
  key: string;
  title: string;
  blurb: string;
}

export interface Profile {
  xp: number;
  level: number;
  xp_into_level: number;
  xp_for_next: number;
  streak_days: number;
  studied_today: boolean;
  answered_today: number;
  daily_goal: number;
  due_count: number;
  freezes: number;
}

export interface Achievement {
  id: string;
  name: string;
  desc: string;
  earned: boolean;
  progress: number;
  progress_text: string;
}

export interface Setting {
  key: string;
  value: number;
  default: number;
  description: string;
}

export interface DailyQuest {
  id: string;
  name: string;
  desc: string;
  target: number;
  progress: number;
  done: boolean;
  bonus_xp: number;
}

export interface UserCard {
  id: string;
  subject: string;
  question: string;
  answer: string;
  distractors: string[];
}

export interface Bests {
  fastest_ms: number | null;
  best_day: number;
  longest_run: number;
}

export interface Leech {
  id: string;
  name: string;
  subject: string;
  lapses: number;
}

export interface Me extends Profile {
  achievements: Achievement[];
  bests: Bests;
  leeches: Leech[];
  heatmap: string[];
}

export interface SessionSummary extends Profile {
  answered: number;
  correct: number;
  accuracy: number;
  best_streak: number;
  xp_gained: number;
}

export interface NextItem {
  done: boolean;
  item_id?: number;
  concept_id?: string;
  concept_name?: string;
  subject?: string;
  reason?: string;
  mode?: string;
  input_mode?: "typed" | "choices";
  question?: string;
  choices?: string[];
  note?: string | null;
  theory?: string | null;
  cold?: boolean;
  leech?: boolean;
  lapses?: number;
  /** Teaching stage: "study" shows this problem's own solution before answering,
   *  "paired" shows a solved sibling problem, "solo" shows nothing. */
  stage?: "study" | "paired" | "solo";
  /** Plottable distribution family this concept is about, if any. */
  distribution?: string | null;
  example?: string[];
  example_statement?: string;
  summary?: SessionSummary;
}

export interface AnswerResult {
  is_correct: boolean;
  correct_answer: string;
  grade: number;
  label: string;
  steps: string[];
  reward: string;
  records: string[];
  combo_break: string;
  streak: number;
  combo: string;
  xp_gained: number;
  next_review_days: number | null;
  theory?: string | null;
  why_wrong?: string;
  fatigued?: boolean;
  ask_mnemonic: boolean;
  /** Ask which solution step first went wrong — a miss on unscaffolded work. */
  ask_reflection: boolean;
  stage: "study" | "paired" | "solo";
  /** The explanation was opened before answering: no readiness credit, no XP. */
  aided: boolean;
  distribution?: string | null;
  distribution_params?: Record<string, number>;
  item_id: number;
}

export interface DistParam {
  name: string;
  label: string;
  min: number;
  max: number;
  step: number;
  default: number;
  /** What moving this slider does to the shape. */
  effect: string;
}

export interface DistRelated {
  key: string;
  note: string;
}

export interface DistFamily {
  key: string;
  name: string;
  kind: "continuous" | "discrete";
  blurb: string;
  /** The situation this distribution is. */
  models: string;
  examples: string[];
  /** The phrase in a problem that gives it away. */
  tell: string;
  caution: string;
  /** Not named by the Exam P syllabus and absent from every official sample question. */
  off_syllabus: boolean;
  related: DistRelated[];
  params: DistParam[];
}

export interface Curve {
  key: string;
  name: string;
  kind: "continuous" | "discrete";
  params: Record<string, number>;
  xs: number[];
  ys: number[];
  mean: number | null;
  variance: number | null;
  shaded_prob: number | null;
  lo: number | null;
  hi: number | null;
}

export interface ConceptAscent {
  concept_id: string;
  name: string;
  stage: "study" | "paired" | "solo";
  ascent: number;
  accuracy: number | null;
  required: number;
}

export interface SubjectAscent {
  subject: string;
  ascent: number;
  at_study: number;
  at_paired: number;
  at_solo: number;
  concepts: ConceptAscent[];
}

export interface SlogRow {
  concept_id: string;
  name: string;
  understand_s: number | null;
  solve_s: number | null;
  slow_to_understand: boolean;
  slow_to_solve: boolean;
}

export interface ConceptRow {
  id: string;
  name: string;
  mode: string;
  mastery: number;
  displayed: number;
  reps: number;
  due: boolean;
}

export interface SubjectProgress {
  subject: string;
  domain: string | null;
  readiness: number;
  n_concepts: number;
  seen: number;
  mastered: number;
  due: number;
  answered: number;
  accuracy: number;
  exam_date: string | null;
  days_left: number | null;
  pace_new_per_day: number | null;
  concepts: ConceptRow[];
}

export interface Progress {
  combined_readiness: number;
  subjects: SubjectProgress[];
  dkt: { active: boolean; answered: number; gate: number };
  fsrs_fit: { fitted: boolean; reviews: number; gate: number };
}

export interface GateStatus {
  is_open: boolean;
  reason: "paid" | "bailed" | "retired" | "exam_eve" | "closed";
  subject: string;
  quota: number;
  correct: number;
  remaining: number;
  bails_left: number;
  bails_ration: number;
  exam_date: string | null;
  days_left: number | null;
  concepts_total: number;
  concepts_seen: number;
  coverage_on_track: boolean;
  projected_score: number;
  questions_total: number;
  pass_mark: number;
  ready_target: number;
  projection_passing: boolean;
}
