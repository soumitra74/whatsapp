#!/usr/bin/env python3
"""CLI stub: run style fine-tuning."""

from __future__ import annotations

import sys

from whatsapp_llm.common.config import load_config
from whatsapp_llm.common.paths import Paths
from whatsapp_llm.train import train


def main() -> int:
    paths = Paths.discover()
    config = load_config(paths.configs / "default.yaml")
    try:
        train(config)
    except NotImplementedError as exc:
        print(f"[train] not implemented: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
