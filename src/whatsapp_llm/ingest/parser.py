"""Parse WhatsApp chat exports into Message records."""

from __future__ import annotations

from pathlib import Path

from whatsapp_llm.common.errors import NotImplementedStageError
from whatsapp_llm.common.types import Message

CHAT_FILENAME = "_chat.txt"


def discover_chat_exports(chat_dir: Path | str) -> list[Path]:
    """Find all WhatsApp ``_chat.txt`` files under a chat_id folder.

    Layout (multiple exports per group)::

        data/raw/<chat_id>/<export_id>/_chat.txt
        data/raw/<chat_id>/another-export/_chat.txt

    A single ``_chat.txt`` directly under ``<chat_id>/`` is also accepted.
    ``chat_id`` is always the top-level folder name under ``data/raw/``.
    """
    root = Path(chat_dir)
    if not root.is_dir():
        raise FileNotFoundError(f"chat directory not found: {root}")

    direct = root / CHAT_FILENAME
    found = sorted(p for p in root.rglob(CHAT_FILENAME) if p.is_file())
    # Prefer stable order; rglob already includes direct file if present
    if direct.is_file() and direct not in found:
        found.insert(0, direct)
    return found


def parse_export(path: Path | str) -> list[Message]:
    """Parse a chat_id directory (all nested exports) or a single ``_chat.txt``.

    When *path* is a chat folder, discover every nested ``_chat.txt`` and parse
    them all with the same ``chat_id`` (the folder name). Per-export identity
    belongs in metadata (e.g. ``export_id`` = relative parent folder name).

    Not implemented in the blank scaffold (discovery helper exists).
    """
    raise NotImplementedStageError(
        f"ingest.parse_export is not implemented yet (path={path!s})"
    )
