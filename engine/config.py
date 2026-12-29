"""Runtime configuration: all values overridable via environment variables."""
import os

TARGET_RETENTION: float = float(os.getenv("TARGET_RETENTION", "0.9"))

# Cap the first few review intervals to one day so a freshly seen concept is not
# pushed to an 8+ day gap before it is actually encoded.
EARLY_REINFORCEMENT_REPS: int = int(os.getenv("EARLY_REINFORCEMENT_REPS", "5"))

# Database location (gitignored; created on first seed).
DB_PATH: str = os.getenv("DB_PATH", "data/app.db")

# Where each subject's concept-graph seed JSON lives.
SUBJECTS_DIR: str = os.getenv("SUBJECTS_DIR", "data/subjects")

# A correct answer under FAST_MS is graded Easy, over SLOW_MS Hard, and Good in between.
# Generated problems need several steps of work, so they get wider thresholds than recall cards.
GRADE_FAST_MS: int = int(os.getenv("GRADE_FAST_MS", "8000"))
GRADE_SLOW_MS: int = int(os.getenv("GRADE_SLOW_MS", "30000"))
# Response time only counts at the `solo` stage, because with a solution on screen it says
# nothing. 300s is slow even for the exam, which allows about 360s a question.
GRADE_FAST_MS_GEN: int = int(os.getenv("GRADE_FAST_MS_GEN", "60000"))
GRADE_SLOW_MS_GEN: int = int(os.getenv("GRADE_SLOW_MS_GEN", "300000"))

# A concept is "mastered" at MASTERY_THRESHOLD, measured over the last MASTERY_ACCURACY_WINDOW
# answers. Full confidence takes MASTERY_TARGET_REPS unaided reviews.
MASTERY_TARGET_REPS: int = int(os.getenv("MASTERY_TARGET_REPS", "6"))
MASTERY_THRESHOLD: float = float(os.getenv("MASTERY_THRESHOLD", "0.85"))
MASTERY_ACCURACY_WINDOW: int = int(os.getenv("MASTERY_ACCURACY_WINDOW", "20"))

# Every concept shows at least this much progress, so a new subject does not start at 0%. The
# mastered count does not use it.
ENDOWED_BASELINE: float = float(os.getenv("ENDOWED_BASELINE", "0.1"))

# The learner's time zone. A named zone instead of a UTC offset, so daylight saving is handled.
STUDY_TIMEZONE: str = os.getenv("STUDY_TIMEZONE", "America/Chicago")

# The hour a new study day starts. Answers after midnight count for the day before.
DAY_ROLLOVER_HOUR: int = int(os.getenv("DAY_ROLLOVER_HOUR", "3"))

# Streak freeze: one earned per this many distinct study days; each earned freeze
# silently bridges one missed day so a single slip never resets the streak.
STREAK_FREEZE_EARN_DAYS: int = int(os.getenv("STREAK_FREEZE_EARN_DAYS", "5"))

# A concept with at least this many lapses is a "leech"; surfaced for special
# attention (a mnemonic / reformulation) since it is eating disproportionate effort.
LEECH_LAPSES: int = int(os.getenv("LEECH_LAPSES", "4"))

# Fatigue guard: if accuracy over the last FATIGUE_WINDOW answers drops below
# FATIGUE_THRESHOLD, suggest ending the session (quality over grind).
FATIGUE_WINDOW: int = int(os.getenv("FATIGUE_WINDOW", "5"))
FATIGUE_THRESHOLD: float = float(os.getenv("FATIGUE_THRESHOLD", "0.4"))

# A missed concept comes back this many items later in the same session.
RETRY_GAP: int = int(os.getenv("RETRY_GAP", "3"))

# Below this mastery a concept counts as not learned yet, and the UI opens its explanation
# first.
COLD_START_MASTERY: float = float(os.getenv("COLD_START_MASTERY", "0.5"))

# Longest time one answer can record. A tab left open once logged a 43 hour answer.
MAX_ANSWER_MS: int = int(os.getenv("MAX_ANSWER_MS", str(20 * 60 * 1000)))

# Exam P question-pace target (seconds): the on-screen timer turns amber past this.
# 180s is a tighter practice pace than the real SOA exam (~6 min/question).
EXAM_TIMER_TARGET_S: int = int(os.getenv("EXAM_TIMER_TARGET_S", "180"))

# Daily-goal target: items answered per day that fills the progress ring and keeps
# the streak alive. Small enough to hit on a busy day (habit > heroics).
DAILY_GOAL: int = int(os.getenv("DAILY_GOAL", "20"))

# Most new concepts per day. Each one turns into several reviews, so too many at once floods the
# following days.
NEW_PER_DAY: int = int(os.getenv("NEW_PER_DAY", "8"))

# What readiness is measured against. The SOA passes Exam P at 6 out of 10 but does not publish
# the raw score needed, so this includes a margin.
EXAM_QUESTIONS: int = int(os.getenv("EXAM_QUESTIONS", "30"))
EXAM_PASS_MARK: int = int(os.getenv("EXAM_PASS_MARK", "21"))
EXAM_TARGET_MARGIN: int = int(os.getenv("EXAM_TARGET_MARGIN", "4"))
# Five options, so a blind guess is right one time in five.
EXAM_GUESS_P: float = float(os.getenv("EXAM_GUESS_P", "0.2"))

# A concept this far above the bar is not reviewed until its mastery decays again. Resting stops
# in the last REST_STOP_DAYS before the exam.
REST_MASTERY: float = float(os.getenv("REST_MASTERY", "0.92"))
REST_STOP_DAYS: int = int(os.getenv("REST_STOP_DAYS", "10"))

# Unaided accuracy the plan assumes. New concepts stop while recent accuracy is below it, except
# close to the coverage deadline.
ACCURACY_FLOOR: float = float(os.getenv("ACCURACY_FLOOR", "0.80"))

# Concepts that others build on need higher accuracy: 0.80 for one nothing depends on, up to
# 0.92.
PREREQ_ACCURACY_BONUS: float = float(os.getenv("PREREQ_ACCURACY_BONUS", "0.12"))
PREREQ_REACH_SATURATION: int = int(os.getenv("PREREQ_REACH_SATURATION", "4"))

# Teaching stages. STUCK_MISSES misses in a row, or STUCK_MIN_REPS reviews with stability still
# under STUCK_STABILITY_DAYS, sends a concept back to the worked solution. MAX_CONSECUTIVE_STUDY
# limits how many times in a row that happens. TEACHING_WINDOW is how many recent attempts are
# looked at.
STUCK_MISSES: int = int(os.getenv("STUCK_MISSES", "3"))
STUCK_MIN_REPS: int = int(os.getenv("STUCK_MIN_REPS", "8"))
STUCK_STABILITY_DAYS: float = float(os.getenv("STUCK_STABILITY_DAYS", "1.0"))
MAX_CONSECUTIVE_STUDY: int = int(os.getenv("MAX_CONSECUTIVE_STUDY", "3"))
TEACHING_WINDOW: int = int(os.getenv("TEACHING_WINDOW", "8"))
# Moving up a stage uses the concept's own accuracy bar, measured at its current stage over this
# many attempts.
PAIRED_PROMOTE_WINDOW: int = int(os.getenv("PAIRED_PROMOTE_WINDOW", "4"))

# A concept is reported as a slog when it takes much longer than the subject's median. This is
# only a report and does not affect scheduling.
SLOG_MULTIPLE: float = float(os.getenv("SLOG_MULTIPLE", "1.5"))
SLOG_MIN_SAMPLES: int = int(os.getenv("SLOG_MIN_SAMPLES", "3"))

# Within this many days of the coverage deadline, new concepts open even if accuracy is low.
COVERAGE_BACKSTOP_DAYS: int = int(os.getenv("COVERAGE_BACKSTOP_DAYS", "14"))

# When recent accuracy is this high and the day's reviews are done, new concepts open early, up
# to the daily cap.
AHEAD_ACCURACY: float = float(os.getenv("AHEAD_ACCURACY", "0.9"))
AHEAD_WINDOW: int = int(os.getenv("AHEAD_WINDOW", "20"))

# Every concept should be introduced this many days before the exam, so there is time to review
# it.
CONSOLIDATION_DAYS: int = int(os.getenv("CONSOLIDATION_DAYS", "40"))

# Over the last EXAM_TAPER_DAYS the target retention rises to EXAM_PEAK_RETENTION, and no review
# is scheduled after the exam.
EXAM_TAPER_DAYS: int = int(os.getenv("EXAM_TAPER_DAYS", "30"))
EXAM_PEAK_RETENTION: float = float(os.getenv("EXAM_PEAK_RETENTION", "0.96"))

# Generated problems are always free response, because options let you work backwards to the
# answer. Recall cards keep their options, since typed text cannot be graded fairly.

# Accuracy over multiple choice answers is corrected for guessing. See `dao` for the formula.
DEGUESS_HISTORY: bool = os.getenv("DEGUESS_HISTORY", "1") != "0"

# Relative tolerance for typed numbers. The key is rounded to three decimals, so 0.42 should be
# accepted for 0.424.
TYPED_REL_TOLERANCE: float = float(os.getenv("TYPED_REL_TOLERANCE", "0.01"))

# In mixed sessions, a concept from the subject just studied is ranked lower. Sessions start and
# end with a few items you are likely to get right.
INTERLEAVE_PENALTY: float = float(os.getenv("INTERLEAVE_PENALTY", "0.5"))
GLOBAL_WARMUP: int = int(os.getenv("GLOBAL_WARMUP", "2"))
GLOBAL_COOLDOWN: int = int(os.getenv("GLOBAL_COOLDOWN", "2"))

# Personal FSRS fit: re-fitting the 21 FSRS weights to the learner's own review
# log needs enough data to beat the population defaults it starts from.
FSRS_MIN_REVIEWS: int = int(os.getenv("FSRS_MIN_REVIEWS", "400"))

# The knowledge tracing model is only used once there are enough graded answers and its
# validation AUC is above this.
DKT_MIN_INTERACTIONS: int = int(os.getenv("DKT_MIN_INTERACTIONS", "300"))
DKT_MIN_AUC: float = float(os.getenv("DKT_MIN_AUC", "0.70"))

# The study gate blocks the desktop until DAILY_GOAL correct answers are done.
GATE_SUBJECT: str = os.getenv("GATE_SUBJECT", "examp")
# Emergency bails, rationed over a trailing window so a genuine emergency has an
# answer that is not "uninstall the gate", while staying too scarce to spend idly.
GATE_BAIL_RATION: int = int(os.getenv("GATE_BAIL_RATION", "3"))
GATE_BAIL_WINDOW_DAYS: int = int(os.getenv("GATE_BAIL_WINDOW_DAYS", "30"))
# How often the systemd timer checks, in minutes. The gate opens at most once a day, so hourly
# is enough.
GATE_WATCHDOG_MIN: int = int(os.getenv("GATE_WATCHDOG_MIN", "60"))
# Exam eve: the gate falls silent from this local hour the day before the exam so
# the learner sleeps and sits it, and retires permanently once the exam has passed.
GATE_EVE_HOUR: int = int(os.getenv("GATE_EVE_HOUR", "22"))
# If the gate stops responding for this many seconds it kills itself, so the keyboard is never
# left locked.
GATE_DEADMAN_SEC: int = int(os.getenv("GATE_DEADMAN_SEC", "20"))
# The gate runs its own uvicorn on a private port so it never collides with the
# normal `python -m engine.cli.app` on 8000.
GATE_PORT: int = int(os.getenv("GATE_PORT", "8765"))
