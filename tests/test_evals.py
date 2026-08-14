"""Tests for the evals module (offline metrics + runners)."""

from __future__ import annotations

import json
from pathlib import Path

from whatsapp_llm.common.types import Chunk
from whatsapp_llm.evals.corpus import audit_sft_file
from whatsapp_llm.evals.metrics import (
    answer_grounding_score,
    mean_reciprocal_rank,
    precision_at_k,
    recall_at_k,
)
from whatsapp_llm.evals.retrieval import run_retrieval_eval
from whatsapp_llm.evals.style import run_style_eval
from whatsapp_llm.evals.types import RetrievalCase, StyleCase


def test_retrieval_metrics():
    retrieved = ["a", "b", "c"]
    relevant = {"a", "c", "z"}
    # top2={a,b} ∩ relevant={a} → recall 1/3, precision 1/2
    assert recall_at_k(retrieved, relevant, k=2) == 1 / 3
    assert precision_at_k(retrieved, relevant, k=2) == 0.5
    assert mean_reciprocal_rank(["x", "a", "c"], {"a"}) == 0.5


def test_answer_grounding_score():
    ctx = "We meet at the cafe on Saturday evening."
    good = "meet at the cafe on Saturday"
    bad = "quantum entanglement on Mars"
    assert answer_grounding_score(good, [ctx]) > answer_grounding_score(bad, [ctx])


def test_run_retrieval_eval_with_fake_store():
    class FakeEmbedder:
        def embed(self, texts):
            return [[float(len(t))] for t in texts]

    class FakeStore:
        def __init__(self):
            self._chunks = [
                Chunk(id="c1", text="budget discussion", metadata={"chat_id": "buddies"}),
                Chunk(id="c2", text="weekend trek plan", metadata={"chat_id": "buddies"}),
                Chunk(id="c3", text="unrelated", metadata={"chat_id": "other"}),
            ]

        def upsert(self, chunks, embeddings):
            return None

        def search(self, query_embedding, *, k=5, filters=None):
            chat = (filters or {}).get("chat_id")
            items = self._chunks
            if chat:
                items = [c for c in items if c.metadata.get("chat_id") == chat]
            return items[:k]

    cases = [
        RetrievalCase(
            id="r1",
            query="weekend trek",
            chat_id="buddies",
            relevant_chunk_ids=["c2"],
            k=2,
        )
    ]
    report = run_retrieval_eval(cases, embedder=FakeEmbedder(), store=FakeStore())
    assert report.suite == "retrieval"
    assert report.metrics["recall_at_k"] > 0
    assert report.n_cases == 1


def test_run_style_eval_with_fake_generator():
    def gen(prompt: str, *, chat_id: str, context=None) -> str:
        return "short reply ok"

    cases = [
        StyleCase(
            id="s1",
            chat_id="buddies",
            prompt="Chat: Buddies\n\nAlice: hi\n\nMe:",
            reference_completion="hey",
            max_chars=100,
            max_lines=4,
        )
    ]
    report = run_style_eval(cases, generate_fn=gen)
    assert report.suite == "style"
    assert report.metrics["pass_rate"] == 1.0


def test_audit_sft_file(tmp_path: Path):
    path = tmp_path / "style.jsonl"
    rows = [
        {
            "prompt": "Group: Buddies\nRoom: vs92\nRespond as me\n\nAlice: hi\n\nMe:",
            "completion": "hello there",
            "metadata": {"chat_id": "buddies", "export_id": "vs92"},
        },
        {
            "prompt": "no chat label here",
            "completion": "image omitted",
            "metadata": {"chat_id": "buddies"},
        },
    ]
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    report = audit_sft_file(path)
    assert report.suite == "corpus_sft"
    assert report.n_cases == 2
    assert report.metrics["media_placeholder_rate"] == 0.5
    assert report.metrics["missing_group_label_rate"] == 0.5
