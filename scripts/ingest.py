#!/usr/bin/env python3
"""CLI stub: ingest WhatsApp export → messages."""

from __future__ import annotations

import sys
from pathlib import Path

from whatsapp_llm.ingest import parse_export


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print("Usage: python scripts/ingest.py <export_path>", file=sys.stderr)
        return 2
    path = Path(args[0])
    try:
        parse_export(path)
    except NotImplementedError as exc:
        print(f"[ingest] not implemented: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
