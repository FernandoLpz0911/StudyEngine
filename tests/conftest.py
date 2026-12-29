import os
import tempfile

import pytest

from engine.db.seed import load_all


def pytest_configure(config):
    """Point the whole run at a seeded throwaway database.

    Some modules list concepts while pytest is still collecting, before any fixture
    runs. Without this they read data/app.db: missing on a fresh clone, and the
    learner's real progress everywhere else.
    """
    config.study_db_dir = tempfile.TemporaryDirectory()
    os.environ["DB_PATH"] = os.path.join(config.study_db_dir.name, "collect.db")
    load_all()


def pytest_unconfigure(config):
    config.study_db_dir.cleanup()


@pytest.fixture
def db(tmp_path, monkeypatch):
    """Isolated SQLite database seeded with every subject's concept graph."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    load_all()
    yield
