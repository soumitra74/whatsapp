"""Generate replies in the user's style via Ollama."""

from __future__ import annotations

import os
from collections.abc import Sequence
from typing import Any

from whatsapp_llm.common.types import Chunk
from whatsapp_llm.infer.ollama import chat_completion
from whatsapp_llm.prepare.prompting import format_conditioned_prompt


def generate(
    prompt: str,
    *,
    chat_id: str,
    mood: str = "neutral",
    extra_context: str = "",
    context: Sequence[Chunk] | None = None,
    chats_config: dict[str, Any] | None = None,
    prompt_template: str | None = None,
    ollama_base_url: str | None = None,
    ollama_model: str | None = None,
) -> str:
    """Generate a style-matched reply for a specific chat group.

    ``chat_id`` selects the group label for prompt conditioning. Optional RAG
    ``context`` chunks are ignored in v1 (use ``extra_context`` text instead).
    """
    _ = context  # reserved for RAG; not sent in v1
    conditioned = format_conditioned_prompt(
        chat_id=chat_id,
        user_message=prompt,
        context=extra_context,
        mood=mood,
        chats_config=chats_config,
        prompt_template=prompt_template,
    )
    base_url = ollama_base_url or os.environ.get(
        "OLLAMA_BASE_URL", "http://localhost:11434"
    )
    model = ollama_model or os.environ.get("OLLAMA_MODEL")
    if not model:
        raise ValueError(
            "OLLAMA_MODEL is not set (pass ollama_model= or set the env var)"
        )
    return chat_completion(
        conditioned,
        base_url=base_url,
        model=model,
    )
