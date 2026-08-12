"""Build supervised fine-tuning examples from messages."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from typing import Any

from whatsapp_llm.common.config import training_chat_ids
from whatsapp_llm.common.types import Message, SFTExample
from whatsapp_llm.ingest.filters import is_media_placeholder, normalize_message_text
from whatsapp_llm.prepare.prompting import format_conditioned_prompt


def to_sft_examples(
    messages: Sequence[Message],
    *,
    speakers: dict[str, Any] | None = None,
    chats_config: dict[str, Any] | None = None,
    prompt_template: str | None = None,
    context_turns: int = 8,
) -> list[SFTExample]:
    """Convert message history into style SFT prompt/completion pairs.

    For each message from ``me``, use up to ``context_turns`` prior messages
    from the same ``(chat_id, export_id)`` as context. Skip me-turns with no
    prior context. Completions are only the user's own text.

    When ``chats_config`` is provided, only chats with ``train: true`` are used.
    """
    me_names = _me_speaker_set(speakers)
    if not me_names:
        return []

    allowed = training_chat_ids(chats_config) if chats_config is not None else None

    grouped: dict[tuple[str, str], list[Message]] = defaultdict(list)
    for msg in messages:
        if allowed is not None and msg.chat_id not in allowed:
            continue
        export_id = msg.export_id or "(direct)"
        grouped[(msg.chat_id, export_id)].append(msg)

    examples: list[SFTExample] = []
    for (chat_id, export_id), group in grouped.items():
        ordered = sorted(group, key=lambda m: (m.timestamp, m.speaker, m.text))
        for idx, msg in enumerate(ordered):
            if msg.speaker not in me_names:
                continue
            if idx == 0:
                continue
            completion = normalize_message_text(msg.text)
            if not completion or is_media_placeholder(completion):
                continue
            start = max(0, idx - context_turns)
            prior = ordered[start:idx]
            if not prior:
                continue
            context = _format_context(prior)
            prompt = format_conditioned_prompt(
                chat_id=chat_id,
                user_message="Me:",
                context=context,
                chats_config=chats_config,
                prompt_template=prompt_template,
            )
            examples.append(
                SFTExample(
                    prompt=prompt,
                    completion=completion,
                    metadata={
                        "chat_id": chat_id,
                        "export_id": export_id,
                        "speaker": msg.speaker,
                        "timestamp": msg.timestamp.isoformat(),
                    },
                )
            )
    return examples


def _me_speaker_set(speakers: dict[str, Any] | None) -> set[str]:
    if not speakers:
        return set()
    me = speakers.get("me") or []
    if isinstance(me, str):
        me = [me]
    names = {str(n).strip() for n in me if str(n).strip()}
    aliases = speakers.get("aliases") or {}
    if isinstance(aliases, dict):
        # If an alias maps TO a me name, also treat the alias key as me
        for alias, canonical in aliases.items():
            if str(canonical).strip() in names:
                names.add(str(alias).strip())
    return names


def _format_context(messages: Sequence[Message]) -> str:
    lines = []
    for msg in messages:
        text = msg.text.strip().replace("\n", " / ")
        lines.append(f"{msg.speaker}: {text}")
    return "\n".join(lines)
