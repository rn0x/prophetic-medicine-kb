#!/usr/bin/env python3
"""Fill {{TOKEN}} placeholders in README.md / README_EN.md / release notes with real numbers.

All values are computed from the public export and generated reports, so documentation never
drifts from the data. Run after build-db/export/rag/training/validate and pytest collection.
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def j(rel: str, default=None):
    p = ROOT / rel
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def count_tests() -> int:
    n = 0
    for p in sorted((ROOT / "tests").glob("test_*.py")):
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        n += sum(1 for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"))
    return n


def main() -> int:
    cov = j("data/review/coverage.json")
    if not cov:
        print("coverage.json missing; run: python -m pmkb validate")
        return 1
    rep = j("data/review/validation_report.json", {})
    rag = j("data/exports/rag/manifest.json", {})
    train = j("data/exports/training/stats.json", {})
    pub = j("data/exports/public/manifest.json", {"table_counts": {}})
    tc = pub.get("table_counts", {}) or {}
    structure = j("data/processed/structure.json", {})
    book = j("config/book.json", {}) or {}
    version = (book.get("project") or {}).get("version") or "0.3.0"
    tokens = {
        "VERSION": version,
        "TOTAL_PAGES": cov["ocr"]["total_pages"],
        "PASSAGES_PUBLIC": tc.get("passages", cov["structure"]["passages_public"]),
        "ENTITIES": tc.get("entities", ""),
        "CARDS": tc.get("knowledge_cards", ""),
        "HADITHS": tc.get("hadiths", ""),
        "QURAN_PUBLIC": tc.get("quran_references", ""),
        "CLAIMS_PUBLIC": tc.get("claims", ""),
        "SAFETY_PUBLIC": tc.get("safety_notes", ""),
        "RECIPES": tc.get("recipes", ""),
        "IMAGES_PUBLIC": tc.get("images", ""),
        "IMAGES_LICENSED": cov.get("images", {}).get("publishable", ""),
        "TAX_PUBLIC": tc.get("taxonomy_verifications", ""),
        "TAX_TOTAL": cov.get("taxonomy_verification", {}).get("names_total", 98),
        "CHAPTERS_PUBLIC": tc.get("chapters", ""),
        "SECTIONS_PUBLIC": tc.get("sections", ""),
        "RELATIONS_PUBLIC": tc.get("relations", ""),
        "TABLES": len([t for t in tc if t != "meta"]),
        "CHECKS_PASSED": rep.get("checks_passed", ""),
        "CHECKS_TOTAL": rep.get("checks_total", ""),
        "TESTS_COUNT": count_tests(),
        "RAG_CHUNKS": rag.get("chunks_public", ""),
        "TRAIN_ITEMS": train.get("total", ""),
        "HINTS_TOTAL": cov.get("takhrij_hints_local", {}).get("hints_total", ""),
        "FOOTNOTES_PAGES": structure.get("pages_with_footnotes_separated", 0),
    }
    targets = ["README.md", "README_EN.md", "docs/release-notes-v0.3.0.md"]
    for rel in targets:
        p = ROOT / rel
        if not p.exists():
            continue
        t = p.read_text(encoding="utf-8")
        for key, val in tokens.items():
            t = t.replace("{{" + key + "}}", str(val))
        left = sorted(set(__import__("re").findall(r"\{\{[A-Z_]+\}\}", t)))
        if left:
            print(f"WARN unresolved tokens in {rel}: {left}")
        p.write_text(t, encoding="utf-8")
    print("filled tokens:", json.dumps(tokens, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
