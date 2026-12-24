#!/usr/bin/env python3
"""Optional local embedding builder for the public RAG corpus.

Requires: pip install sentence-transformers (not bundled; no paid API is used).
Usage: python scripts/build_embeddings.py [--model sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2] [--limit N]
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pmkb.rag import build_embeddings  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=None)
    ap.add_argument("--corpus", default="data/exports/rag/corpus_public.jsonl")
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args()
    meta = build_embeddings(corpus_path=a.corpus, model_name=a.model, limit=a.limit)
    print(json.dumps(meta, ensure_ascii=False, indent=1))
