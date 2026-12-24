#!/usr/bin/env python3
"""Example: read the knowledge base with plain sqlite3 (no project dependencies).

Usage: python examples/python/query.py [entity_id]
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "data" / "database" / "pmkb.sqlite"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    entity_id = sys.argv[1] if len(sys.argv) > 1 else "black_seed"
    db_path = DB
    if not db_path.exists():
        db_path = ROOT / "data" / "exports" / "public" / "pmkb_public.sqlite"
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row

    ent = con.execute("SELECT * FROM entities WHERE entity_id = ?", (entity_id,)).fetchone()
    if not ent:
        print("not found:", entity_id)
        return
    print(f"■ {ent['name_ar']} ({entity_id}) — {ent['entity_type']} / {ent['category_id']}")
    print("  aliases:", ", ".join(r["alias"] for r in con.execute(
        "SELECT alias FROM entity_aliases WHERE entity_id = ? ORDER BY is_primary DESC", (entity_id,))))
    if ent["scientific_name"]:
        print(f"  scientific name (historical-ID confidence): {ent['scientific_name']} [{ent['scientific_name_status']}]")
        tax = con.execute("SELECT * FROM taxonomy_verifications WHERE entity_id = ?", (entity_id,)).fetchone()
        if tax:
            print(f"  external verification: {tax['verification_status']} -> {tax['accepted_name']}"
                  f" ({tax['rank']}, {tax['family']})")
            links = []
            if tax["gbif_usage_key"]:
                links.append(f"GBIF {tax['gbif_usage_key']} ({tax['gbif_match_type']}/{tax['gbif_taxon_status']})")
            if tax["inat_taxon_id"]:
                links.append(f"iNaturalist {tax['inat_taxon_id']}")
            if tax["pubchem_cid"]:
                links.append(f"PubChem CID {tax['pubchem_cid']} ({tax['molecular_formula']})")
            print("  verification sources:", " · ".join(links) or "—")
            print("  note: Latin/chemical name verified externally; the historical Arabic identification remains a curated estimate.")
    card = con.execute("SELECT * FROM knowledge_cards WHERE entity_id = ?", (entity_id,)).fetchone()
    if card:
        print(f"  card {card['card_id']} (confidence {card['card_confidence']}): {card['summary_ar']}")
        print("  flags:", card["review_flags_json"])
    pages = [r[0] for r in con.execute(
        "SELECT DISTINCT page_number FROM entity_mentions WHERE entity_id = ? ORDER BY 1", (entity_id,))]
    print(f"  mentioned on {len(pages)} page(s): {pages[:20]}")
    print("  sample claims:")
    for r in con.execute(
            "SELECT c.claim_type, c.attributed_to, c.source_page, substr(c.claim_text,1,150) AS t "
            "FROM claim_entities ce JOIN claims c ON c.claim_id = ce.claim_id "
            "WHERE ce.entity_id = ? ORDER BY c.page_number LIMIT 5", (entity_id,)):
        print(f"   - [{r['claim_type']} | {r['attributed_to']} | p{r['source_page']}] {r['t']}")
    imgs = con.execute(
        "SELECT i.file_path, i.license, i.author, i.source_page_url FROM entity_images ei "
        "JOIN images i ON i.image_id = ei.image_id WHERE ei.entity_id = ?", (entity_id,)).fetchall()
    for im in imgs:
        print(f"  image: {im['file_path']} | {im['license']} | {im['author']} | {im['source_page_url']}")
    con.close()


if __name__ == "__main__":
    main()
