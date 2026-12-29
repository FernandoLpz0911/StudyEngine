import os
import tempfile

import pytest

from engine.db.seed import load_all


def pytest_configure(config):
    """Use a seeded temporary database for the whole test run, so the real data/app.db is never
    read or changed.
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
