"""Load each subject's concept_graph.seed.json into SQLite.

A concept is either a generator, with a `generator` object {kind, params}, or a recall card,
with `card` {question, answer, distractors}.
"""
from __future__ import annotations

import json
from pathlib import Path

from engine.config import SUBJECTS_DIR
from engine.db.connection import get_connection, init_db
from engine.db.dao import USER_CARD_PREFIX


def load_subject(subject: str, seed_path: Path | None = None) -> int:
    """Insert/replace one subject's concepts. Returns the number of concepts loaded."""
    path = seed_path or Path(SUBJECTS_DIR) / subject / "concept_graph.seed.json"
    data = json.loads(path.read_text())
    concepts = data["concepts"]
    domain = data.get("domain")

    init_db()
    with get_connection() as conn:
        for c in concepts:
            generator = c.get("generator")
            card = c.get("card", {})
            mode = "generator" if generator else "recall"
            distractors = card.get("distractors")
            explanations = card.get("explanations")
            conn.execute(
                """
                INSERT OR REPLACE INTO concept
                    (id, subject, domain, name, category, mode, generator_json,
                     card_question, card_answer, card_distractors,
                     card_explanations, theory_md, exam_weight)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    c["id"],
                    subject,
                    c.get("domain", domain),
                    c["name"],
                    c.get("category"),
                    mode,
                    json.dumps(generator) if generator else None,
                    card.get("question"),
                    card.get("answer"),
                    json.dumps(distractors) if distractors else None,
                    json.dumps(explanations) if explanations else None,
                    c.get("theory_md"),
                    c.get("exam_weight", 1),
                ),
            )
            conn.execute("DELETE FROM concept_prereq WHERE concept_id = ?", (c["id"],))
            for prereq in c.get("prerequisites", []):
                conn.execute(
                    "INSERT OR IGNORE INTO concept_prereq (concept_id, prereq_id) VALUES (?, ?)",
                    (c["id"], prereq),
                )
        # A topic that left the file is hidden, and its answers are kept. If it comes back, the
        # insert above brings it back too.
        ids = {c["id"] for c in concepts}
        for row in conn.execute("SELECT id FROM concept WHERE subject = ?", (subject,)).fetchall():
            if row["id"] not in ids and not row["id"].startswith(USER_CARD_PREFIX):
                conn.execute("UPDATE concept SET retired = 1 WHERE id = ?", (row["id"],))
                conn.execute("DELETE FROM concept_prereq WHERE concept_id = ?", (row["id"],))
                conn.execute("DELETE FROM pending_retry WHERE concept_id = ?", (row["id"],))
    return len(concepts)


def load_all() -> dict[str, int]:
    """Load every subject directory found under SUBJECTS_DIR."""
    base = Path(SUBJECTS_DIR)
    loaded: dict[str, int] = {}
    for sub_dir in sorted(base.iterdir()):
        seed = sub_dir / "concept_graph.seed.json"
        if seed.exists():
            loaded[sub_dir.name] = load_subject(sub_dir.name, seed)
    return loaded
