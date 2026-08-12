"""Tests for HistoryStore calendar / day merging logic."""

from datetime import datetime
from pathlib import Path

from web.history_store import HistoryStore, StoredMessage, _merge_ranges


def _msg(
    index: int,
    day: str,
    hour: int,
    speaker: str,
    text: str,
    *,
    is_me: bool,
    chat_id: str = "buddies",
    export_id: str | None = None,
) -> StoredMessage:
    ts = datetime.fromisoformat(f"{day}T{hour:02d}:00:00")
    return StoredMessage(
        index=index,
        chat_id=chat_id,
        timestamp=ts,
        speaker=speaker,
        text=text,
        is_me=is_me,
        day=day,
        export_id=export_id,
    )


def test_merge_ranges_overlaps():
    assert _merge_ranges([(0, 2), (2, 5), (10, 12)]) == [(0, 5), (10, 12)]


def test_calendar_counts_only_me():
    messages = [
        _msg(0, "2020-01-01", 10, "Other", "hi", is_me=False),
        _msg(1, "2020-01-01", 11, "Me", "yo", is_me=True),
        _msg(2, "2020-01-02", 9, "Me", "a", is_me=True),
        _msg(3, "2020-01-02", 10, "Me", "b", is_me=True),
    ]
    store = HistoryStore(messages, chat_labels={"buddies": "Buddies"}, context_n=1)
    cal = store.calendar()
    assert cal["days"]["2020-01-01"]["count"] == 1
    assert cal["days"]["2020-01-02"]["count"] == 2
    assert "2020-01-03" not in cal["days"]
    assert cal["years"] == ["2020"]


def test_day_view_merges_context_windows():
    # indices: 0 other, 1 me, 2 other, 3 me, 4 other  — with N=1 should merge all
    messages = [
        _msg(0, "2020-01-01", 9, "Other", "c0", is_me=False),
        _msg(1, "2020-01-01", 10, "Me", "m1", is_me=True),
        _msg(2, "2020-01-01", 11, "Other", "c2", is_me=False),
        _msg(3, "2020-01-01", 12, "Me", "m3", is_me=True),
        _msg(4, "2020-01-01", 13, "Other", "c4", is_me=False),
    ]
    store = HistoryStore(messages, chat_labels={"buddies": "Buddies"}, context_n=1)
    view = store.day_view("2020-01-01")
    assert view is not None
    texts = [m["text"] for h in view["hours"] for m in h["messages"]]
    assert texts == ["c0", "m1", "c2", "m3", "c4"]
    me_flags = [m["is_me"] for h in view["hours"] for m in h["messages"]]
    assert me_flags == [False, True, False, True, False]
    assert all(m["chat_label"] == "Buddies" for h in view["hours"] for m in h["messages"])


def test_day_view_context_stays_in_same_export():
    """±N must not pull neighbors from other exports just because global indices abut."""
    messages = [
        _msg(0, "2020-01-05", 9, "Other", "wrong-chat", is_me=False, export_id="amra"),
        _msg(1, "2020-01-05", 10, "Me", "anchor", is_me=True, export_id="ndp"),
        _msg(2, "2020-01-05", 11, "Other", "reply", is_me=False, export_id="ndp"),
    ]
    store = HistoryStore(messages, chat_labels={"buddies": "Buddies"}, context_n=5)
    view = store.day_view("2020-01-05")
    assert view is not None
    texts = [m["text"] for h in view["hours"] for m in h["messages"]]
    assert texts == ["anchor", "reply"]
    assert "wrong-chat" not in texts


def test_day_view_does_not_duplicate_other_active_days():
    """Messages that belong on another active day must not reappear as context."""
    messages = [
        _msg(0, "2020-01-01", 10, "Me", "jan1-me", is_me=True, export_id="ndp"),
        _msg(1, "2020-01-01", 11, "Other", "jan1-other", is_me=False, export_id="ndp"),
        _msg(2, "2020-01-05", 10, "Me", "jan5-me", is_me=True, export_id="ndp"),
        _msg(3, "2020-01-05", 11, "Other", "jan5-other", is_me=False, export_id="ndp"),
    ]
    store = HistoryStore(messages, context_n=5)
    view = store.day_view("2020-01-05")
    assert view is not None
    texts = [m["text"] for h in view["hours"] for m in h["messages"]]
    assert texts == ["jan5-me", "jan5-other"]
    assert "jan1-me" not in texts
    assert "jan1-other" not in texts


def test_day_view_context_zero_shows_all_chats_that_day():
    """HISTORY_CONTEXT_N=0: full day dump of every chat; ribbon still counts only me."""
    messages = [
        _msg(0, "2020-01-05", 8, "Other", "other-chat", is_me=False, export_id="amra"),
        _msg(1, "2020-01-05", 9, "Other", "before", is_me=False, export_id="ndp"),
        _msg(2, "2020-01-05", 10, "Me", "mine", is_me=True, export_id="ndp"),
        _msg(3, "2020-01-05", 11, "Other", "after", is_me=False, export_id="ndp"),
        _msg(4, "2020-01-06", 10, "Other", "next-day-only", is_me=False, export_id="amra"),
    ]
    store = HistoryStore(messages, context_n=0)
    view = store.day_view("2020-01-05")
    assert view is not None
    texts = [m["text"] for h in view["hours"] for m in h["messages"]]
    assert texts == ["other-chat", "before", "mine", "after"]
    assert view["context_n"] == 0
    # Day with zero of my messages is still not browseable / not on the ribbon.
    assert store.day_view("2020-01-06") is None
    cal = store.calendar()
    assert cal["days"]["2020-01-05"]["count"] == 1
    assert "2020-01-06" not in cal["days"]


def test_day_view_uses_subgroup_label_instead_of_chat():
    from web.history_store import SubgroupInfo

    messages = [
        _msg(0, "2020-01-01", 10, "Me", "hi", is_me=True, export_id="vs92"),
        _msg(1, "2020-01-01", 11, "Me", "yo", is_me=True, export_id="ndp-2019"),
    ]
    store = HistoryStore(
        messages,
        chat_labels={"buddies": "Buddies"},
        subgroups={
            ("buddies", "vs92"): SubgroupInfo(id="vs92", label="VS92"),
            ("buddies", "ndp-2019"): SubgroupInfo(id="ndp", label="NDP"),
        },
        context_n=1,
    )
    view = store.day_view("2020-01-01")
    assert view is not None
    msgs = [m for h in view["hours"] for m in h["messages"]]
    assert msgs[0]["chat_label"] == "VS92"
    assert msgs[0]["subgroup_id"] == "vs92"
    assert msgs[1]["chat_label"] == "NDP"
    assert msgs[1]["subgroup_id"] == "ndp"


def test_from_jsonl_resolves_subgroups(tmp_path: Path):
    path = tmp_path / "messages.jsonl"
    path.write_text(
        '{"chat_id":"buddies","export_id":"gaonwallon-2019","timestamp":"2020-01-01T10:00:00","speaker":"Me","text":"hi","media_path":null}\n',
        encoding="utf-8",
    )
    store = HistoryStore.from_jsonl(
        path,
        speakers={"me": ["Me"]},
        chats_config={
            "chats": {
                "buddies": {
                    "label": "Buddies",
                    "history": True,
                    "subgroups": {
                        "gaonwallon": {
                            "label": "Gaonwallon",
                            "exports": ["gaonwallon-2019"],
                        }
                    },
                }
            }
        },
        context_n=0,
    )
    view = store.day_view("2020-01-01")
    assert view is not None
    msg = view["hours"][0]["messages"][0]
    assert msg["subgroup_id"] == "gaonwallon"
    assert msg["chat_label"] == "Gaonwallon"


def test_from_jsonl_skips_non_history_chats(tmp_path: Path):
    path = tmp_path / "messages.jsonl"
    path.write_text(
        "\n".join(
            [
                '{"chat_id":"buddies","timestamp":"2020-01-01T10:00:00","speaker":"Me","text":"keep","media_path":null}',
                '{"chat_id":"honey","timestamp":"2020-01-01T11:00:00","speaker":"Me","text":"skip","media_path":null}',
            ]
        ),
        encoding="utf-8",
    )
    store = HistoryStore.from_jsonl(
        path,
        speakers={"me": ["Me"]},
        chats_config={
            "chats": {
                "buddies": {"label": "Buddies", "history": True},
            }
        },
        context_n=0,
    )
    assert store.calendar()["days"]["2020-01-01"]["count"] == 1
    assert all(m.chat_id == "buddies" for m in store.messages)


def test_day_view_neighbors_and_missing():
    messages = [
        _msg(0, "2020-01-01", 10, "Me", "a", is_me=True),
        _msg(1, "2020-01-05", 10, "Me", "b", is_me=True),
        _msg(2, "2020-01-10", 10, "Me", "c", is_me=True),
    ]
    store = HistoryStore(messages, context_n=0)
    mid = store.day_view("2020-01-05")
    assert mid is not None
    assert mid["prev_date"] == "2020-01-01"
    assert mid["next_date"] == "2020-01-10"
    assert store.day_view("2020-01-02") is None


def test_from_jsonl(tmp_path: Path):
    path = tmp_path / "messages.jsonl"
    path.write_text(
        "\n".join(
            [
                '{"chat_id":"buddies","timestamp":"2020-01-01T10:00:00","speaker":"Me","text":"hi","media_path":null}',
                '{"chat_id":"buddies","timestamp":"2020-01-01T11:00:00","speaker":"Other","text":"hey","media_path":null}',
            ]
        ),
        encoding="utf-8",
    )
    store = HistoryStore.from_jsonl(
        path,
        speakers={"me": ["Me"]},
        chats_config={"chats": {"buddies": {"label": "Buddies"}}},
        context_n=2,
    )
    assert store.calendar()["days"]["2020-01-01"]["count"] == 1
