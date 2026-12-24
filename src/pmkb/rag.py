"""Stage 18: RAG-ready corpus + optional local embeddings (never required)."""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import config
from .normalize import normalize_arabic_search


def _load_jsonl(p: Path) -> list[dict[str, Any]]:
    if not p.exists():
        return []
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def merge_quote_fragments(passages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge adjacent passages on the same page when a « quote or ﴿ verse is left open."""
    out: list[dict[str, Any]] = []
    i = 0
    while i < len(passages):
        cur = dict(passages[i])
        while i + 1 < len(passages):
            nxt = passages[i + 1]
            unbalanced = cur["text"].count("«") != cur["text"].count("»") or cur["text"].count("﴿") != cur["text"].count("﴾")
            # merge continuation chunks on the same page (or the next page) while a quote/verse is open
            near = nxt["page_number"] == cur["page_number"] or nxt["page_number"] == cur["page_number"] + 1
            if unbalanced and near and len(cur["text"]) + len(nxt["text"]) < 3500 and len(cur.get("merged_from", [cur["passage_id"]])) < 4:
                cur["text"] = cur["text"] + "\n" + nxt["text"]
                cur["n_chars"] = len(cur["text"])
                cur["merged_from"] = cur.get("merged_from", [cur["passage_id"]]) + [nxt["passage_id"]]
                cur["text_search"] = normalize_arabic_search(cur["text"])
                i += 1
            else:
                break
        out.append(cur)
        i += 1
    return out


def build_rag() -> dict[str, Any]:
    book = config.load_book()["book"]
    structure = json.loads(config.path("data", "processed", "structure.json").read_text(encoding="utf-8"))
    sections = {s["section_id"]: s for s in structure["sections"]}
    chapters = {c["chapter_id"]: c for c in structure["chapters"]}
    passages = _load_jsonl(config.path("data", "processed", "passages.jsonl"))
    kdir = config.path("data", "knowledge")
    mentions = _load_jsonl(kdir / "mentions.jsonl")
    claims = _load_jsonl(kdir / "claims.jsonl")
    hadiths = _load_jsonl(kdir / "hadiths.jsonl")
    quran = _load_jsonl(kdir / "quran_refs.jsonl") if (kdir / "quran_refs.jsonl").exists() else _load_jsonl(kdir / "quran_references.jsonl")

    ent_by_psg: dict[str, list[str]] = defaultdict(list)
    for m in mentions:
        if m["entity_id"] not in ent_by_psg[m["passage_id"]]:
            ent_by_psg[m["passage_id"]].append(m["entity_id"])
    ctypes: dict[str, list[str]] = defaultdict(list)
    for c in claims:
        if c["claim_type"] not in ctypes[c["passage_id"]]:
            ctypes[c["passage_id"]].append(c["claim_type"])
    hid: dict[str, list[str]] = defaultdict(list)
    for h in hadiths:
        hid[h["passage_id"]].append(h["hadith_id"])
    qid: dict[str, list[str]] = defaultdict(list)
    for q in quran:
        qid[q["passage_id"]].append(q["quran_ref_id"])

    fixed = merge_quote_fragments(passages)
    rows = []
    for p in fixed:
        sec = sections.get(p.get("section_id")) or {}
        ch = chapters.get(p.get("chapter_id")) or {}
        pid = p["passage_id"]
        rows.append({
            "chunk_id": pid, "book_id": book["id"], "book_title": book["title_ar"], "author": book["author_short_ar"],
            "page_number": p["page_number"], "printed_page_number": p.get("printed_page_number"),
            "chapter_id": p.get("chapter_id"), "chapter_title": ch.get("title"),
            "section_id": p.get("section_id"), "section_title": sec.get("title"),
            "text": p["text"], "char_count": len(p["text"]),
            "entities": ent_by_psg.get(pid, [])[:20], "claim_types": ctypes.get(pid, []),
            "hadith_ids": hid.get(pid, []), "quran_ref_ids": qid.get(pid, []),
            "has_tashkeel": p.get("has_tashkeel"), "release_status": p.get("release_status", "public"),
            "source_ref": f"الطب النبوي لابن القيم — ص {p['page_number']} — {sec.get('title') or ch.get('title') or ''}".strip(),
        })
    out_dir = config.path("data", "exports", "rag")
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "corpus_full_local.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    public_rows = [r for r in rows if r["release_status"] == "public"]
    with open(out_dir / "corpus_public.jsonl", "w", encoding="utf-8") as fh:
        for r in public_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    merged_cnt = sum(1 for r in rows if r["chunk_id"] != rows[0]["chunk_id"] and False)
    meta = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "book_id": book["id"], "chunks_total": len(rows), "chunks_public": len(public_rows),
        "chunks_restricted_local_only": len(rows) - len(public_rows),
        "chunk_integrity": {
            "open_quote_chunks_after_merge": sum(1 for r in rows if r["text"].count("«") != r["text"].count("»")),
            "open_quran_chunks_after_merge": sum(1 for r in rows if r["text"].count("﴿") != r["text"].count("﴾")),
            "note": "المقاطع المدمجة تحمل merged_from", "merged_chunks": sum(1 for r in rows if r.get("merged_from")),
        },
        "mean_chars": round(sum(r["char_count"] for r in rows) / max(1, len(rows)), 1),
        "embedding": {"required": False, "optional_script": "scripts/build_embeddings.py",
                      "model_suggested": config.load_pipeline()["embeddings"]["model"]},
    }
    (out_dir / "manifest.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return meta


def build_embeddings(corpus_path: str | None = None, model_name: str | None = None, limit: int | None = None) -> dict[str, Any]:
    """Optional local embeddings. Requires `sentence-transformers` (not bundled)."""
    try:
        from sentence_transformers import SentenceTransformer
    except Exception as e:  # noqa: BLE001
        raise SystemExit("sentence-transformers غير مثبتة. ثبّتها محلياً: pip install sentence-transformers — ثم أعد الأمر.") from e
    import numpy as np

    cfg = config.load_pipeline()
    model_name = model_name or cfg["embeddings"]["model"]
    corpus = config.path(corpus_path or "data/exports/rag/corpus_public.jsonl")
    rows = _load_jsonl(corpus)
    if limit:
        rows = rows[:limit]
    model = SentenceTransformer(model_name, device="cpu")
    vecs = model.encode([r["text"] for r in rows], batch_size=16, normalize_embeddings=True, show_progress_bar=True)
    out = config.path("data", "embeddings")
    out.mkdir(parents=True, exist_ok=True)
    np.save(out / "embeddings_public.npy", np.asarray(vecs, dtype="float32"))
    with open(out / "embeddings_public_ids.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps({"chunk_id": r["chunk_id"], "page_number": r["page_number"]}, ensure_ascii=False) + "\n")
    meta = {"model": model_name, "count": len(rows), "dim": int(vecs.shape[1]), "dtype": "float32", "normalized": True}
    (out / "embeddings_public_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return meta
