"""Build supervised fine-tuning examples from messages."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from whatsapp_llm.common.errors import NotImplementedStageError
from whatsapp_llm.common.types import Message, SFTExample


def to_sft_examples(
    messages: Sequence[Message],
    *,
    speakers: dict[str, Any] | None = None,
) -> list[SFTExample]:
    """Convert message history into style SFT prompt/completion pairs.

    Not implemented in the blank scaffold.
    """
    raise NotImplementedStageError(
        "prepare.to_sft_examples is not implemented yet "
        f"(messages={len(messages)}, speakers={speakers is not None})"
    )
