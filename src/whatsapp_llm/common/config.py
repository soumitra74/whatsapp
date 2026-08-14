"""Load YAML configuration files and apply .env overrides."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from whatsapp_llm.common.errors import ConfigError

_ENV_LOADED = False


def _ensure_dotenv(project_root: Path | None = None) -> None:
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    if project_root is None:
        # Walk up from this file to find project .env / configs
        cur = Path(__file__).resolve().parent
        for candidate in [cur, *cur.parents]:
            if (candidate / "configs" / "default.yaml").is_file():
                project_root = candidate
                break
    if project_root is not None:
        load_dotenv(project_root / ".env", override=False)
    else:
        load_dotenv(override=False)
    _ENV_LOADED = True


def load_config(path: Path | str) -> dict[str, Any]:
    """Load project config YAML and overlay preprocess limits from the environment."""
    cfg_path = Path(path)
    _ensure_dotenv(cfg_path.resolve().parent.parent if cfg_path.is_file() else None)
    data = _load_yaml(path, label="config")
    return _apply_env_overrides(data)


def load_speakers(path: Path | str) -> dict[str, Any]:
    """Load speaker mapping YAML (e.g. configs/speakers.yaml)."""
    return _load_yaml(path, label="speakers")


def load_chats(path: Path | str) -> dict[str, Any]:
    """Load chat registry YAML (e.g. configs/chats.yaml)."""
    return _load_yaml(path, label="chats")


def _chat_entries(chats_config: dict[str, Any] | None) -> dict[str, Any]:
    chats = (chats_config or {}).get("chats") or {}
    return chats if isinstance(chats, dict) else {}


def _entry_flag(entry: Any, key: str, *, default: bool) -> bool:
    if not isinstance(entry, dict):
        return default
    if key not in entry:
        return default
    return bool(entry[key])


def training_chat_ids(chats_config: dict[str, Any] | None) -> set[str]:
    """Chat IDs enabled for LLM / style training (``train: true``)."""
    return {
        str(chat_id)
        for chat_id, entry in _chat_entries(chats_config).items()
        if _entry_flag(entry, "train", default=False)
    }


def history_chat_ids(chats_config: dict[str, Any] | None) -> set[str]:
    """Chat IDs enabled for the history calendar (default ``history: true``)."""
    return {
        str(chat_id)
        for chat_id, entry in _chat_entries(chats_config).items()
        if _entry_flag(entry, "history", default=True)
    }


def rag_chat_ids(chats_config: dict[str, Any] | None) -> set[str]:
    """Chat IDs enabled for RAG indexing (defaults to ``history`` flag)."""
    return {
        str(chat_id)
        for chat_id, entry in _chat_entries(chats_config).items()
        if _entry_flag(
            entry,
            "rag",
            default=_entry_flag(entry, "history", default=True),
        )
    }


def corpus_chat_ids(chats_config: dict[str, Any] | None) -> set[str]:
    """Union of history, train, and RAG chat IDs for ingest."""
    return (
        history_chat_ids(chats_config)
        | training_chat_ids(chats_config)
        | rag_chat_ids(chats_config)
    )


@dataclass(frozen=True)
class RoomInfo:
    """Resolved labels for a chat room (``export_id`` under a parent ``chat_id``)."""

    chat_id: str
    export_id: str
    parent_label: str
    room_label: str
    subgroup_id: str | None = None
    style_hint: str | None = None


def chat_label(chats_config: dict[str, Any] | None, chat_id: str) -> str:
    """Human label for a parent chat id."""
    entry = _chat_entries(chats_config).get(chat_id)
    if isinstance(entry, dict):
        label = entry.get("label")
        if isinstance(label, str) and label.strip():
            return label.strip()
    if isinstance(entry, str) and entry.strip():
        return entry.strip()
    return chat_id


def style_hint_for_chat(chats_config: dict[str, Any] | None, chat_id: str) -> str | None:
    entry = _chat_entries(chats_config).get(chat_id)
    if not isinstance(entry, dict):
        return None
    hint = entry.get("style_hint")
    if isinstance(hint, str) and hint.strip():
        return hint.strip()
    return None


def subgroup_index(
    chats_config: dict[str, Any] | None,
) -> dict[tuple[str, str], RoomInfo]:
    """Map ``(chat_id, export_id)`` to room metadata from ``configs/chats.yaml``."""
    index: dict[tuple[str, str], RoomInfo] = {}
    for chat_id, entry in _chat_entries(chats_config).items():
        parent_label = chat_label(chats_config, str(chat_id))
        hint = style_hint_for_chat(chats_config, str(chat_id))
        if not isinstance(entry, dict):
            continue
        subgroups = entry.get("subgroups") or {}
        if not isinstance(subgroups, dict):
            continue
        for sg_id, sg_entry in subgroups.items():
            if isinstance(sg_entry, dict):
                room_label = str(sg_entry.get("label") or sg_id)
                exports = sg_entry.get("exports") or []
            else:
                room_label = str(sg_id)
                exports = [sg_entry] if sg_entry else []
            for export_id in exports:
                key = (str(chat_id), str(export_id))
                index[key] = RoomInfo(
                    chat_id=str(chat_id),
                    export_id=str(export_id),
                    parent_label=parent_label,
                    room_label=room_label,
                    subgroup_id=str(sg_id),
                    style_hint=hint,
                )
    return index


def resolve_room(
    chat_id: str,
    export_id: str | None,
    chats_config: dict[str, Any] | None,
) -> RoomInfo:
    """Resolve room labels, falling back to ids when unmapped."""
    room_id = export_id or "(direct)"
    key = (chat_id, room_id)
    indexed = subgroup_index(chats_config).get(key)
    if indexed is not None:
        return indexed
    return RoomInfo(
        chat_id=chat_id,
        export_id=room_id,
        parent_label=chat_label(chats_config, chat_id),
        room_label=room_id,
        subgroup_id=None,
        style_hint=style_hint_for_chat(chats_config, chat_id),
    )


def _apply_env_overrides(data: dict[str, Any]) -> dict[str, Any]:
    preprocess = dict(data.get("preprocess") or {})
    preprocess["max_message_chars"] = _env_int(
        "PREPROCESS_MAX_MESSAGE_CHARS",
        default=500,
    )
    preprocess["max_message_lines"] = _env_int(
        "PREPROCESS_MAX_MESSAGE_LINES",
        default=6,
    )
    style = dict(data.get("style") or {})
    style["context_turns"] = _env_int("SFT_CONTEXT_TURNS", default=8)
    data = dict(data)
    data["preprocess"] = preprocess
    data["style"] = style
    return data


def _env_int(name: str, *, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"environment variable {name} must be an int, got {raw!r}") from exc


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
