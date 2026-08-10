#!/usr/bin/env python3
"""Run evaluation suites.

Examples:
  python scripts/eval.py corpus
  python scripts/eval.py style --dataset evals/datasets/style_smoke.jsonl
  python scripts/eval.py retrieval --dataset evals/datasets/retrieval_smoke.jsonl
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from whatsapp_llm.common.config import load_config
from whatsapp_llm.common.errors import NotImplementedStageError
from whatsapp_llm.common.paths import Paths
from whatsapp_llm.evals import (
    audit_sft_file,
    format_summary,
    load_retrieval_cases,
    load_style_cases,
    run_retrieval_eval,
    run_style_eval,
    write_report,
)
from whatsapp_llm.infer import generate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="whatsapp-llm evals")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_corpus = sub.add_parser("corpus", help="Audit SFT JSONL quality")
    p_corpus.add_argument(
        "--sft",
        type=Path,
        default=None,
        help="Path to style.jsonl (default: data/processed/sft/style.jsonl)",
    )

    p_style = sub.add_parser("style", help="Run style generation eval cases")
    p_style.add_argument(
        "--dataset",
        type=Path,
        default=Path("evals/datasets/style_smoke.jsonl"),
    )

    p_ret = sub.add_parser("retrieval", help="Run retrieval eval (needs RAG backend)")
    p_ret.add_argument(
        "--dataset",
        type=Path,
        default=Path("evals/datasets/retrieval_smoke.jsonl"),
    )

    args = parser.parse_args(argv)
    paths = Paths.discover()
    out_dir = paths.root / "data" / "processed" / "evals"
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.cmd == "corpus":
        cfg = load_config(paths.configs / "default.yaml")
        pp = cfg.get("preprocess") or {}
        sft_path = args.sft or (paths.sft / "style.jsonl")
        report = audit_sft_file(
            sft_path,
            max_chars=int(pp.get("max_message_chars", 500)),
            max_lines=int(pp.get("max_message_lines", 6)),
        )
        out = write_report(report, out_dir / "corpus_sft.json")
        print(format_summary(report))
        print(f"wrote {out}")
        return 0 if report.metrics.get("pass_rate", 0) >= 0.95 else 1

    if args.cmd == "style":
        cases = load_style_cases(args.dataset)

        def _gen(prompt: str, *, chat_id: str, context=None) -> str:
            return generate(prompt, chat_id=chat_id, context=context)

        try:
            report = run_style_eval(cases, generate_fn=_gen)
        except NotImplementedStageError as exc:
            print(f"[eval style] generator not ready: {exc}", file=sys.stderr)
            print(
                "Tip: after Colab training, wire infer.generate to your LoRA adapter.",
                file=sys.stderr,
            )
            return 2
        out = write_report(report, out_dir / "style.json")
        print(format_summary(report))
        print(f"wrote {out}")
        return 0 if report.metrics.get("pass_rate", 0) >= 0.8 else 1

    if args.cmd == "retrieval":
        cases = load_retrieval_cases(args.dataset)
        print(
            "[eval retrieval] No concrete Embedder/VectorStore backend yet.\n"
            "Implement rag backends, then call run_retrieval_eval(...) from a script.\n"
            f"Loaded {len(cases)} gold cases from {args.dataset}",
            file=sys.stderr,
        )
        return 2

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
