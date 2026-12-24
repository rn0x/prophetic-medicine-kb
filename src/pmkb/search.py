"""Arabic search over the knowledge base (FTS5 + normalized LIKE fallback)."""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from . import config
from .normalize import normalize_arabic_search


def db_path() -> Path:
    p = config.path("data", "database", "pmkb.sqlite")
    if p.exists():
        return p
    p2 = config.path("data", "exports", "public", "pmkb_public.sqlite")
    if p2.exists():
        return p2
    raise FileNotFoundError("قاعدة البيانات غير موجودة؛ شغّل: python -m pmkb build-db")


def connect(path: str | Path | None = None) -> sqlite3.Connection:
    con = sqlite3.connect(str(path or db_path()))
    con.row_factory = sqlite3.Row
    return con


def _safe_fts_query(q_norm: str) -> str:
    toks = [t for t in re.split(r"\s+", q_norm) if t]
    toks = [re.sub(r'["*^(){}\[\]:]', "", t) for t in toks]
    toks = [t for t in toks if t]
    if not toks:
        return ""
    return " AND ".join(f'"{t}"*' for t in toks)


def search(query: str, kind: str = "all", limit: int = 10, con: sqlite3.Connection | None = None,
           public_only: bool = False) -> list[dict[str, Any]]:
    own = con is None
    con = con or connect()
    qn = normalize_arabic_search(query)
    if not qn:
        return []
    results: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    rel_filter = " AND d.release_status = 'public'" if public_only else ""
    fts_q = _safe_fts_query(qn)
    if fts_q:
        try:
            sql = (
                "SELECT d.kind, d.ref_id, d.title, d.release_status, "
                "snippet(search_fts, 1, '⟦', '⟧', '…', 14) AS snippet, bm25(search_fts) AS score "
                "FROM search_fts JOIN search_docs d ON d.doc_id = search_fts.rowid "
                "WHERE search_fts MATCH ?" + rel_filter + " AND (? = 'all' OR d.kind = ?) "
                "ORDER BY score LIMIT ?"
            )
            for r in con.execute(sql, (fts_q, kind, kind, limit)):
                key = (r["kind"], r["ref_id"])
                if key in seen:
                    continue
                seen.add(key)
                results.append({"kind": r["kind"], "ref_id": r["ref_id"], "title": r["title"],
                                "snippet": r["snippet"], "score": round(float(r["score"]), 4), "match": "fts"})
        except sqlite3.OperationalError:
            pass
    if len(results) < limit:
        # substring fallback (supports searching inside a word) — normalized text only
        like = f"%{qn}%"
        first = qn.split()[0]
        like_first = f"%{first}%"
        sql = (
            "SELECT d.kind, d.ref_id, d.title, d.release_status, substr(d.body, 1, 220) AS snippet, length(d.body_norm) AS score "
            "FROM search_docs d WHERE d.body_norm LIKE ?" + rel_filter + " AND (? = 'all' OR d.kind = ?) "
            "ORDER BY (d.kind = 'entity') DESC, length(d.body_norm) ASC LIMIT ?"
        )
        for r in con.execute(sql, (like_first if len(qn) < 3 else like, kind, kind, limit * 2)):
            key = (r["kind"], r["ref_id"])
            if key in seen:
                continue
            seen.add(key)
            results.append({"kind": r["kind"], "ref_id": r["ref_id"], "title": r["title"],
                            "snippet": r["snippet"], "score": 0.0, "match": "substring_normalized"})
            if len(results) >= limit:
                break
    if own:
        con.close()
    return results[:limit]


def get_entity(entity_id: str, con: sqlite3.Connection | None = None) -> dict[str, Any] | None:
    own = con is None
    con = con or connect()
    row = con.execute("SELECT * FROM entities WHERE entity_id = ?", (entity_id,)).fetchone()
    if not row:
        if own:
            con.close()
        return None
    e = dict(row)
    e["aliases"] = [r["alias"] for r in con.execute("SELECT alias FROM entity_aliases WHERE entity_id = ? ORDER BY is_primary DESC, alias", (entity_id,))]
    card = con.execute("SELECT * FROM knowledge_cards WHERE entity_id = ?", (entity_id,)).fetchone()
    e["card"] = dict(card) if card else None
    e["pages"] = [r[0] for r in con.execute("SELECT DISTINCT page_number FROM entity_mentions WHERE entity_id = ? ORDER BY page_number", (entity_id,))]
    e["images"] = [dict(r) for r in con.execute(
        "SELECT i.image_id, i.file_path, i.source_type, i.source_url, i.source_page_url, i.author, i.license, i.license_url, i.attribution_text, i.publication_status "
        "FROM entity_images ei JOIN images i ON i.image_id = ei.image_id WHERE ei.entity_id = ?", (entity_id,))]
    e["passages"] = [dict(r) for r in con.execute(
        "SELECT p.passage_id, p.page_number, p.section_id, p.text FROM entity_mentions m JOIN passages p ON p.passage_id = m.passage_id "
        "WHERE m.entity_id = ? GROUP BY p.passage_id ORDER BY p.order_index LIMIT 8", (entity_id,))]
    try:
        tv = con.execute(
            "SELECT verification_status, accepted_name, rank, family, gbif_usage_key, inat_taxon_id, pubchem_cid "
            "FROM taxonomy_verifications WHERE entity_id = ?", (entity_id,)).fetchone()
        e["taxonomy_verification"] = dict(tv) if tv else None
    except sqlite3.OperationalError:
        e["taxonomy_verification"] = None  # older DB without the v0.2.0 table
    if own:
        con.close()
    return e


def search_cli(query: str, kind: str = "all", limit: int = 10) -> str:
    con = connect()
    lines: list[str] = []
    ent = con.execute("SELECT entity_id, name_ar FROM entities WHERE name_ar = ? OR entity_id IN (SELECT entity_id FROM entity_aliases WHERE alias_search = ?)",
                      (query.strip(), normalize_arabic_search(query))).fetchone()
    if ent and kind in ("all", "entities"):
        full = get_entity(ent["entity_id"], con)
        lines.append(f"■ العنصر: {full['name_ar']} ({full['entity_id']}) — {full['entity_type']} / {full['category_id']}")
        lines.append("  الأسماء: " + "، ".join(full["aliases"][:8]))
        if full.get("scientific_name"):
            lines.append(f"  الاسم العلمي (درجة تعريف المعجم): {full['scientific_name']} [{full['scientific_name_status']}]")
            tv = full.get("taxonomy_verification")
            if tv:
                src = []
                if tv.get("gbif_usage_key"):
                    src.append(f"GBIF {tv['gbif_usage_key']}")
                if tv.get("inat_taxon_id"):
                    src.append(f"iNaturalist {tv['inat_taxon_id']}")
                if tv.get("pubchem_cid"):
                    src.append(f"PubChem CID {tv['pubchem_cid']}")
                lines.append(f"  التحقق الخارجي للاسم: {tv['verification_status']} → {tv['accepted_name']} ({tv['rank']}, {tv['family']})"
                             + (f" · {' · '.join(src)}" if src else ""))
        if full.get("card") and full["card"].get("summary_ar"):
            lines.append("  الخلاصة (اقتباس من الكتاب): " + full["card"]["summary_ar"])
        lines.append(f"  الذكر: {full['mentions']} إشارة في {full['passage_count']} مقطع؛ الصفحات: {full['pages'][:12] if isinstance(full['pages'], list) else full['pages']}")
        for im in full["images"][:3]:
            lines.append(f"  صورة: {im['file_path']} | {im['license']} | {im['author'] or ''}")
        if full["passages"]:
            lines.append("  مقاطع مصدرية:")
            for p in full["passages"][:3]:
                lines.append(f"    - [{p['passage_id']} ص{p['page_number']}] {p['text'][:160]}…")
        lines.append("")
    res = search(query, kind=kind, limit=limit, con=con)
    lines.append(f"نتائج البحث عن «{query}» ({len(res)}):")
    for r in res:
        lines.append(f"  [{r['kind']}] {r['title'] or r['ref_id']} — {r['snippet'][:180].replace(chr(10), ' ')} (score={r['score']}, {r['match']})")
    con.close()
    return "\n".join(lines)
