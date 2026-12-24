"""Stage 17: export SQLite tables to JSON, JSONL, CSV and Parquet (+ public-only subset)."""
from __future__ import annotations

import csv
import json
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import config

EXCLUDED = {"sqlite_sequence", "search_fts"}
# Keep the public export consistent with `build-db --public-only`: public pages (11-598) and
# public entities only (entry entities with release_status='public' AND status != 'lexicon_only').
_PUBLIC_ENTITY = "SELECT entity_id FROM entities WHERE release_status = 'public' AND status != 'lexicon_only'"
_PUBLIC_CHAPTER = "SELECT chapter_id FROM chapters WHERE page_end >= 11"
FILTER_PUBLIC = {
    "passages": "release_status = 'public'",
    "claims": "release_status = 'public'",
    "hadiths": "release_status = 'public'",
    "quran_references": "release_status = 'public'",
    "recipes": "release_status = 'public'",
    "safety_notes": "release_status = 'public' OR note_source = 'project_curation'",
    "knowledge_cards": "release_status = 'public'",
    "pages": "release_status = 'public'",
    "ocr_pages": "page_number BETWEEN 11 AND 598",
    "ocr_quality": "page_number BETWEEN 11 AND 598",
    "chapters": "page_end >= 11",
    "sections": f"page_end >= 11 AND (chapter_id IS NULL OR chapter_id IN ({_PUBLIC_CHAPTER}))",
    "images": f"publication_status = 'publishable' AND (entity_id IS NULL OR entity_id IN ({_PUBLIC_ENTITY}))",
    "card_passages": "card_id IN (SELECT card_id FROM knowledge_cards WHERE release_status = 'public') AND passage_id IN (SELECT passage_id FROM passages WHERE release_status = 'public')",
    "entity_mentions": "passage_id IN (SELECT passage_id FROM passages WHERE release_status = 'public')",
    "claim_entities": "claim_id IN (SELECT claim_id FROM claims WHERE release_status = 'public')",
    "recipe_ingredients": "recipe_id IN (SELECT recipe_id FROM recipes WHERE release_status = 'public')",
    "relations": "evidence_passage_id IN (SELECT passage_id FROM passages WHERE release_status = 'public')",
    "citations": "release_status = 'public'",
    "search_docs": f"release_status = 'public' AND (kind != 'entity' OR ref_id IN ({_PUBLIC_ENTITY}))",
    "entity_images": f"image_id IN (SELECT image_id FROM images WHERE publication_status = 'publishable' AND (entity_id IS NULL OR entity_id IN ({_PUBLIC_ENTITY}))) AND entity_id IN ({_PUBLIC_ENTITY})",
    "taxonomy_verifications": f"entity_id IN ({_PUBLIC_ENTITY})",
    "entity_aliases": f"entity_id IN ({_PUBLIC_ENTITY})",
    "plants": f"entity_id IN ({_PUBLIC_ENTITY})",
    "foods": f"entity_id IN ({_PUBLIC_ENTITY})",
    "beverages": f"entity_id IN ({_PUBLIC_ENTITY})",
    "diseases": f"entity_id IN ({_PUBLIC_ENTITY})",
    "remedies": f"entity_id IN ({_PUBLIC_ENTITY})",
    "quality_reviews": "(target_type != 'page' OR (page_number IS NOT NULL AND page_number BETWEEN 11 AND 598))",
    # edition editor footnotes are local-only (rights unresolved) — never exported publicly
    "takhrij_hints": "1 = 0",
}


def _tables(con: sqlite3.Connection) -> list[str]:
    return [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")
            if r[0] not in EXCLUDED and not r[0].startswith("search_fts")]


def export_all(formats: list[str] | None = None, public_only: bool = True) -> dict[str, Any]:
    formats = formats or ["json", "jsonl", "csv", "parquet"]
    cfg_db = config.load_pipeline()
    db_rel = str(cfg_db["paths"]["database_dir"]) + "/pmkb.sqlite"
    src_db = config.ROOT / db_rel
    if not src_db.exists():
        raise FileNotFoundError(f"database not found: {src_db}; run build-db first")
    out_dir = config.path("data", "exports", "public" if public_only else "all")
    out_dir.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(src_db))
    con.row_factory = sqlite3.Row
    files: dict[str, Any] = {}
    counts: dict[str, int] = {}
    for table in _tables(con):
        where = FILTER_PUBLIC.get(table, "") if public_only else ""
        if public_only and table == "entities":
            where = "release_status = 'public' AND status != 'lexicon_only'"
        sql = f'SELECT * FROM "{table}"' + (f" WHERE {where}" if where else "")
        rows = [dict(r) for r in con.execute(sql)]
        if public_only and table == "entities":
            # Recompute mention/page counters from the public-scope mentions only.
            pstats = {r["entity_id"]: dict(r) for r in con.execute(
                "SELECT m.entity_id, COUNT(*) AS mentions, COUNT(DISTINCT m.passage_id) AS passage_count, "
                "COUNT(DISTINCT m.page_number) AS page_count, MIN(m.page_number) AS first_page "
                "FROM entity_mentions m JOIN passages p ON p.passage_id = m.passage_id "
                "WHERE p.release_status = 'public' GROUP BY m.entity_id")}
            for r in rows:
                s = pstats.get(r["entity_id"], {"mentions": 0, "passage_count": 0, "page_count": 0, "first_page": None})
                r["mentions"], r["passage_count"], r["page_count"], r["first_page"] = (
                    s["mentions"], s["passage_count"], s["page_count"], s["first_page"])
        counts[table] = len(rows)
        if "json" in formats:
            d = out_dir / "json"
            d.mkdir(exist_ok=True)
            (d / f"{table}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        if "jsonl" in formats:
            d = out_dir / "jsonl"
            d.mkdir(exist_ok=True)
            with open(d / f"{table}.jsonl", "w", encoding="utf-8") as fh:
                for r in rows:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        if "csv" in formats:
            d = out_dir / "csv"
            d.mkdir(exist_ok=True)
            cols = list(rows[0].keys()) if rows else [c[1] for c in con.execute(f'PRAGMA table_info("{table}")')]
            with open(d / f"{table}.csv", "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=cols)
                w.writeheader()
                for r in rows:
                    w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in cols})
        if "parquet" in formats:
            try:
                import pyarrow as pa
                import pyarrow.parquet as pq
                d = out_dir / "parquet"
                d.mkdir(exist_ok=True)
                cols = list(rows[0].keys()) if rows else [c[1] for c in con.execute(f'PRAGMA table_info("{table}")')]
                # coerce everything to str/None-friendly columns where mixed types exist
                norm_rows = []
                for r in rows:
                    nr = {}
                    for k in cols:
                        v = r.get(k)
                        if isinstance(v, (dict, list)):
                            v = json.dumps(v, ensure_ascii=False)
                        nr[k] = v
                    norm_rows.append(nr)
                tbl = pa.Table.from_pylist(norm_rows, schema=None) if norm_rows else pa.table({c: pa.array([], type=pa.string()) for c in cols})
                pq.write_table(tbl, d / f"{table}.parquet", compression="zstd")
            except Exception as e:  # noqa: BLE001
                files.setdefault("parquet_errors", {})[table] = str(e)
    con.close()
    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "public" if public_only else "all_local",
        "source_db": config.rel_to_root(src_db),
        "formats": formats,
        "table_counts": counts,
        "notes": "public scope excludes edition front matter (pp.1-10), index (pp.599-617) and non-publishable images; edition footnotes are OCR text and remain flagged by page release_status.",
        "public_sqlite": "data/exports/public/pmkb_public.sqlite (same filters; rebuild with: python -m pmkb build-db --db data/exports/public/pmkb_public.sqlite --public-only)",
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    # copy schema for consumers
    (out_dir / "schema.sql").write_text(config.path("schemas", "sqlite_schema.sql").read_text(encoding="utf-8"), encoding="utf-8")
    return {"output_dir": config.rel_to_root(out_dir), "scope": manifest["scope"], "tables": len(counts), "table_counts": counts}
