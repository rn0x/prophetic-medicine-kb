"""Stage 5: heuristic OCR quality assessment and review queue.

Nuqta (VLM OCR) does not emit per-word confidence, so quality is estimated from
text statistics (Arabic ratio, length relative to neighbouring pages, repetition)
and compared against optional Tesseract confidence when present. These scores are
heuristic proxies — never presented as engine confidence.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from typing import Any

from . import config
from .normalize import arabic_ratio, count_arabic_words, normalize_digits, strip_tashkeel


def _ngram_repetition(text: str, n: int = 8) -> int:
    words = re.findall(r"[\u0621-\u064a]+", strip_tashkeel(text))
    if len(words) < n * 4:
        return 0
    grams = Counter(tuple(words[i:i + n]) for i in range(len(words) - n + 1))
    return max(grams.values()) if grams else 0


def _lines_repeated(text: str) -> int:
    lines = [l.strip() for l in text.split("\n") if len(l.strip()) > 12]
    if not lines:
        return 0
    c = Counter(lines)
    return max(c.values())


def assess_page(rec: dict[str, Any], neighbor_chars: list[int], cfg: dict[str, Any]) -> dict[str, Any]:
    q = cfg["quality"]
    text = rec.get("text") or ""
    chars = len(text)
    ar = rec.get("arabic_ratio")
    if ar is None:
        ar = arabic_ratio(text)
    words = rec.get("arabic_words")
    if words is None:
        words = count_arabic_words(text)
    neighbor_median = sorted(neighbor_chars)[len(neighbor_chars) // 2] if neighbor_chars else 0
    flags: list[str] = []
    if rec.get("error"):
        flags.append("ocr_error")
    if chars < q["ocr_flag_chars_below"]:
        flags.append("short_text")
    if chars > 0 and ar < q["ocr_flag_arabic_ratio_below"]:
        flags.append("low_arabic_ratio")
    if neighbor_median >= 500 and chars < 0.45 * neighbor_median:
        flags.append("short_vs_neighbors")
    if neighbor_median >= 300 and chars > 2.4 * neighbor_median:
        flags.append("long_vs_neighbors")
    rep = _ngram_repetition(text)
    rep_lines = _lines_repeated(text)
    if rep >= 5:
        flags.append("repeated_ngrams")
    if rep_lines >= 4:
        flags.append("repeated_lines")
    if "\ufffd" in text:
        flags.append("replacement_chars")

    # heuristic score (0..1): length coverage, Arabic ratio, non-repetition
    coverage = 1.0 if neighbor_median == 0 else min(1.0, chars / max(1, neighbor_median))
    nonrep = 1.0 if rep < 3 else (0.6 if rep < 6 else 0.25)
    ar_component = min(1.0, max(0.0, (ar - 0.3) / 0.55))
    score = round(0.45 * coverage + 0.35 * ar_component + 0.20 * nonrep, 3)
    if rec.get("error"):
        score = 0.0
    if flags in ([],):
        priority = "none"
    else:
        hard = [f for f in flags if f in ("ocr_error", "short_text", "short_vs_neighbors", "repeated_ngrams", "repeated_lines")]
        priority = "high" if len(flags) >= 2 or hard else "medium"
    return {
        "page_number": rec["page_number"],
        "engine": rec.get("engine"),
        "text_chars": chars,
        "arabic_words": words,
        "arabic_ratio": round(ar, 4),
        "neighbor_median_chars": neighbor_median,
        "repeated_ngram_max": rep,
        "repeated_line_max": rep_lines,
        "mean_conf": rec.get("mean_conf"),
        "flags": flags,
        "heuristic_quality_score": score,
        "review_priority": priority,
        "error": rec.get("error"),
        "elapsed_s": rec.get("elapsed_s"),
        "quality_method": "heuristic_v1" + ("+tesseract_conf" if rec.get("mean_conf") is not None else ""),
    }


def assess_all() -> dict[str, Any]:
    cfg = config.load_pipeline()
    total = json.loads(config.path("data", "raw", "inspection.json").read_text(encoding="utf-8"))["page_count"]
    recs: dict[int, dict[str, Any]] = {}
    for p in range(1, total + 1):
        f = config.path("data", "raw", "ocr", f"p{p:04d}.json")
        if f.exists():
            recs[p] = json.loads(f.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for p in range(1, total + 1):
        if p not in recs:
            out.append({
                "page_number": p, "engine": None, "text_chars": 0, "arabic_words": 0, "arabic_ratio": 0.0,
                "neighbor_median_chars": 0, "repeated_ngram_max": 0, "repeated_line_max": 0, "mean_conf": None,
                "flags": ["no_ocr_record"], "heuristic_quality_score": 0.0, "review_priority": "high",
                "error": None, "elapsed_s": None, "quality_method": "heuristic_v1",
            })
            continue
        neigh = [len(recs[q].get("text") or "") for q in range(max(1, p - 3), min(total, p + 3) + 1) if q != p and q in recs and not recs[q].get("error")]
        out.append(assess_page(recs[p], neigh, cfg))

    flagged = [o for o in out if o["flags"]]
    review_queue = sorted(
        [o for o in out if o["review_priority"] in ("high", "medium")],
        key=lambda o: ({"high": 0, "medium": 1, "none": 2}[o["review_priority"]], o["heuristic_quality_score"]),
    )
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pages_total": total,
        "pages_with_ocr_record": len(recs),
        "pages_flagged": len(flagged),
        "pages_high_priority": sum(1 for o in out if o["review_priority"] == "high"),
        "pages_medium_priority": sum(1 for o in out if o["review_priority"] == "medium"),
        "flag_counts": dict(Counter(f for o in out for f in o["flags"])),
        "mean_heuristic_quality_score": round(sum(o["heuristic_quality_score"] for o in out) / max(1, len(out)), 3),
        "mean_text_chars": round(sum(o["text_chars"] for o in out) / max(1, len(out)), 1),
        "pages": out,
    }
    outp = config.path("data", "processed", "page_quality.json")
    outp.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    reviewp = config.path("data", "review", "ocr_review_queue.json")
    reviewp.write_text(json.dumps({
        "generated_at": summary["generated_at"],
        "criteria": cfg["quality"],
        "items": [{"page_number": o["page_number"], "priority": o["review_priority"], "flags": o["flags"],
                   "heuristic_quality_score": o["heuristic_quality_score"], "text_chars": o["text_chars"]}
                  for o in review_queue],
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    return summary
