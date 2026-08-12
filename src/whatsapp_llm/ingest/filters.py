"""Message filters for ingest/prepare preprocessing."""

from __future__ import annotations

import re
import unicodedata

from whatsapp_llm.common.types import Message

# Devanagari (Hindi etc.) and Bengali blocks
_NON_ENGLISH_SCRIPT = re.compile(r"[\u0900-\u097F\u0980-\u09FF]")

_SYSTEM_PATTERNS = [
    re.compile(r"messages and calls are end-to-end encrypted", re.I),
    re.compile(r"created (this )?group", re.I),
    re.compile(r"added you", re.I),
    re.compile(r"you were added", re.I),
    re.compile(r"left$", re.I),
    re.compile(r"changed the (subject|group description)", re.I),
    re.compile(r"security code changed", re.I),
]

_MEDIA_OMITTED = re.compile(
    r"<?\s*(?:image|video|audio|sticker|gif|document|contact|location)\s+omitted\s*>?",
    re.I,
)
_DELETED = re.compile(
    r"^(?:this message was deleted|you deleted this message)\.?$",
    re.I,
)
_EDITED_ONLY = re.compile(r"^this message was edited\.?$", re.I)
_EDITED_SUFFIX = re.compile(r"\s*<this message was edited>\s*$", re.I)
_WAITING = re.compile(r"^waiting for this message", re.I)
_ICON_CHANGE = re.compile(
    r"(?:changed this group's icon|you deleted this group's icon)",
    re.I,
)


def is_english_enough(text: str) -> bool:
    """Return False if text contains Hindi/Bengali script characters."""
    if not text or not text.strip():
        return False
    return _NON_ENGLISH_SCRIPT.search(text) is None


def is_oversized(text: str, *, max_chars: int, max_lines: int) -> bool:
    if len(text) > max_chars:
        return True
    # count non-empty lines + empty separators: use splitlines length
    if len(text.splitlines()) > max_lines:
        return True
    return False


def is_system_message(text: str) -> bool:
    cleaned = text.replace("\u200e", "").replace("\u200f", "").strip()
    return any(p.search(cleaned) for p in _SYSTEM_PATTERNS)


def normalize_message_text(text: str) -> str:
    """Strip WhatsApp direction marks and trailing edit markers."""
    cleaned = strip_invisible(text).strip()
    cleaned = _EDITED_SUFFIX.sub("", cleaned).strip()
    return cleaned


def is_media_placeholder(text: str) -> bool:
    """True for WhatsApp media-omitted stubs and similar non-text placeholders."""
    cleaned = normalize_message_text(text)
    if not cleaned:
        return True
    if _MEDIA_OMITTED.search(cleaned):
        return True
    if _ICON_CHANGE.search(cleaned):
        return True
    if _DELETED.match(cleaned) or _EDITED_ONLY.match(cleaned) or _WAITING.match(cleaned):
        return True
    return False


def filter_messages(
    messages: list[Message],
    *,
    drop_non_english: bool = True,
    skip_large_messages: bool = True,
    max_message_chars: int = 500,
    max_message_lines: int = 6,
) -> list[Message]:
    """Apply preprocess filters (English script + size limits)."""
    kept: list[Message] = []
    for msg in messages:
        text = normalize_message_text(msg.text)
        if not text:
            continue
        if is_system_message(text) or is_media_placeholder(text):
            continue
        if drop_non_english and not is_english_enough(text):
            continue
        if skip_large_messages and is_oversized(
            text, max_chars=max_message_chars, max_lines=max_message_lines
        ):
            continue
        if text != msg.text.strip():
            msg = Message(
                chat_id=msg.chat_id,
                timestamp=msg.timestamp,
                speaker=msg.speaker,
                text=text,
                media_path=msg.media_path,
                export_id=msg.export_id,
            )
        kept.append(msg)
    return kept


def strip_invisible(text: str) -> str:
    """Remove common WhatsApp direction marks / nulls from message bodies."""
    text = text.replace("\u200e", "").replace("\u200f", "").replace("\ufeff", "")
    return "".join(ch for ch in text if unicodedata.category(ch) != "Cf" or ch in "\n\t")
