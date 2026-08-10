"""Group-aware prompt conditioning helpers."""

from __future__ import annotations

from typing import Any

DEFAULT_PROMPT_TEMPLATE = (
    "Chat: {chat_label}\n"
    "Respond as me in this chat's style.\n"
    "\n"
    "{context}\n"
    "\n"
    "{user_message}"
)


def resolve_chat_label(
    chat_id: str,
    chats_config: dict[str, Any] | None = None,
) -> str:
    """Return the human label for a chat_id, falling back to the id itself."""
    chats = (chats_config or {}).get("chats") or {}
    entry = chats.get(chat_id)
    if isinstance(entry, dict):
        label = entry.get("label")
        if isinstance(label, str) and label.strip():
            return label.strip()
    if isinstance(entry, str) and entry.strip():
        return entry.strip()
    return chat_id


def format_conditioned_prompt(
    *,
    chat_id: str,
    user_message: str,
    context: str = "",
    chats_config: dict[str, Any] | None = None,
    prompt_template: str | None = None,
) -> str:
    """Build a group-conditioned prompt for SFT or inference.

    The chat label is resolved from configs/chats.yaml (or falls back to chat_id).
    """
    template = prompt_template or DEFAULT_PROMPT_TEMPLATE
    chat_label = resolve_chat_label(chat_id, chats_config)
    return template.format(
        chat_label=chat_label,
        context=context.strip(),
        user_message=user_message.strip(),
    ).strip()
