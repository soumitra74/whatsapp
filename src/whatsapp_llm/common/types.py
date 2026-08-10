"""Core data types for messages, SFT examples, and RAG chunks."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class Message:
    """Normalized WhatsApp message (text-first; media_path reserved for multimodal)."""

    chat_id: str
    timestamp: datetime
    speaker: str
    text: str
    media_path: str | None = None


@dataclass(frozen=True)
class SFTExample:
    """Supervised fine-tuning example for style training."""

    prompt: str
    completion: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Chunk:
    """Text chunk for RAG indexing."""

    id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)
