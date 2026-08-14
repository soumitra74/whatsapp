#!/usr/bin/env python3
"""Ingest WhatsApp exports → processed message JSONL artifacts.

Writes three files under ``data/processed/``:

- ``messages_history.jsonl`` — global time order (history calendar)
- ``messages_rag.jsonl`` — grouped per chat room (RAG indexing)
- ``messages_train.jsonl`` — grouped per chat room with parent-group hints (SFT)
"""

from __future__ import annotations

import sys
from pathlib import Path

from whatsapp_llm.common.config import (
    corpus_chat_ids,
    history_chat_ids,
    load_chats,
    load_config,
    rag_chat_ids,
    training_chat_ids,
)
from whatsapp_llm.common.messages_io import build_corpus_files, write_jsonl
from whatsapp_llm.common.paths import Paths
from whatsapp_llm.common.types import Message
from whatsapp_llm.ingest import parse_export


def _resolve_targets(args: list[str], *, paths: Paths) -> list[Path]:
    if not args or args[0] in {"--all", "--history"}:
        chats = load_chats(paths.configs / "chats.yaml")
        chat_ids = sorted(corpus_chat_ids(chats))
        if not chat_ids:
            raise SystemExit("No chats registered in configs/chats.yaml")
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
            "  python scripts/ingest.py [--all|--history]\n"
            "  python scripts/ingest.py <chat_dir_or_chat.txt> [more...]\n"
            "\n"
            "With no args (or --all/--history), ingest all registered corpus chats\n"
            "and write messages_history.jsonl, messages_rag.jsonl, messages_train.jsonl.",
            file=sys.stderr,
        )
        return 2

    paths = Paths.discover()
    config = load_config(paths.configs / "default.yaml")
    chats = load_chats(paths.configs / "chats.yaml")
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

    history_rows, rag_rows, train_rows = build_corpus_files(
        messages,
        chats_config=chats,
        history_ids=history_chat_ids(chats),
        rag_ids=rag_chat_ids(chats),
        train_ids=training_chat_ids(chats),
    )

    write_jsonl(paths.messages_history, history_rows)
    write_jsonl(paths.messages_rag, rag_rows)
    write_jsonl(paths.messages_train, train_rows)

    print(f"Wrote {len(history_rows)} messages -> {paths.messages_history}")
    print(f"Wrote {len(rag_rows)} messages -> {paths.messages_rag}")
    print(f"Wrote {len(train_rows)} messages -> {paths.messages_train}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
