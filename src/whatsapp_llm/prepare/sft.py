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
    chats_config: dict[str, Any] | None = None,
    prompt_template: str | None = None,
) -> list[SFTExample]:
    """Convert message history into style SFT prompt/completion pairs.

    Each example's prompt must be group-conditioned via ``format_conditioned_prompt``
    (chat label from configs/chats.yaml). Store ``chat_id`` in ``SFTExample.metadata``.

    Not implemented in the blank scaffold.
    """
    raise NotImplementedStageError(
        "prepare.to_sft_examples is not implemented yet "
        f"(messages={len(messages)}, speakers={speakers is not None}, "
        f"chats={chats_config is not None}, template={prompt_template is not None})"
    )
