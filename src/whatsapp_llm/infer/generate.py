"""Generate replies in the user's style (stub)."""

from __future__ import annotations

from collections.abc import Sequence

from whatsapp_llm.common.errors import NotImplementedStageError
from whatsapp_llm.common.types import Chunk


def generate(
    prompt: str,
    *,
    chat_id: str,
    context: Sequence[Chunk] | None = None,
) -> str:
    """Generate a style-matched reply for a specific chat group.

    ``chat_id`` selects the group label for prompt conditioning. Optional RAG
    ``context`` should preferably be filtered to the same chat.

    Not implemented in the blank scaffold.
    """
    raise NotImplementedStageError(
        "infer.generate is not implemented yet "
        f"(chat_id={chat_id!r}, prompt_len={len(prompt)}, "
        f"context={0 if context is None else len(context)})"
    )
