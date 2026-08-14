"""Build supervised fine-tuning examples from messages."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from typing import Any

from whatsapp_llm.common.config import RoomInfo, resolve_room, training_chat_ids
from whatsapp_llm.common.types import Message, SFTExample
from whatsapp_llm.ingest.filters import is_media_placeholder, normalize_message_text
from whatsapp_llm.prepare.prompting import format_conditioned_prompt


def to_sft_examples(
    messages: Sequence[Message],
    *,
    speakers: dict[str, Any] | None = None,
    chats_config: dict[str, Any] | None = None,
    rooms: dict[tuple[str, str], RoomInfo] | None = None,
    prompt_template: str | None = None,
    context_turns: int = 8,
) -> list[SFTExample]:
    """Convert message history into style SFT prompt/completion pairs.

    For each message from ``me``, use up to ``context_turns`` prior messages
    from the same ``(chat_id, export_id)`` room as context. Skip me-turns with
    no prior context. Completions are only the user's own text.

    When ``rooms`` is provided (from ``messages_train.jsonl``), parent/room
    labels come from each row. Otherwise they are resolved from ``chats_config``.
    """
    me_names = _me_speaker_set(speakers)
    if not me_names:
        return []

    allowed = training_chat_ids(chats_config) if chats_config is not None else None

    grouped: dict[tuple[str, str], list[Message]] = defaultdict(list)
    room_by_key: dict[tuple[str, str], RoomInfo] = {}
    for msg in messages:
        if allowed is not None and msg.chat_id not in allowed:
            continue
        export_id = msg.export_id or "(direct)"
        key = (msg.chat_id, export_id)
        grouped[key].append(msg)
        if rooms and key in rooms:
            room_by_key[key] = rooms[key]
        elif key not in room_by_key:
            room_by_key[key] = resolve_room(msg.chat_id, msg.export_id, chats_config)

    examples: list[SFTExample] = []
    for (chat_id, export_id), group in grouped.items():
        room = room_by_key[(chat_id, export_id)]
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
                parent_label=room.parent_label,
                room_label=room.room_label,
                export_id=export_id,
            )
            metadata: dict[str, Any] = {
                "chat_id": chat_id,
                "export_id": export_id,
                "parent_label": room.parent_label,
                "room_label": room.room_label,
                "speaker": msg.speaker,
                "timestamp": msg.timestamp.isoformat(),
            }
            if room.subgroup_id:
                metadata["subgroup_id"] = room.subgroup_id
            if room.style_hint:
                metadata["style_hint"] = room.style_hint
            examples.append(
                SFTExample(
                    prompt=prompt,
                    completion=completion,
                    metadata=metadata,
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
