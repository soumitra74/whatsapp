"""Load YAML configuration files."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from whatsapp_llm.common.errors import ConfigError


def load_config(path: Path | str) -> dict[str, Any]:
    """Load project config YAML (e.g. configs/default.yaml)."""
    return _load_yaml(path, label="config")


def load_speakers(path: Path | str) -> dict[str, Any]:
    """Load speaker mapping YAML (e.g. configs/speakers.yaml)."""
    return _load_yaml(path, label="speakers")


def load_chats(path: Path | str) -> dict[str, Any]:
    """Load chat registry YAML (e.g. configs/chats.yaml)."""
    return _load_yaml(path, label="chats")


def _load_yaml(path: Path | str, *, label: str) -> dict[str, Any]:
    cfg_path = Path(path)
    if not cfg_path.is_file():
        raise ConfigError(f"{label} file not found: {cfg_path}")
    try:
        with cfg_path.open(encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
    except yaml.YAMLError as exc:
        raise ConfigError(f"invalid {label} YAML: {cfg_path}") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"{label} must be a mapping: {cfg_path}")
    return data
