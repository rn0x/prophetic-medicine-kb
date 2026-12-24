#!/usr/bin/env python3
"""Minimal RAG-style retrieval over data/exports/rag/corpus_public.jsonl using keyword overlap.

This is a dependency-free baseline. For embeddings see scripts/build_embeddings.py.
Every retrieved chunk carries its source (page, section) so answers can cite the book.

Usage: python examples/python/build_rag.py "الحبة السوداء"
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data" / "exports" / "rag" / "corpus_public.jsonl"
sys.path.insert(0, str(ROOT / "src"))
from pmkb.normalize import normalize_arabic_search  # noqa: E402


def retrieve(query: str, k: int = 5) -> list[dict]:
    q_tokens = [t for t in normalize_arabic_search(query).split() if len(t) > 1]
    scored = []
    with open(CORPUS, encoding="utf-8") as fh:
        for line in fh:
            row = json.loads(line)
            text = normalize_arabic_search(row["text"])
            score = sum(text.count(t) for t in q_tokens)
            if score:
                scored.append((score, row))
    scored.sort(key=lambda x: (-x[0], x[1]["page_number"]))
    return [r for _, r in scored[:k]]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    q = sys.argv[1] if len(sys.argv) > 1 else "الحبة السوداء"
    for i, r in enumerate(retrieve(q), 1):
        print(f"[{i}] {r['source_ref']} | chunk={r['chunk_id']} | entities={r['entities'][:6]}")
        print("   ", r["text"][:260].replace("\n", " "), "…")


if __name__ == "__main__":
    main()
