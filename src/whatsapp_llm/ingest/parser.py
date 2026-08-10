"""Parse WhatsApp chat exports into Message records."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any

from whatsapp_llm.common.types import Message
from whatsapp_llm.ingest.filters import filter_messages, is_system_message, strip_invisible

CHAT_FILENAME = "_chat.txt"

# [06/05/20, 10:30:50 AM] Speaker: text   (narrow NBSP before AM/PM allowed)
_BRACKET = re.compile(
    r"^\[(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?)\s*([APap][Mm])?\]\s+"
    r"([^:]+):\s?(.*)$"
)

# 11/03/16, 11:22:17 PM: Speaker: text
_COLON = re.compile(
    r"^(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?)\s*([APap][Mm])?:\s+"
    r"([^:]+):\s?(.*)$"
)

# 04/02/2016, 22:10 - Speaker: text
_DASH = re.compile(
    r"^(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?)\s*([APap][Mm])?\s+-\s+"
    r"([^:]+):\s?(.*)$"
)


def discover_chat_exports(chat_dir: Path | str) -> list[Path]:
    """Find all WhatsApp ``_chat.txt`` files under a chat_id folder."""
    root = Path(chat_dir)
    if not root.is_dir():
        raise FileNotFoundError(f"chat directory not found: {root}")

    direct = root / CHAT_FILENAME
    found = sorted(p for p in root.rglob(CHAT_FILENAME) if p.is_file())
    if direct.is_file() and direct not in found:
        found.insert(0, direct)
    return found


def parse_export(
    path: Path | str,
    *,
    apply_filters: bool = True,
    preprocess: dict[str, Any] | None = None,
) -> list[Message]:
    """Parse a chat_id directory (all nested exports) or a single ``_chat.txt``."""
    target = Path(path)
    if target.is_file():
        chat_id, export_id = _ids_from_chat_file(target)
        messages = _parse_chat_file(target, chat_id=chat_id, export_id=export_id)
    elif target.is_dir():
        chat_id = target.name
        messages = []
        exports = discover_chat_exports(target)
        if not exports:
            raise FileNotFoundError(f"no {CHAT_FILENAME} under {target}")
        for export_path in exports:
            export_id = _export_id_for(export_path, chat_dir=target)
            messages.extend(
                _parse_chat_file(export_path, chat_id=chat_id, export_id=export_id)
            )
    else:
        raise FileNotFoundError(f"export path not found: {target}")

    # Always drop empty / system rows from raw parse
    messages = [
        m
        for m in messages
        if m.text.strip() and not is_system_message(m.text)
    ]

    if apply_filters:
        pp = preprocess or {}
        messages = filter_messages(
            messages,
            drop_non_english=bool(pp.get("drop_non_english", True)),
            skip_large_messages=bool(pp.get("skip_large_messages", True)),
            max_message_chars=int(pp.get("max_message_chars", 500)),
            max_message_lines=int(pp.get("max_message_lines", 6)),
        )
    return messages


def _export_id_for(export_path: Path, *, chat_dir: Path) -> str:
    parent = export_path.parent
    if parent == chat_dir:
        return "(direct)"
    try:
        return parent.relative_to(chat_dir).as_posix()
    except ValueError:
        return parent.name


def _ids_from_chat_file(chat_file: Path) -> tuple[str, str]:
    # .../raw/<chat_id>/<export_id>/_chat.txt  or  .../raw/<chat_id>/_chat.txt
    parent = chat_file.parent
    if parent.name == "raw":
        return chat_file.stem, "(direct)"
    # If grandparent looks like a chat folder (has sibling exports), use it
    grand = parent.parent
    if grand.name and grand.name != "raw":
        # Prefer grandparent as chat_id when file is nested one level under chat_id
        return grand.name, parent.name
    return parent.name, "(direct)"


def _parse_chat_file(
    path: Path,
    *,
    chat_id: str,
    export_id: str,
) -> list[Message]:
    messages: list[Message] = []
    current: dict[str, Any] | None = None

    with path.open(encoding="utf-8", errors="replace") as fh:
        for raw_line in fh:
            line = raw_line.rstrip("\n").rstrip("\r")
            # Strip leading invisible marks so regex can match
            match_line = line.lstrip("\u200e\u200f\ufeff")
            parsed = _match_header(match_line)
            if parsed is not None:
                if current is not None:
                    messages.append(_to_message(current, chat_id=chat_id))
                ts, speaker, text = parsed
                current = {
                    "timestamp": ts,
                    "speaker": speaker.strip(),
                    "text": strip_invisible(text),
                    "export_id": export_id,
                }
            elif current is not None:
                # Continuation line
                cont = strip_invisible(line)
                if current["text"]:
                    current["text"] = f"{current['text']}\n{cont}"
                else:
                    current["text"] = cont

    if current is not None:
        messages.append(_to_message(current, chat_id=chat_id))
    return messages


def _to_message(current: dict[str, Any], *, chat_id: str) -> Message:
    return Message(
        chat_id=chat_id,
        timestamp=current["timestamp"],
        speaker=current["speaker"],
        text=current["text"].strip(),
        media_path=None,
        export_id=current.get("export_id"),
    )


def _match_header(line: str) -> tuple[datetime, str, str] | None:
    for pattern in (_BRACKET, _COLON, _DASH):
        m = pattern.match(line)
        if not m:
            continue
        date_s, time_s, ampm, speaker, text = m.groups()
        ts = _parse_timestamp(date_s, time_s, ampm)
        if ts is None:
            continue
        return ts, speaker, text
    return None


def _parse_timestamp(date_s: str, time_s: str, ampm: str | None) -> datetime | None:
    date_s = date_s.strip()
    time_s = time_s.strip()
    ampm = ampm.strip().upper() if ampm else None

    # Normalize seconds
    parts = time_s.split(":")
    if len(parts) == 2:
        time_s = f"{time_s}:00"

    candidates = []
    if ampm:
        candidates.extend(
            [
                f"{date_s} {time_s} {ampm}",
            ]
        )
        formats = ["%d/%m/%y %I:%M:%S %p", "%d/%m/%Y %I:%M:%S %p"]
    else:
        candidates.append(f"{date_s} {time_s}")
        formats = ["%d/%m/%y %H:%M:%S", "%d/%m/%Y %H:%M:%S"]

    for cand in candidates:
        # Replace narrow no-break space if any slipped in
        cand = cand.replace("\u202f", " ").replace("\xa0", " ")
        for fmt in formats:
            try:
                return datetime.strptime(cand, fmt)
            except ValueError:
                continue
    return None
