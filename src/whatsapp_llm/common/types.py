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
    export_id: str | None = None


@dataclass(frozen=True)
class SFTExample:
    """Supervised fine-tuning example for style training.

    ``prompt`` should already include group conditioning (see
    ``prepare.prompting.format_conditioned_prompt``). Prefer
    ``metadata["chat_id"]`` for filtering and eval splits.
    """

    prompt: str
    completion: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Chunk:
    """Text chunk for RAG indexing.

    Prefer ``metadata["chat_id"]`` so search can filter/boost by group.
    """

    id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)
