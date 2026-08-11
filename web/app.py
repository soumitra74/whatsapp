"""FastAPI playground for testing the style LoRA via Ollama."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, field_validator

from whatsapp_llm.common.config import load_chats
from whatsapp_llm.infer.generate import generate
from whatsapp_llm.infer.ollama import OllamaError

MOODS = ["neutral", "funny", "risque", "critique", "satire", "grumpy"]

WEB_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = WEB_DIR.parent

app = FastAPI(title="WhatsApp style playground")
app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")
templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))


def _project_root() -> Path:
    return PROJECT_ROOT


def _chats_config_path() -> Path:
    override = os.environ.get("CHATS_CONFIG_PATH")
    if override:
        return Path(override)
    return _project_root() / "configs" / "chats.yaml"


def _load_styles() -> list[dict[str, str]]:
    cfg = load_chats(_chats_config_path())
    chats = cfg.get("chats") or {}
    styles: list[dict[str, str]] = []
    for chat_id, entry in chats.items():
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


@app.get("/api/meta")
def meta() -> dict[str, Any]:
    return {"styles": _load_styles(), "moods": list(MOODS)}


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
