#!/usr/bin/env python3
"""Ingest WhatsApp exports → data/processed/messages.jsonl."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from whatsapp_llm.common.config import history_chat_ids, load_chats, load_config
from whatsapp_llm.common.paths import Paths
from whatsapp_llm.common.types import Message
from whatsapp_llm.ingest import parse_export


def _write_messages(path: Path, messages: list[Message]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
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


def _resolve_targets(args: list[str], *, paths: Paths) -> list[Path]:
    if not args or args == ["--history"]:
        chats = load_chats(paths.configs / "chats.yaml")
        chat_ids = sorted(history_chat_ids(chats))
        if not chat_ids:
            raise SystemExit("No history chats registered in configs/chats.yaml")
        targets = []
        for chat_id in chat_ids:
            target = paths.raw / chat_id
            if not target.exists():
                print(f"skip missing raw chat: {target}", file=sys.stderr)
                continue
            targets.append(target)
        return targets
    return [Path(a) for a in args]


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if args and args[0] in {"-h", "--help"}:
        print(
            "Usage:\n"
            "  python scripts/ingest.py --history\n"
            "  python scripts/ingest.py <chat_dir_or_chat.txt> [more...]\n"
            "\n"
            "With no args (or --history), ingest all chats with history: true.",
            file=sys.stderr,
        )
        return 2

    paths = Paths.discover()
    config = load_config(paths.configs / "default.yaml")
    preprocess = dict(config.get("preprocess") or {})
    targets = _resolve_targets(args, paths=paths)
    if not targets:
        print("No ingest targets found.", file=sys.stderr)
        return 2

    messages: list[Message] = []
    for target in targets:
        batch = parse_export(target, apply_filters=True, preprocess=preprocess)
        print(f"  {target}: {len(batch)} messages")
        messages.extend(batch)

    messages.sort(key=lambda m: (m.timestamp, m.chat_id, m.export_id or "", m.speaker))
    out_path = paths.processed / "messages.jsonl"
    _write_messages(out_path, messages)
    print(f"Wrote {len(messages)} messages -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
