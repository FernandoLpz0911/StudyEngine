"""Launch the full graphical app: python -m engine.cli.app.

One command serves the built React UI and the API from a single FastAPI process
and opens it in your browser — no separate frontend dev server, no second
terminal. If the frontend has not been built yet, it is built once with npm
(requires Node); thereafter the prebuilt bundle is reused.
"""
from __future__ import annotations

import argparse
import subprocess
import threading
import webbrowser
from pathlib import Path

_FRONTEND = Path(__file__).resolve().parent.parent.parent / "frontend"
_DIST = _FRONTEND / "dist"
#: Everything a bundle is built from. Touching any of it makes `dist` stale.
_SOURCES = ("src", "index.html", "package.json", "vite.config.ts", "public")


def _newest_source_mtime() -> float:
    """Most recent modification time across the frontend's inputs."""
    newest = 0.0
    for name in _SOURCES:
        path = _FRONTEND / name
        if not path.exists():
            continue
        candidates = path.rglob("*") if path.is_dir() else [path]
        for f in candidates:
            if f.is_file():
                newest = max(newest, f.stat().st_mtime)
    return newest


def _is_stale() -> bool:
    """Whether the built bundle predates the sources it was built from.

    Existence alone is not the question. A bundle that exists but is older than
    the code is worse than no bundle at all: the app launches, looks healthy, and
    silently serves the previous build — so a change appears not to have worked
    and the search goes looking in the backend.
    """
    built = _DIST / "index.html"
    return not built.exists() or built.stat().st_mtime < _newest_source_mtime()


def _ensure_built() -> bool:
    """Build the frontend if the bundle is missing or stale. True if one is ready."""
    if not _is_stale():
        return True
    npm = __import__("shutil").which("npm")
    if npm is None:
        built = (_DIST / "index.html").exists()
        print(
            f"Frontend {'is out of date' if built else 'not built'} and npm not "
            "found. Install Node, then run:\n"
            "  cd frontend && npm install && npm run build"
        )
        return built  # a stale bundle still runs; a missing one cannot
    print("Building frontend (sources changed since the last build)…")
    if not (_FRONTEND / "node_modules").exists():
        subprocess.run([npm, "install"], cwd=_FRONTEND, check=True)
    subprocess.run([npm, "run", "build"], cwd=_FRONTEND, check=True)
    return (_DIST / "index.html").exists()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the StudyEngine graphical app.")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument(
        "--reload",
        action="store_true",
        help=(
            "restart the server when engine/ changes (development). Off by "
            "default: a reload drops the item already on screen, so an edit "
            "mid-session would cost the answer being worked on."
        ),
    )
    args = parser.parse_args()

    if not _ensure_built():
        raise SystemExit(1)

    import uvicorn

    url = f"http://{args.host}:{args.port}"
    if not args.no_browser:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    print(f"StudyEngine running at {url}  (Ctrl-C to stop)")
    if args.reload:
        print("Reloading on changes under engine/.")
    # A long-running process serves the route table it started with, so backend
    # edits are invisible until it is restarted — the frontend's staleness check
    # has no equivalent here, and a missing endpoint looks like a broken feature.
    uvicorn.run(
        "engine.api:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        reload_dirs=["engine"] if args.reload else None,
    )


if __name__ == "__main__":
    main()
