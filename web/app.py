"""FastAPI playground for testing the style LoRA via Ollama."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, field_validator

from whatsapp_llm.common.config import load_chats, training_chat_ids
from whatsapp_llm.infer.generate import generate
from whatsapp_llm.infer.ollama import OllamaError

from web.history_store import get_history_store, reset_history_store

MOODS = ["neutral", "funny", "risque", "critique", "satire", "grumpy"]

WEB_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = WEB_DIR.parent

load_dotenv(PROJECT_ROOT / ".env", override=False)

app = FastAPI(title="WhatsApp style playground")
app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")
templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))


@app.on_event("startup")
def _warm_history_store() -> None:
    # Fail soft so playground still works if messages_history.jsonl is missing.
    try:
        get_history_store(project_root=PROJECT_ROOT, reload=True)
    except FileNotFoundError:
        reset_history_store()


def _store():
    return get_history_store(project_root=PROJECT_ROOT)


def _project_root() -> Path:
    return PROJECT_ROOT


def _chats_config_path() -> Path:
    override = os.environ.get("CHATS_CONFIG_PATH")
    if override:
        return Path(override)
    return _project_root() / "configs" / "chats.yaml"


def _load_styles() -> list[dict[str, str]]:
    """Playground styles = chats marked ``train: true`` (currently buddies only)."""
    cfg = load_chats(_chats_config_path())
    chats = cfg.get("chats") or {}
    allowed = training_chat_ids(cfg)
    styles: list[dict[str, str]] = []
    for chat_id, entry in chats.items():
        if str(chat_id) not in allowed:
            continue
        if isinstance(entry, dict):
            label = entry.get("label") or chat_id
        elif isinstance(entry, str):
            label = entry
        else:
            label = chat_id
        styles.append({"id": str(chat_id), "label": str(label)})
    return styles


class ChatRequest(BaseModel):
    chat_text: str = Field(..., min_length=1)
    style_id: str = Field(..., min_length=1)
    mood: str = "neutral"
    extra_context: str = ""

    @field_validator("chat_text")
    @classmethod
    def strip_chat_text(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("chat_text must not be empty")
        return text

    @field_validator("mood")
    @classmethod
    def validate_mood(cls, value: str) -> str:
        mood = value.strip().lower()
        if mood not in MOODS:
            raise ValueError(f"mood must be one of {MOODS}")
        return mood


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> Any:
    return templates.TemplateResponse(request, "index.html")


@app.get("/history", response_class=HTMLResponse)
def history_page(request: Request) -> Any:
    return templates.TemplateResponse(request, "history.html")


@app.get("/history/{day}", response_class=HTMLResponse)
def history_day_page(request: Request, day: str, q: str = "") -> Any:
    return templates.TemplateResponse(request, "history_day.html", {"day": day, "query": q})


@app.get("/search", response_class=HTMLResponse)
def search_page(request: Request, q: str = "") -> Any:
    return templates.TemplateResponse(request, "search.html", {"query": q})


@app.get("/api/meta")
def meta() -> dict[str, Any]:
    return {"styles": _load_styles(), "moods": list(MOODS)}


@app.get("/api/history/calendar")
def history_calendar() -> dict[str, Any]:
    try:
        return _store().calendar()
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "messages_history.jsonl not found"},
        ) from exc


@app.get("/api/history/search")
def history_search(q: str = "", limit: int = 100) -> dict[str, Any]:
    capped = min(max(limit, 1), 200)
    try:
        return _store().search(q, limit=capped)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "messages_history.jsonl not found"},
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
            detail={"error": "messages_history.jsonl not found"},
        ) from exc
    if view is None:
        raise HTTPException(status_code=404, detail={"error": f"no messages for {day}"})
    return view


@app.post("/api/chat")
def chat(body: ChatRequest) -> dict[str, str]:
    styles = {s["id"]: s for s in _load_styles()}
    if body.style_id not in styles:
        raise HTTPException(
            status_code=422,
            detail={"error": f"unknown style_id: {body.style_id!r}"},
        )

    chats_config = load_chats(_chats_config_path())
    base_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    model = os.environ.get("OLLAMA_MODEL")
    if not model:
        raise HTTPException(
            status_code=502,
            detail={"error": "OLLAMA_MODEL is not set"},
        )

    try:
        reply = generate(
            body.chat_text,
            chat_id=body.style_id,
            mood=body.mood,
            extra_context=body.extra_context,
            chats_config=chats_config,
            ollama_base_url=base_url,
            ollama_model=model,
        )
    except OllamaError as exc:
        raise HTTPException(status_code=502, detail={"error": str(exc)}) from exc
    except ValueError as exc:
        raise HTTPException(status_code=502, detail={"error": str(exc)}) from exc

    return {"reply": reply}
