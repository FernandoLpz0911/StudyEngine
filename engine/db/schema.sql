CREATE TABLE IF NOT EXISTS concept (
    id              TEXT PRIMARY KEY,
    subject         TEXT NOT NULL,
    domain          TEXT,                   -- e.g. Actuarial / Mathematics / CS
    name            TEXT NOT NULL,
    category        TEXT,
    mode            TEXT NOT NULL,          -- 'generator' | 'recall'
    generator_json  TEXT,                   -- {kind, params} for generator concepts
    card_question   TEXT,                   -- recall prompt (objective, multiple-choice)
    card_answer     TEXT,                   -- the one correct option
    card_distractors TEXT,                  -- JSON array of wrong options
    card_explanations TEXT,                 -- JSON {distractor: why-it's-wrong}
    theory_md       TEXT,
    exam_weight     INTEGER NOT NULL DEFAULT 1,
    retired         INTEGER NOT NULL DEFAULT 0  -- no longer in its subject file
);

CREATE TABLE IF NOT EXISTS concept_prereq (
    concept_id  TEXT NOT NULL REFERENCES concept(id),
    prereq_id   TEXT NOT NULL REFERENCES concept(id),
    PRIMARY KEY (concept_id, prereq_id)
);

CREATE TABLE IF NOT EXISTS card_state (
    concept_id  TEXT PRIMARY KEY REFERENCES concept(id),
    stability   REAL,
    difficulty  REAL,
    last_review TEXT,
    due         TEXT,
    reps        INTEGER NOT NULL DEFAULT 0,
    lapses      INTEGER NOT NULL DEFAULT 0,
    step        INTEGER,
    state       TEXT NOT NULL DEFAULT 'learning'
);

CREATE TABLE IF NOT EXISTS session (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    subject     TEXT NOT NULL,
    started_at  TEXT NOT NULL,
    ended_at    TEXT
);

CREATE TABLE IF NOT EXISTS interaction (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id      INTEGER NOT NULL REFERENCES session(id),
    concept_id      TEXT NOT NULL REFERENCES concept(id),
    subject         TEXT NOT NULL,
    kind            TEXT NOT NULL,
    seed            INTEGER NOT NULL DEFAULT 0,
    params_json     TEXT NOT NULL DEFAULT '{}',
    correct_answer  TEXT,
    user_answer     TEXT,
    is_correct      INTEGER,
    grade           INTEGER,
    elapsed_ms      INTEGER,
    shown_at        TEXT NOT NULL,
    answered_at     TEXT,
    reason          TEXT,
    stage           TEXT NOT NULL DEFAULT 'solo', -- teaching stage: study|paired|solo
    choices_n       INTEGER NOT NULL DEFAULT 0,   -- options offered; 0 = free response
    dont_know       INTEGER NOT NULL DEFAULT 0,   -- learner declined to guess
    aided           INTEGER NOT NULL DEFAULT 0    -- explanation opened before answering
);

-- Which step of the worked solution the learner says they first went wrong at.
-- step_index is NULL for an explicit "not sure", which is a different (and more
-- informative) answer than not having been asked.
CREATE TABLE IF NOT EXISTS reflection (
    interaction_id  INTEGER PRIMARY KEY REFERENCES interaction(id),
    concept_id      TEXT NOT NULL REFERENCES concept(id),
    step_index      INTEGER,
    created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS setting (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pending_retry (
    concept_id  TEXT PRIMARY KEY REFERENCES concept(id),
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS concept_suppression (
    concept_id  TEXT PRIMARY KEY REFERENCES concept(id),
    until       TEXT,                   -- NULL: suspended indefinitely; else local ISO date
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS quest_log (
    day         TEXT NOT NULL,          -- local ISO date the quest was completed
    quest_id    TEXT NOT NULL,
    bonus_xp    INTEGER NOT NULL,
    PRIMARY KEY (day, quest_id)
);

CREATE TABLE IF NOT EXISTS mnemonic (
    concept_id  TEXT PRIMARY KEY REFERENCES concept(id),
    text        TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS gate_bail (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    bailed_at   TEXT NOT NULL,          -- UTC ISO timestamp the bail was spent
    day         TEXT NOT NULL           -- local ISO date the bail opened the gate for
);

CREATE TABLE IF NOT EXISTS gate_raise (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    raised_at   TEXT NOT NULL,          -- UTC ISO timestamp the gate came up
    day         TEXT NOT NULL           -- local ISO date it was raised for
);

CREATE INDEX IF NOT EXISTS idx_gate_raise_day ON gate_raise(day);

CREATE INDEX IF NOT EXISTS idx_concept_subject ON concept(subject);
CREATE INDEX IF NOT EXISTS idx_interaction_concept ON interaction(concept_id);
CREATE INDEX IF NOT EXISTS idx_interaction_answered ON interaction(answered_at);
CREATE INDEX IF NOT EXISTS idx_card_due ON card_state(due);

-- Mock exams keep their own answers. They check the projected score, so they do not feed it.
CREATE TABLE IF NOT EXISTS mock_exam (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    subject     TEXT NOT NULL,
    started_at  TEXT NOT NULL,          -- UTC
    ends_at     TEXT NOT NULL,          -- UTC, fixed at the start
    finished_at TEXT,
    projected   REAL NOT NULL           -- projected score when the exam started
);

CREATE TABLE IF NOT EXISTS mock_answer (
    exam_id     INTEGER NOT NULL REFERENCES mock_exam(id),
    position    INTEGER NOT NULL,
    concept_id  TEXT NOT NULL,
    category    TEXT NOT NULL,
    kind        TEXT NOT NULL,
    seed        INTEGER NOT NULL,
    question    TEXT NOT NULL,
    options     TEXT NOT NULL,          -- JSON array of five
    correct     INTEGER NOT NULL,       -- index into options
    steps       TEXT NOT NULL,          -- JSON array, the worked solution
    choice      INTEGER,                -- NULL until answered
    flagged     INTEGER NOT NULL DEFAULT 0,
    seconds     INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (exam_id, position)
);
