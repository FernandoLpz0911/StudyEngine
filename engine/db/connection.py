"""SQLite connection factory and schema initialisation."""
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def _db_path() -> str:
    return os.getenv("DB_PATH", "data/app.db")


#: The connection of the transaction that is running here, if there is one.
_current: ContextVar[sqlite3.Connection | None] = ContextVar("current", default=None)


@contextmanager
def transaction() -> Iterator[None]:
    """Save everything inside the block together, or nothing if any of it fails.

    Every `get_connection` inside the block shares one connection.
    """
    if _current.get() is not None:
        yield
        return
    with get_connection() as conn:
        # Take the write lock now, so nothing read in the block can change under it.
        conn.execute("BEGIN IMMEDIATE")
        token = _current.set(conn)
        try:
            yield
        finally:
            _current.reset(token)


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Yield a connection that commits on success, rolls back on error, then closes."""
    if (shared := _current.get()) is not None:
        yield shared
        return
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Create the database file and apply the schema."""
    db_dir = Path(_db_path()).parent
    if str(db_dir):
        db_dir.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.executescript(SCHEMA_PATH.read_text())
        # Idempotent migration for databases created before a column was added.
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(concept)")}
        if "card_explanations" not in cols:
            conn.execute("ALTER TABLE concept ADD COLUMN card_explanations TEXT")
        if "retired" not in cols:
            conn.execute("ALTER TABLE concept ADD COLUMN retired INTEGER NOT NULL DEFAULT 0")
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(interaction)")}
        if "reason" not in cols:
            conn.execute("ALTER TABLE interaction ADD COLUMN reason TEXT")
        if "stage" not in cols:
            # Older answers were all given without help, so they count as 'solo'.
            conn.execute(
                "ALTER TABLE interaction ADD COLUMN stage TEXT NOT NULL DEFAULT 'solo'"
            )
        if "choices_n" not in cols:
            # Older answers were all multiple choice with four options. The guessing correction
            # needs that number.
            conn.execute(
                "ALTER TABLE interaction ADD COLUMN choices_n INTEGER NOT NULL DEFAULT 4"
            )
        if "dont_know" not in cols:
            conn.execute(
                "ALTER TABLE interaction ADD COLUMN dont_know INTEGER NOT NULL DEFAULT 0"
            )
        if "aided" not in cols:
            # Older answers do not say whether the explanation was opened. Assume it was not.
            conn.execute(
                "ALTER TABLE interaction ADD COLUMN aided INTEGER NOT NULL DEFAULT 0"
            )
