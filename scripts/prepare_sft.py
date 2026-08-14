#!/usr/bin/env python3
"""Prepare style SFT examples from data/processed/messages_train.jsonl."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from whatsapp_llm.common.config import load_chats, load_config, load_speakers
from whatsapp_llm.common.messages_io import load_train_messages
from whatsapp_llm.common.paths import Paths
from whatsapp_llm.prepare import to_sft_examples


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    paths = Paths.discover()
    messages_path = Path(args[0]) if args else paths.messages_train
    if not messages_path.is_file():
        print(f"messages file not found: {messages_path}", file=sys.stderr)
        return 2

    config = load_config(paths.configs / "default.yaml")
    speakers = load_speakers(paths.configs / "speakers.yaml")
    chats = load_chats(paths.configs / "chats.yaml")
    style = config.get("style") or {}
    context_turns = int(style.get("context_turns", 8))
    prompt_template = style.get("prompt_template")

    train_rows = load_train_messages(messages_path)
    messages = [msg for msg, _room in train_rows]
    rooms = {(msg.chat_id, msg.export_id or "(direct)"): room for msg, room in train_rows}
    examples = to_sft_examples(
        messages,
        speakers=speakers,
        chats_config=chats,
        rooms=rooms,
        prompt_template=prompt_template,
        context_turns=context_turns,
    )

    out_dir = paths.sft
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "style.jsonl"
    with out_path.open("w", encoding="utf-8") as fh:
        for ex in examples:
            fh.write(
                json.dumps(
                    {
                        "prompt": ex.prompt,
                        "completion": ex.completion,
                        "metadata": ex.metadata,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

    print(f"Wrote {len(examples)} SFT examples -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
