#!/usr/bin/env python3
"""CLI stub: prepare style SFT examples."""

from __future__ import annotations

import sys

from whatsapp_llm.prepare import to_sft_examples


def main() -> int:
    try:
        to_sft_examples([])
    except NotImplementedError as exc:
        print(f"[prepare_sft] not implemented: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
