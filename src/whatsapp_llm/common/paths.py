"""Filesystem path helpers rooted at the project directory."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Paths:
    """Resolved project paths for data and configs."""

    root: Path
    configs: Path
    raw: Path
    processed: Path
    sft: Path
    chunks: Path

    @classmethod
    def from_root(cls, root: Path | str) -> Paths:
        root_path = Path(root).resolve()
        processed = root_path / "data" / "processed"
        return cls(
            root=root_path,
            configs=root_path / "configs",
            raw=root_path / "data" / "raw",
            processed=processed,
            sft=processed / "sft",
            chunks=processed / "chunks",
        )

    @property
    def messages_history(self) -> Path:
        return self.processed / "messages_history.jsonl"

    @property
    def messages_rag(self) -> Path:
        return self.processed / "messages_rag.jsonl"

    @property
    def messages_train(self) -> Path:
        return self.processed / "messages_train.jsonl"

    @classmethod
    def discover(cls, start: Path | str | None = None) -> Paths:
        """Walk up from *start* (or this file) until `configs/default.yaml` is found."""
        cur = Path(start or __file__).resolve()
        if cur.is_file():
            cur = cur.parent
        for candidate in [cur, *cur.parents]:
            if (candidate / "configs" / "default.yaml").is_file():
                return cls.from_root(candidate)
        raise FileNotFoundError(
            "Could not find project root (missing configs/default.yaml)."
        )
