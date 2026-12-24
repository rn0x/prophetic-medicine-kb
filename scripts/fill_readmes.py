#!/usr/bin/env python3
"""Fill README tokens with real numbers from generated reports (coverage, manifests, training stats)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def j(rel: str, default=None):
    p = ROOT / rel
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def main() -> int:
    cov = j("data/review/coverage.json")
    if not cov:
        print("coverage.json missing; run: python -m pmkb validate")
        return 1
    rep = j("data/review/validation_report.json", {})
    rag = j("data/exports/rag/manifest.json", {})
    train = j("data/exports/training/stats.json", {})
    pubman = j("data/exports/public/manifest.json", {"table_counts": {}})
    o, s, e, k, im = cov["ocr"], cov["structure"], cov["entities"], cov["knowledge"], cov["images"]
    claim_types = " · ".join(f"{a} {b}" for a, b in k["claims_by_type"].items())
    tokens = {
        "TOTAL_PAGES": o["total_pages"],
        "PAGES_OK": o["pages_extracted"],
        "PHOTO_PAGES": o["pages_with_empty_ocr_are_photo_plates"],
        "OCR_FLAGGED": o["pages_flagged_for_review"],
        "CHAPTERS": s["chapters"], "SECTIONS": s["sections"],
        "PASSAGES": s["passages"], "PASSAGES_PUBLIC": s["passages_public"],
        "ENTITIES_TOTAL": e["total"], "ENTITIES_MATCHED": e["matched_in_text"],
        "PLANTS": e["plants"], "FOODS": e["foods"], "DISEASES": e["diseases_symptoms"], "METHODS": e["treatment_methods"],
        "SCIENTIFIC": e["with_scientific_name"],
        "CLAIMS": k["claims"], "CLAIM_TYPES": claim_types,
        "HADITHS": k["hadiths"], "QURAN": k["quran_references"], "QURAN_SURAH": k["quran_with_surah_ayah"],
        "RECIPES": k["recipes_and_formulas"], "RELATIONS": k["relations"], "CITATIONS": k["citations"],
        "CARDS": k["knowledge_cards"], "CARDS_PUBLIC": k["cards_public"],
        "IMAGES_LICENSED": im["publishable"], "IMAGES_PUBLIC": (pubman.get("table_counts", {}) or {}).get("images", ""), "BOOK_IMAGES": im["book_scan_candidates"],
        "TAXONOMY_ROWS": (cov.get("taxonomy_verification", {}) or {}).get("verification_rows", ""), "TAXONOMY_NAMES": (cov.get("taxonomy_verification", {}) or {}).get("names_total", ""),
        "DB_TABLES": len([t for t in pubman.get("table_counts", {}) if t not in ("meta",)]),
        "RAG_CHUNKS": rag.get("chunks_public", ""),
        "TRAIN_ITEMS": train.get("total", ""),
        "CHECKS_PASSED": rep.get("checks_passed", ""), "CHECKS_TOTAL": rep.get("checks_total", ""),
    }
    targets = ["README.md", "README_AR.md", "README_EN.md", "docs/release-notes-v0.2.0.md"]
    for rel in targets:
        p = ROOT / rel
        if not p.exists():
            continue
        t = p.read_text(encoding="utf-8")
        for key, val in tokens.items():
            t = t.replace(f"@@{key}@@", str(val))
        left = re.findall(r"@@[A-Z_]+@@", t)
        if left:
            print(f"WARN unresolved tokens in {rel}: {sorted(set(left))}")
        p.write_text(t, encoding="utf-8")
    print("filled tokens:", json.dumps(tokens, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
