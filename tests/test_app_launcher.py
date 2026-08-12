"""The launcher must never serve a bundle older than the code it was built from.

A missing bundle is a loud failure — the app refuses to start. A *stale* one is a
silent failure: the app launches, looks healthy, and serves the previous build, so
a change appears not to have worked and the hunt goes looking in the backend.
"""
from __future__ import annotations

import os

from engine.cli import app as launcher


def _touch(path, when: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x")
    os.utime(path, (when, when))


class TestStaleness:
    def test_a_missing_bundle_is_stale(self, tmp_path, monkeypatch):
        monkeypatch.setattr(launcher, "_FRONTEND", tmp_path)
        monkeypatch.setattr(launcher, "_DIST", tmp_path / "dist")
        _touch(tmp_path / "src" / "main.tsx", 1000)
        assert launcher._is_stale()

    def test_a_bundle_newer_than_its_sources_is_fresh(self, tmp_path, monkeypatch):
        monkeypatch.setattr(launcher, "_FRONTEND", tmp_path)
        monkeypatch.setattr(launcher, "_DIST", tmp_path / "dist")
        _touch(tmp_path / "src" / "main.tsx", 1000)
        _touch(tmp_path / "dist" / "index.html", 2000)
        assert not launcher._is_stale()

    def test_a_bundle_older_than_its_sources_is_stale(self, tmp_path, monkeypatch):
        monkeypatch.setattr(launcher, "_FRONTEND", tmp_path)
        monkeypatch.setattr(launcher, "_DIST", tmp_path / "dist")
        _touch(tmp_path / "dist" / "index.html", 1000)
        _touch(tmp_path / "src" / "main.tsx", 2000)
        assert launcher._is_stale()

    def test_public_assets_count_as_sources(self, tmp_path, monkeypatch):
        """The service worker lives in public/ and decides which bundle a browser
        loads, so editing it has to force a rebuild like any other source."""
        monkeypatch.setattr(launcher, "_FRONTEND", tmp_path)
        monkeypatch.setattr(launcher, "_DIST", tmp_path / "dist")
        _touch(tmp_path / "dist" / "index.html", 1000)
        _touch(tmp_path / "public" / "sw.js", 2000)
        assert launcher._is_stale()

    def test_nested_sources_are_seen(self, tmp_path, monkeypatch):
        monkeypatch.setattr(launcher, "_FRONTEND", tmp_path)
        monkeypatch.setattr(launcher, "_DIST", tmp_path / "dist")
        _touch(tmp_path / "dist" / "index.html", 1000)
        _touch(tmp_path / "src" / "components" / "StudyView.tsx", 2000)
        assert launcher._is_stale()


class TestServiceWorker:
    """The shipped worker must not pin installs to the build they first saw."""

    @staticmethod
    def _sw() -> str:
        from pathlib import Path
        root = Path(__file__).resolve().parent.parent
        return (root / "frontend" / "public" / "sw.js").read_text()

    def test_navigations_are_network_first(self):
        """index.html names the hashed bundle to load, so a cached copy freezes
        the whole app on an old build — every rebuild invisible."""
        sw = self._sw()
        assert 'event.request.mode === "navigate"' in sw
        nav = sw.split('mode === "navigate"')[1]
        assert nav.index("fetch(event.request)") < nav.index("caches.match")

    def test_the_api_is_never_cached(self):
        assert 'url.pathname.startsWith("/api")' in self._sw()

    def test_the_cache_name_was_bumped_past_the_poisoned_version(self):
        """`activate` purges every cache whose key differs, so the version is what
        evicts a shell cached by the old cache-first worker."""
        sw = self._sw()
        assert "studyengine-shell-v1" not in sw
        assert "studyengine-shell-v" in sw
