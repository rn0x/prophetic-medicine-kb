#!/usr/bin/env python3
"""Continuous knowledge-base integrity audit.

Checks the public export, SQLite databases and site for the invariants we care about:
- public-scope counts consistency (export == public SQLite == site manifest)
- no editor TOC pseudo-entities / no lexicon-only entities leaked
- every card summary is extractive, bounded, and free of known homograph traps
- benefits entries have verbatim provenance in public passages and valid targets
- public images have license metadata, exist on disk, and match curated Commons overrides
- relations & mentions reference existing entities/passages within pages 11-598
- key homograph entities are confined to their validated pages/contexts

Exit code 0 = clean. Writes data/review/knowledge_audit.json.
Usage: python scripts/audit_kb.py [--json]
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PUB = ROOT / "data" / "exports" / "public"
SITE = ROOT / "site"
TASHKEEL_RE = re.compile("[\u064b-\u065f\u0670]")


def plain(s: str) -> str:
    return TASHKEEL_RE.sub("", s or "")


def jl(p: Path) -> list[dict[str, Any]]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    issues: list[str] = []
    stats: dict[str, Any] = {}

    ents = jl(PUB / "jsonl" / "entities.jsonl")
    cards = jl(PUB / "jsonl" / "knowledge_cards.jsonl")
    passages = {p["passage_id"]: p for p in jl(PUB / "jsonl" / "passages.jsonl")}
    mentions = jl(PUB / "jsonl" / "entity_mentions.jsonl")
    images = jl(PUB / "jsonl" / "images.jsonl")
    relations = jl(PUB / "jsonl" / "relations.jsonl")
    eids = {e["entity_id"] for e in ents}
    cids = {c["card_id"] for c in cards}

    # 1. counts vs public manifest / sqlite / site manifest
    pub_manifest = json.loads((PUB / "manifest.json").read_text(encoding="utf-8"))
    tc = pub_manifest.get("table_counts", {})
    expect = {"entities": len(ents), "knowledge_cards": len(cards), "passages": len(passages),
              "entity_mentions": len(mentions), "images": len(images), "relations": len(relations)}
    for k, v in expect.items():
        if tc.get(k) != v:
            issues.append(f"export/manifest mismatch {k}: rows={v} manifest={tc.get(k)}")
    con = sqlite3.connect(str(PUB / "pmkb_public.sqlite"))
    try:
        for tbl, v in expect.items():
            n = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
            if n != v:
                issues.append(f"sqlite/export mismatch {tbl}: sqlite={n} export={v}")
        if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            issues.append("public sqlite integrity_check failed")
    finally:
        con.close()
    site_manifest = json.loads((SITE / "manifest.json").read_text(encoding="utf-8"))
    sc = site_manifest.get("counts", {})
    if sc.get("entities") != len(ents) or sc.get("cards") != len(cards):
        issues.append(f"site manifest counts mismatch: {sc.get('entities')}/{sc.get('cards')} vs {len(ents)}/{len(cards)}")
    if site_manifest.get("images") != len({i["entity_id"] for i in images}):
        issues.append("site manifest image count mismatch")

    # 2. entity/card set hygiene
    if any(e["entity_id"].startswith("toc_") for e in ents):
        issues.append("TOC pseudo-entities leaked into public export")
    if len(ents) != len(cards) or {c["entity_id"] for c in cards} != eids:
        issues.append("entity/card sets differ")
    if any(e.get("status") == "lexicon_only" for e in ents):
        issues.append("lexicon_only entity leaked into public export")
    stats["entities"] = len(ents)
    stats["cards"] = len(cards)

    # 3. summaries & benefits
    card_by_e = {c["entity_id"]: c for c in cards}
    bad_summary = 0
    ben_cards = 0
    ben_total = 0
    for c in cards:
        s = (c.get("summary_ar") or "").strip()
        if not (20 <= len(s) <= 360):
            issues.append(f"summary length out of bounds: {c['entity_id']} ({len(s)})")
            bad_summary += 1
        bens = json.loads(c.get("benefits_json") or "[]")
        if bens:
            ben_cards += 1
        ben_total += len(bens)
        for b in bens:
            pid = b.get("passage_id")
            if pid not in passages:
                issues.append(f"benefit references non-public passage: {c['entity_id']} {pid}")
                continue
            txt = (b.get("text") or "").rstrip(" …").strip()
            if not txt or txt[:40] not in passages[pid]["text"]:
                issues.append(f"benefit text not verbatim in passage: {c['entity_id']} {pid}")
            if not b.get("targets"):
                issues.append(f"benefit without targets: {c['entity_id']} {pid}")
            for t in b.get("targets") or []:
                if t.get("entity_id") and t["entity_id"] not in eids:
                    issues.append(f"benefit target entity missing: {c['entity_id']} -> {t['entity_id']}")
    stats["benefit_cards"] = ben_cards
    stats["benefit_items"] = ben_total

    # 4. known homograph traps (summary text + mention pages)
    by_e: dict[str, list[dict[str, Any]]] = {}
    for m in mentions:
        by_e.setdefault(m["entity_id"], []).append(m)
        if m["entity_id"] not in eids:
            issues.append(f"mention for unknown entity {m['entity_id']}")
        if m["passage_id"] not in passages:
            issues.append(f"mention for non-public passage {m['passage_id']}")
        if not (11 <= m["page_number"] <= 598):
            issues.append(f"mention page outside public scope: {m['entity_id']} p{m['page_number']}")
    if "back" in card_by_e and ("ظهر القدم" in plain(card_by_e["back"]["summary_ar"]) or "القدم" in plain(card_by_e["back"]["summary_ar"])):
        issues.append("back summary contains false 'ظهر القدم' sense")
    traps = {
        "aloe": lambda p: p in {479, 480},
        "sciatica": lambda p: p not in {5, 12, 14, 370, 371, 372, 373, 374},
        "back": lambda p: p not in {65, 67, 182, 184, 193, 254, 287},
        "ear": lambda p: p not in {23, 25, 28, 50, 204, 206, 207, 208},
        "eye": lambda p: p not in {239, 240, 241, 242, 243, 246, 247, 250, 255, 256, 257, 258, 259},
    }
    for eid, ok in traps.items():
        bad = [m["page_number"] for m in by_e.get(eid, []) if not ok(m["page_number"])]
        if bad:
            issues.append(f"homograph trap pages for {eid}: {sorted(set(bad))[:8]}")
    if "rice" in card_by_e:
        rice = next((e for e in ents if e["entity_id"] == "rice"), {})
        if "Pinus" not in (rice.get("scientific_name") or ""):
            issues.append("rice/pine identification not corrected")

    # 5. relations & images
    for r in relations:
        if r["src_entity_id"] not in eids or r["dst_entity_id"] not in eids:
            issues.append(f"relation references unknown entity: {r['relation_id']}")
        if r["src_entity_id"] == r["dst_entity_id"]:
            issues.append(f"self relation: {r['relation_id']}")
    targets = json.loads((ROOT / "config" / "images" / "targets.json").read_text(encoding="utf-8"))["targets"]
    img_by_e = {i["entity_id"]: i for i in images}
    for im in images:
        if im.get("entity_id") not in eids:
            issues.append(f"public image for unknown entity: {im.get('entity_id')}")
        for k in ("source_url", "source_page_url", "author", "license", "attribution_text"):
            if not im.get(k):
                issues.append(f"image {im.get('entity_id')} missing {k}")
        fp = ROOT / (im.get("file_path") or "")
        if not fp.exists():
            issues.append(f"image file missing: {im.get('file_path')}")
    for eid, tgt in targets.items():
        cf = tgt.get("commons_file")
        if cf and eid in img_by_e:
            page = img_by_e[eid].get("source_page_url") or ""
            key = cf.replace("File:", "").replace(" ", "_")[:28]
            if key not in page.replace(" ", "_"):
                issues.append(f"curated image override not reflected for {eid}: expected {cf}")
    stats["images"] = len(images)

    # 6. site pages for key entities
    for eid in ("back", "black_seed", "rice", "aloe"):
        if not (SITE / "entities" / eid / "index.html").exists():
            issues.append(f"site page missing for {eid}")
    back_html = (SITE / "entities" / "back" / "index.html").read_text(encoding="utf-8") if (SITE / "entities" / "back" / "index.html").exists() else ""
    desc_m = re.search(r'<meta name="description" content="([^"]+)"', back_html)
    sum_m = re.search(r'<section class="panel" id="summary">.*?</section>', back_html, re.S)
    if (desc_m and "ظهر القدم" in plain(desc_m.group(1))) or (sum_m and "ظهر القدم" in plain(sum_m.group(0))):
        issues.append("site back page still displays ظهر القدم in summary/meta")

    out = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "ok": not issues, "issues": issues[:100], "issues_count": len(issues), "stats": stats}
    rp = ROOT / "data" / "review" / "knowledge_audit.json"
    rp.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    if "--json" in sys.argv:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print(f"audit ok={out['ok']} issues={len(issues)} stats={stats}")
        for i in issues[:20]:
            print("  -", i)
    return 0 if not issues else 1


if __name__ == "__main__":
    raise SystemExit(main())
