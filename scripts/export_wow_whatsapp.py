#!/usr/bin/env python3
"""Export a history-viewer-only tree into ../wow-whatsapp (or --dest).

Copies ingest + history webapp files. Skips LoRA / Colab / SFT / Ollama playground /
RAG / evals. Rewrites a few files so the destination runs without infer/train deps.

Usage (from this repo root):

  python scripts/export_wow_whatsapp.py
  python scripts/export_wow_whatsapp.py --dest D:/soumitra/ai/wow-whatsapp
  python scripts/export_wow_whatsapp.py --force   # overwrite existing dest files
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DEST = ROOT.parent / "wow-whatsapp"

# Paths relative to repo root — copied as-is.
COPY_FILES: tuple[str, ...] = (
    ".gitignore",
    "configs/chats.yaml",
    "configs/speakers.yaml",
    "data/raw/.gitkeep",
    "data/processed/.gitkeep",
    "scripts/ingest.py",
    "src/whatsapp_llm/common/__init__.py",
    "src/whatsapp_llm/common/config.py",
    "src/whatsapp_llm/common/errors.py",
    "src/whatsapp_llm/common/paths.py",
    "src/whatsapp_llm/common/types.py",
    "src/whatsapp_llm/ingest/__init__.py",
    "src/whatsapp_llm/ingest/filters.py",
    "src/whatsapp_llm/ingest/parser.py",
    "web/__init__.py",
    "web/history_store.py",
    "web/static/styles.css",
    "web/static/history.js",
    "web/static/history_day.js",
    "tests/test_history_store.py",
    "tests/test_parser.py",
    "docs/superpowers/specs/2026-08-11-chat-history-calendar-design.md",
)

# Explicitly never copied (documentation for maintainers of this script).
SKIP_NOTES = """
Skipped intentionally:
  notebooks/, docs/colab-training.md, docs/evals.md, style-playground docs
  scripts/{prepare_sft,prepare_rag,train,search,eval}.py
  src/whatsapp_llm/{train,infer,prepare,rag,evals}/
  evals/, web/static/app.js, web/templates/index.html
  tests/{test_sft,test_ollama_generate,test_prompting,test_evals}.py
"""


HISTORY_APP_PY = '''\
"""FastAPI app: WhatsApp chat history calendar (no LoRA / playground)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from web.history_store import get_history_store, reset_history_store

WEB_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = WEB_DIR.parent

load_dotenv(PROJECT_ROOT / ".env", override=False)

app = FastAPI(title="wow-whatsapp history")
app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")
templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))


@app.on_event("startup")
def _warm_history_store() -> None:
    try:
        get_history_store(project_root=PROJECT_ROOT, reload=True)
    except FileNotFoundError:
        reset_history_store()


def _store():
    return get_history_store(project_root=PROJECT_ROOT)


@app.get("/", response_class=HTMLResponse)
def root() -> RedirectResponse:
    return RedirectResponse(url="/history", status_code=307)


@app.get("/history", response_class=HTMLResponse)
def history_page(request: Request) -> Any:
    return templates.TemplateResponse(request, "history.html")


@app.get("/history/{day}", response_class=HTMLResponse)
def history_day_page(request: Request, day: str) -> Any:
    return templates.TemplateResponse(request, "history_day.html", {"day": day})


@app.get("/api/history/calendar")
def history_calendar() -> dict[str, Any]:
    try:
        return _store().calendar()
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "messages.jsonl not found"},
        ) from exc


@app.get("/api/history/day/{day}")
def history_day(day: str) -> dict[str, Any]:
    if len(day) != 10 or day[4] != "-" or day[7] != "-":
        raise HTTPException(status_code=422, detail={"error": "day must be YYYY-MM-DD"})
    try:
        view = _store().day_view(day)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "messages.jsonl not found"},
        ) from exc
    if view is None:
        raise HTTPException(status_code=404, detail={"error": f"no messages for {day}"})
    return view
'''

HISTORY_HTML = '''\
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Chat history</title>
    <link rel="stylesheet" href="/static/styles.css" />
  </head>
  <body>
    <nav class="site-nav site-nav--sticky" aria-label="Primary">
      <a href="/history" aria-current="page">History</a>
    </nav>
    <header class="page-header">
      <h1>Chat history</h1>
      <p class="tagline">Your messages across chats — GitHub-style heatmap. Click a day for the hourly thread.</p>
    </header>

    <main class="history-page">
      <div id="year-chips" class="year-chips" role="navigation" aria-label="Jump to year"></div>
      <p id="calendar-meta" class="hint"></p>
      <div id="calendar" class="contrib-scroll" aria-live="polite"></div>
      <p id="calendar-error" class="error" hidden></p>
    </main>

    <script src="/static/history.js?v=2" defer></script>
  </body>
</html>
'''

HISTORY_DAY_HTML = '''\
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>History · {{ day }}</title>
    <link rel="stylesheet" href="/static/styles.css" />
  </head>
  <body>
    <nav class="site-nav site-nav--sticky" aria-label="Primary">
      <a href="/history">History</a>
    </nav>
    <header class="page-header">
      <p class="back-link"><a href="/history">← Calendar</a></p>
      <h1 id="day-title">{{ day }}</h1>
      <p class="tagline">Your active days; open a day for messages (±N context, or all chats when N=0).</p>
    </header>

    <main class="day-page">
      <div id="load-prev" class="scroll-sentinel hint">Loading earlier…</div>
      <div id="day-feed" class="day-feed"></div>
      <div id="load-next" class="scroll-sentinel hint">Loading later…</div>
      <p id="day-error" class="error" hidden></p>
    </main>

    <script>
      window.__HISTORY_DAY__ = {{ day|tojson }};
    </script>
    <script src="/static/history_day.js?v=5" defer></script>
  </body>
</html>
'''

PYPROJECT = '''\
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "wow-whatsapp"
version = "0.1.0"
description = "WhatsApp chat history calendar viewer (ingest + local web UI)."
readme = "README.md"
requires-python = ">=3.10"
dependencies = [
    "PyYAML>=6.0",
    "python-dotenv>=1.0",
]

[project.optional-dependencies]
web = [
    "fastapi>=0.110",
    "uvicorn[standard]>=0.27",
    "jinja2>=3.1",
]
dev = [
    "pytest>=8.0",
    "fastapi>=0.110",
    "httpx>=0.27",
    "jinja2>=3.1",
]

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src", "."]
'''

ENV_EXAMPLE = '''\
# Preprocess limits applied during ingest.
PREPROCESS_MAX_MESSAGE_CHARS=500
PREPROCESS_MAX_MESSAGE_LINES=6

# History calendar: ±N neighbors around each of your messages in day view.
# Set to 0 to show every message from all chats that day (heatmap still counts only you).
HISTORY_CONTEXT_N=5
'''

DEFAULT_YAML = '''\
# wow-whatsapp — history viewer config (no LoRA / RAG).

project:
  name: wow-whatsapp
  modality: text

paths:
  raw: data/raw
  processed: data/processed

# Text filters applied during ingest.
preprocess:
  language: en
  drop_non_english: true
  multiline_messages: true
  skip_large_messages: true
  skip_jokes: true
'''

README = '''\
# wow-whatsapp

Local **WhatsApp chat history** viewer: ingest exports → `messages.jsonl` → GitHub-style heatmap + day threads.

This tree was exported from the parent `whatsapp` project **without** LoRA / Colab / SFT / Ollama playground files.

## Setup

```bash
python -m venv .venv
# Windows Git Bash: source .venv/Scripts/activate
pip install -e ".[dev,web]"
cp .env.example .env
pytest -v
```

## Data

1. Drop WhatsApp exports under `data/raw/<chat_id>/…` (see parent project layout).
2. Register chats in `configs/chats.yaml` (`history: true`) and your names in `configs/speakers.yaml`.
3. Ingest:

```bash
python scripts/ingest.py --history
```

## Run

```bash
uvicorn web.app:app --reload --app-dir .
```

Open http://127.0.0.1:8000/history

APIs: `GET /api/history/calendar`, `GET /api/history/day/{YYYY-MM-DD}`.

Tune day-view context with `HISTORY_CONTEXT_N` in `.env`.

## Privacy

`data/raw/` and `data/processed/` are gitignored. Do not commit chat exports or `messages.jsonl`.
'''

TEST_WEB_API = r'''"""History API / page smoke tests (no LoRA playground)."""

from pathlib import Path

from fastapi.testclient import TestClient

from web.app import app
from web.history_store import reset_history_store

client = TestClient(app)


def test_root_redirects_to_history():
    r = client.get("/", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == "/history"


def test_history_pages_ok():
    assert client.get("/history").status_code == 200
    assert client.get("/history/2020-01-01").status_code == 200


def test_history_calendar_and_day_api(tmp_path: Path, monkeypatch):
    messages = tmp_path / "messages.jsonl"
    messages.write_text(
        "\n".join(
            [
                '{"chat_id":"buddies","timestamp":"2020-01-01T10:00:00","speaker":"Me","text":"hi","media_path":null}',
                '{"chat_id":"buddies","timestamp":"2020-01-01T11:00:00","speaker":"Other","text":"hey","media_path":null}',
                '{"chat_id":"buddies","timestamp":"2020-01-02T09:00:00","speaker":"Me","text":"later","media_path":null}',
            ]
        ),
        encoding="utf-8",
    )
    speakers = tmp_path / "speakers.yaml"
    speakers.write_text("me:\n  - Me\n", encoding="utf-8")
    chats = tmp_path / "chats.yaml"
    chats.write_text(
        "chats:\n  buddies:\n    label: Buddies\n    history: true\n",
        encoding="utf-8",
    )

    monkeypatch.setenv("MESSAGES_JSONL_PATH", str(messages))
    monkeypatch.setenv("SPEAKERS_CONFIG_PATH", str(speakers))
    monkeypatch.setenv("CHATS_CONFIG_PATH", str(chats))
    monkeypatch.setenv("HISTORY_CONTEXT_N", "1")
    reset_history_store()

    cal = client.get("/api/history/calendar")
    assert cal.status_code == 200
    body = cal.json()
    assert body["days"]["2020-01-01"]["count"] == 1
    assert body["context_n"] == 1

    day = client.get("/api/history/day/2020-01-01")
    assert day.status_code == 200
    payload = day.json()
    assert payload["next_date"] == "2020-01-02"
    texts = [m["text"] for h in payload["hours"] for m in h["messages"]]
    assert "hi" in texts
    assert "hey" in texts

    missing = client.get("/api/history/day/1999-01-01")
    assert missing.status_code == 404
    reset_history_store()
'''

TEST_SMOKE = r'''"""Smoke tests for wow-whatsapp (ingest + config)."""

from __future__ import annotations

from pathlib import Path

from whatsapp_llm import __version__
from whatsapp_llm.common.config import history_chat_ids, load_chats, load_config, load_speakers
from whatsapp_llm.ingest import discover_chat_exports

ROOT = Path(__file__).resolve().parents[1]


def test_package_version():
    assert __version__ == "0.1.0"


def test_load_config_reads_default_yaml():
    cfg = load_config(ROOT / "configs" / "default.yaml")
    assert cfg["project"]["name"] == "wow-whatsapp"
    assert cfg["preprocess"]["drop_non_english"] is True


def test_load_speakers():
    speakers = load_speakers(ROOT / "configs" / "speakers.yaml")
    assert "me" in speakers
    assert speakers["me"]


def test_load_chats_history_flags():
    chats = load_chats(ROOT / "configs" / "chats.yaml")
    assert "chats" in chats
    ids = history_chat_ids(chats)
    assert ids  # at least one history chat registered


def test_discover_chat_exports_accepts_direct_chat_file(tmp_path: Path):
    chat = tmp_path / "group" / "_chat.txt"
    chat.parent.mkdir()
    chat.write_text("[1/1/20, 12:00:00 PM] Alice: hi\n", encoding="utf-8")
    found = discover_chat_exports(tmp_path / "group")
    assert len(found) == 1
'''

PACKAGE_INIT = '''\
"""wow-whatsapp: WhatsApp export ingest + history viewer."""

__version__ = "0.1.0"
'''


def export(dest: Path, *, force: bool) -> int:
    if dest.resolve() == ROOT.resolve():
        print("Refusing to export into the source repo.", file=sys.stderr)
        return 2

    dest.mkdir(parents=True, exist_ok=True)
    actions: list[str] = []

    for rel in COPY_FILES:
        src = ROOT / rel
        if not src.is_file():
            actions.append(f"missing source: {rel}")
            continue
        target = dest / rel
        if target.exists() and not force:
            actions.append(f"skip (exists): {rel}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
        actions.append(f"copy: {rel}")

    generated = {
        "web/app.py": HISTORY_APP_PY,
        "web/templates/history.html": HISTORY_HTML,
        "web/templates/history_day.html": HISTORY_DAY_HTML,
        "pyproject.toml": PYPROJECT,
        ".env.example": ENV_EXAMPLE,
        "configs/default.yaml": DEFAULT_YAML,
        "README.md": README,
        "tests/test_web_api.py": TEST_WEB_API,
        "tests/test_smoke.py": TEST_SMOKE,
        "src/whatsapp_llm/__init__.py": PACKAGE_INIT,
    }

    for rel, text in generated.items():
        target = dest / rel
        if target.exists() and not force:
            actions.append(f"skip (exists): {rel}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        actions.append(f"write: {rel}")

    print(f"Destination: {dest}")
    for line in actions:
        print(f"  {line}")
    print()
    print(SKIP_NOTES.strip())
    print()
    print("Next:")
    print(f"  cd {dest}")
    print("  python -m venv .venv && source .venv/Scripts/activate  # or Windows equivalent")
    print('  pip install -e ".[dev,web]"')
    print("  # optionally: copy data/raw from the parent project (gitignored)")
    print("  python scripts/ingest.py --history")
    print("  uvicorn web.app:app --reload --app-dir .")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dest",
        type=Path,
        default=DEFAULT_DEST,
        help=f"Destination directory (default: {DEFAULT_DEST})",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing files in the destination",
    )
    args = parser.parse_args(argv)
    return export(args.dest.resolve(), force=args.force)


if __name__ == "__main__":
    raise SystemExit(main())
