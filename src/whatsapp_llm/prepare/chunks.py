"""Build RAG chunks from messages."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from whatsapp_llm.common.errors import NotImplementedStageError
from whatsapp_llm.common.types import Chunk, Message


def to_chunks(
    messages: Sequence[Message],
    *,
    options: dict[str, Any] | None = None,
) -> list[Chunk]:
    """Chunk messages for embedding and vector-store indexing.

    Not implemented in the blank scaffold.
    """
    raise NotImplementedStageError(
        "prepare.to_chunks is not implemented yet "
        f"(messages={len(messages)}, options={options is not None})"
    )
