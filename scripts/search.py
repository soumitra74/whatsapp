#!/usr/bin/env python3
"""CLI stub: search past chats (RAG)."""

from __future__ import annotations

import sys


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    query = " ".join(args) if args else ""
    print(
        f"[search] not implemented (vector store TBD). query={query!r}",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
