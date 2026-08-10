"""Serialize and print eval reports."""

from __future__ import annotations

import json
from pathlib import Path

from whatsapp_llm.evals.types import EvalReport


def write_report(report: EvalReport, path: Path | str) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def format_summary(report: EvalReport) -> str:
    lines = [
        f"suite={report.suite}",
        f"n_cases={report.n_cases}",
    ]
    for key, value in sorted(report.metrics.items()):
        if isinstance(value, float):
            lines.append(f"{key}={value:.4f}")
        else:
            lines.append(f"{key}={value}")
    for note in report.notes:
        lines.append(f"note: {note}")
    return "\n".join(lines)
