"""Generate replies in the user's style (stub)."""

from __future__ import annotations

from collections.abc import Sequence

from whatsapp_llm.common.errors import NotImplementedStageError
from whatsapp_llm.common.types import Chunk


def generate(
    prompt: str,
    *,
    context: Sequence[Chunk] | None = None,
) -> str:
    """Generate a style-matched reply, optionally with RAG context.

    Not implemented in the blank scaffold.
    """
    raise NotImplementedStageError(
        "infer.generate is not implemented yet "
        f"(prompt_len={len(prompt)}, context={0 if context is None else len(context)})"
    )
