"""In-memory index of processed WhatsApp messages for the history calendar UI."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from whatsapp_llm.common.config import history_chat_ids, load_chats, load_speakers


@dataclass(frozen=True)
class StoredMessage:
    index: int
    chat_id: str
    timestamp: datetime
    speaker: str
    text: str
    is_me: bool
    day: str  # YYYY-MM-DD
    export_id: str | None = None


@dataclass(frozen=True)
class SubgroupInfo:
    id: str
    label: str


def _parse_ts(raw: str) -> datetime:
    # messages_history.jsonl uses ISO without timezone, e.g. 2017-05-17T09:57:53
    return datetime.fromisoformat(raw)


def _me_names(speakers: dict[str, Any] | None) -> set[str]:
    if not speakers:
        return set()
    me = speakers.get("me") or []
    if isinstance(me, str):
        me = [me]
    names = {str(n).strip() for n in me if str(n).strip()}
    aliases = speakers.get("aliases") or {}
    if isinstance(aliases, dict):
        for alias, canonical in aliases.items():
            if str(canonical).strip() in names:
                names.add(str(alias).strip())
    return names


def _chat_labels(chats_cfg: dict[str, Any] | None) -> dict[str, str]:
    labels: dict[str, str] = {}
    chats = (chats_cfg or {}).get("chats") or {}
    for chat_id, entry in chats.items():
        if isinstance(entry, dict):
            labels[str(chat_id)] = str(entry.get("label") or chat_id)
        elif isinstance(entry, str):
            labels[str(chat_id)] = entry
        else:
            labels[str(chat_id)] = str(chat_id)
    return labels


def _subgroup_index(
    chats_cfg: dict[str, Any] | None,
) -> dict[tuple[str, str], SubgroupInfo]:
    """Map (chat_id, export_id) → subgroup for history UI tags."""
    index: dict[tuple[str, str], SubgroupInfo] = {}
    chats = (chats_cfg or {}).get("chats") or {}
    for chat_id, entry in chats.items():
        if not isinstance(entry, dict):
            continue
        subgroups = entry.get("subgroups") or {}
        if not isinstance(subgroups, dict):
            continue
        for sg_id, sg_entry in subgroups.items():
            if isinstance(sg_entry, dict):
                label = str(sg_entry.get("label") or sg_id)
                exports = sg_entry.get("exports") or []
            else:
                label = str(sg_id)
                exports = [sg_entry] if sg_entry else []
            info = SubgroupInfo(id=str(sg_id), label=label)
            for export_id in exports:
                index[(str(chat_id), str(export_id))] = info
    return index

def _heatmap_level(count: int, max_count: int) -> int:
    """Map count to GitHub-like levels 0..4."""
    if count <= 0 or max_count <= 0:
        return 0
    ratio = count / max_count
    if ratio <= 0.25:
        return 1
    if ratio <= 0.5:
        return 2
    if ratio <= 0.75:
        return 3
    return 4


def _merge_ranges(ranges: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not ranges:
        return []
    ordered = sorted(ranges)
    merged: list[tuple[int, int]] = [ordered[0]]
    for start, end in ordered[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end + 1:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))
    return merged


class HistoryStore:
    """Load messages once and answer calendar / day queries."""

    def __init__(
        self,
        messages: list[StoredMessage],
        *,
        chat_labels: dict[str, str] | None = None,
        subgroups: dict[tuple[str, str], SubgroupInfo] | None = None,
        context_n: int = 5,
    ) -> None:
        self.messages = messages
        self.chat_labels = chat_labels or {}
        self.subgroups = subgroups or {}
        self.context_n = max(0, int(context_n))
        self._day_counts: dict[str, int] = {}
        self._day_my_indices: dict[str, list[int]] = {}
        self._day_all_indices: dict[str, list[int]] = {}
        self._active_days: list[str] = []
        self._thread_indices: dict[tuple[str, str | None], list[int]] = {}
        self._index_in_thread: dict[int, int] = {}
        self._rebuild_indexes()

    @classmethod
    def from_jsonl(
        cls,
        path: Path | str,
        *,
        speakers: dict[str, Any] | None = None,
        chats_config: dict[str, Any] | None = None,
        context_n: int = 5,
    ) -> HistoryStore:
        me = _me_names(speakers)
        labels = _chat_labels(chats_config)
        subgroups = _subgroup_index(chats_config)
        allowed_history = history_chat_ids(chats_config) if chats_config else None
        messages: list[StoredMessage] = []
        with Path(path).open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                chat_id = str(row.get("chat_id") or "")
                if allowed_history is not None and chat_id not in allowed_history:
                    continue
                ts = _parse_ts(str(row["timestamp"]))
                speaker = str(row.get("speaker") or "")
                export_raw = row.get("export_id")
                export_id = str(export_raw) if export_raw else None
                messages.append(
                    StoredMessage(
                        index=len(messages),
                        chat_id=chat_id,
                        timestamp=ts,
                        speaker=speaker,
                        text=str(row.get("text") or ""),
                        is_me=speaker in me,
                        day=ts.date().isoformat(),
                        export_id=export_id,
                    )
                )
        return cls(
            messages,
            chat_labels=labels,
            subgroups=subgroups,
            context_n=context_n,
        )

    def _rebuild_indexes(self) -> None:
        counts: dict[str, int] = {}
        by_day: dict[str, list[int]] = {}
        all_by_day: dict[str, list[int]] = {}
        by_thread: dict[tuple[str, str | None], list[int]] = {}
        index_in_thread: dict[int, int] = {}
        for msg in self.messages:
            all_by_day.setdefault(msg.day, []).append(msg.index)
            thread_key = (msg.chat_id, msg.export_id)
            pos = len(by_thread.setdefault(thread_key, []))
            by_thread[thread_key].append(msg.index)
            index_in_thread[msg.index] = pos
            if not msg.is_me:
                continue
            counts[msg.day] = counts.get(msg.day, 0) + 1
            by_day.setdefault(msg.day, []).append(msg.index)
        self._day_counts = counts
        self._day_my_indices = by_day
        self._day_all_indices = all_by_day
        self._active_days = sorted(by_day.keys())
        self._thread_indices = by_thread
        self._index_in_thread = index_in_thread

    def calendar(self) -> dict[str, Any]:
        max_count = max(self._day_counts.values()) if self._day_counts else 0
        days = {
            day: {
                "count": count,
                "level": _heatmap_level(count, max_count),
            }
            for day, count in self._day_counts.items()
        }
        years = sorted({d[:4] for d in self._active_days})
        return {
            "days": days,
            "years": years,
            "max_count": max_count,
            "context_n": self.context_n,
            "active_day_count": len(self._active_days),
        }

    def active_days(self) -> list[str]:
        return list(self._active_days)

    def search(self, query: str, *, limit: int = 100) -> dict[str, Any]:
        """Case-insensitive substring search; newest matches first."""
        q = (query or "").strip()
        limit = max(0, int(limit))
        if not q:
            return {"query": q, "total": 0, "limit": limit, "messages": []}
        needle = q.lower()
        matched = [m for m in self.messages if needle in m.text.lower()]
        matched.reverse()
        return {
            "query": q,
            "total": len(matched),
            "limit": limit,
            "messages": [self._serialize(m) for m in matched[:limit]],
        }

    def neighbor_day(self, day: str, *, direction: str) -> str | None:
        if day not in self._day_my_indices:
            return None
        idx = self._active_days.index(day)
        if direction == "prev":
            return self._active_days[idx - 1] if idx > 0 else None
        if direction == "next":
            return self._active_days[idx + 1] if idx + 1 < len(self._active_days) else None
        raise ValueError("direction must be 'prev' or 'next'")

    def day_view(self, day: str) -> dict[str, Any] | None:
        if day not in self._day_my_indices:
            return None
        n = self.context_n

        if n == 0:
            # Full transcript for the day across all chats; ribbon stays me-only.
            selected = [self.messages[i] for i in self._day_all_indices.get(day, [])]
        else:
            # ±N within the same (chat_id, export_id) thread only, and only messages
            # from this calendar day — avoids cross-chat bleed and day-section dupes.
            my_indices = self._day_my_indices[day]
            selected_indices: set[int] = set()
            thread_ranges: dict[tuple[str, str | None], list[tuple[int, int]]] = {}
            for i in my_indices:
                msg = self.messages[i]
                thread_key = (msg.chat_id, msg.export_id)
                thread = self._thread_indices.get(thread_key) or [i]
                pos = self._index_in_thread.get(i, 0)
                start = max(0, pos - n)
                end = min(len(thread) - 1, pos + n)
                thread_ranges.setdefault(thread_key, []).append((start, end))

            for thread_key, ranges in thread_ranges.items():
                thread = self._thread_indices.get(thread_key) or []
                for start, end in _merge_ranges(ranges):
                    for t_pos in range(start, end + 1):
                        idx = thread[t_pos]
                        if self.messages[idx].day == day:
                            selected_indices.add(idx)

            selected = [self.messages[i] for i in sorted(selected_indices)]

        hours: dict[str, list[dict[str, Any]]] = {}
        for msg in selected:
            hour_key = msg.timestamp.strftime("%Y-%m-%dT%H:00")
            hours.setdefault(hour_key, []).append(self._serialize(msg))

        hour_blocks = [
            {"hour": key, "messages": hours[key]}
            for key in sorted(hours.keys())
        ]

        return {
            "date": day,
            "count": self._day_counts.get(day, 0),
            "context_n": self.context_n,
            "prev_date": self.neighbor_day(day, direction="prev"),
            "next_date": self.neighbor_day(day, direction="next"),
            "hours": hour_blocks,
        }

    def _resolve_subgroup(self, msg: StoredMessage) -> SubgroupInfo | None:
        if not msg.export_id:
            return None
        return self.subgroups.get((msg.chat_id, msg.export_id))

    def _serialize(self, msg: StoredMessage) -> dict[str, Any]:
        subgroup = self._resolve_subgroup(msg)
        chat_fallback = self.chat_labels.get(msg.chat_id, msg.chat_id)
        # Prefer subgroup tag over parent chat label (e.g. VS92 instead of Buddies).
        display_label = subgroup.label if subgroup else chat_fallback
        return {
            "chat_id": msg.chat_id,
            "export_id": msg.export_id,
            "chat_label": display_label,
            "subgroup_id": subgroup.id if subgroup else None,
            "subgroup_label": subgroup.label if subgroup else None,
            "timestamp": msg.timestamp.isoformat(timespec="seconds"),
            "speaker": msg.speaker,
            "text": msg.text,
            "is_me": msg.is_me,
            "day": msg.day,
        }


_STORE: HistoryStore | None = None


def get_history_store(*, project_root: Path, reload: bool = False) -> HistoryStore:
    global _STORE
    if _STORE is not None and not reload:
        return _STORE

    messages_path = Path(
        os.environ.get("MESSAGES_HISTORY_JSONL_PATH")
        or os.environ.get("MESSAGES_JSONL_PATH")
        or (project_root / "data" / "processed" / "messages_history.jsonl")
    )
    speakers_path = Path(
        os.environ.get("SPEAKERS_CONFIG_PATH")
        or (project_root / "configs" / "speakers.yaml")
    )
    chats_path = Path(
        os.environ.get("CHATS_CONFIG_PATH")
        or (project_root / "configs" / "chats.yaml")
    )
    context_n = int(os.environ.get("HISTORY_CONTEXT_N") or "5")

    speakers = load_speakers(speakers_path) if speakers_path.is_file() else {}
    chats_cfg = load_chats(chats_path) if chats_path.is_file() else {}
    _STORE = HistoryStore.from_jsonl(
        messages_path,
        speakers=speakers,
        chats_config=chats_cfg,
        context_n=context_n,
    )
    return _STORE


def reset_history_store() -> None:
    global _STORE
    _STORE = None
