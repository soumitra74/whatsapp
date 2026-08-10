#!/usr/bin/env python3
"""CLI stub: prepare RAG chunks."""

from __future__ import annotations

import sys

from whatsapp_llm.prepare import to_chunks


def main() -> int:
    try:
        to_chunks([])
    except NotImplementedError as exc:
        print(f"[prepare_rag] not implemented: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
