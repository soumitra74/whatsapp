"""Parse WhatsApp chat exports into Message records."""

from __future__ import annotations

from pathlib import Path

from whatsapp_llm.common.errors import NotImplementedStageError
from whatsapp_llm.common.types import Message


def parse_export(path: Path | str) -> list[Message]:
    """Parse a WhatsApp export directory or `_chat.txt` into messages.

    Not implemented in the blank scaffold.
    """
    raise NotImplementedStageError(
        f"ingest.parse_export is not implemented yet (path={path!s})"
    )
