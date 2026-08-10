#!/usr/bin/env python3
"""Ingest WhatsApp exports → data/processed/messages.jsonl."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from whatsapp_llm.common.config import load_config
from whatsapp_llm.common.paths import Paths
from whatsapp_llm.ingest import parse_export


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print("Usage: python scripts/ingest.py <chat_dir_or_chat.txt>", file=sys.stderr)
        return 2

    path = Path(args[0])
    paths = Paths.discover()
    config = load_config(paths.configs / "default.yaml")
    preprocess = dict(config.get("preprocess") or {})

    messages = parse_export(path, apply_filters=True, preprocess=preprocess)
    out_dir = paths.processed
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "messages.jsonl"

    with out_path.open("w", encoding="utf-8") as fh:
        for msg in messages:
            fh.write(
                json.dumps(
                    {
                        "chat_id": msg.chat_id,
                        "export_id": msg.export_id,
                        "timestamp": msg.timestamp.isoformat(),
                        "speaker": msg.speaker,
                        "text": msg.text,
                        "media_path": msg.media_path,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

    print(f"Wrote {len(messages)} messages -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
