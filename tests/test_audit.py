"""Regression tests for the knowledge-base audit fixes (homograph disambiguation,
benefits extraction, corrected identification and image curation).
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PUB = ROOT / "data" / "exports" / "public"
SITE = ROOT / "site"
TASHKEEL_RE = re.compile("[\u064b-\u065f\u0670]")


def plain(s: str) -> str:
    return TASHKEEL_RE.sub("", s or "")


def jl(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def test_public_scope_has_no_toc_pseudo_entities_and_keeps_counts():
    ents = jl(PUB / "jsonl" / "entities.jsonl")
    ids = {e["entity_id"] for e in ents}
    assert len(ents) == 226
    assert not any(i.startswith("toc_") for i in ids)
    # المرّ (myrrh) has no validated mention after disambiguation → lexicon-only, not public
    assert "myrrh" not in ids
    # homograph fixes: raw matches confined to the actual entry pages
    mentions = jl(PUB / "jsonl" / "entity_mentions.jsonl")
    by_e: dict[str, list[dict]] = {}
    for m in mentions:
        by_e.setdefault(m["entity_id"], []).append(m)
    assert {m["page_number"] for m in by_e["aloe"]} <= {479, 480}
    assert len(by_e["sciatica"]) <= 15
    assert not ({5, 12, 14, 370, 371, 372, 373, 374} & {m["page_number"] for m in by_e["sciatica"]})
    assert len(by_e["rutab"]) <= 20 and len(by_e["rose"]) <= 15
    assert len(by_e["back"]) <= 10


def test_identified_plant_correction_and_images():
    ents = {e["entity_id"]: e for e in jl(PUB / "jsonl" / "entities.jsonl")}
    rice = ents["rice"]
    assert rice["scientific_name"].startswith("Pinus")
    assert "Oryza" not in (rice["scientific_name"] or "")
    assert "الصنوبر" in rice["name_ar"]
    imgs = {x["entity_id"]: x for x in jl(PUB / "jsonl" / "images.jsonl")}
    assert len(imgs) == 218
    # curated replacements for previously mismatched images (title/Commons page)
    assert "Back_Muscles" in (imgs["back"].get("source_page_url") or "")
    assert "Brown_hair" in (imgs["hair"].get("source_page_url") or "")
    assert "Nose" in (imgs["nose"].get("source_page_url") or "")
    assert "butter" in (imgs["butter"].get("source_page_url") or "").lower()
    assert "Human_skin_structure" in (imgs["skin"].get("source_page_url") or "")
    assert "Feathery_Snow_Crystals" in (imgs["snow_water"].get("source_page_url") or "")
    assert "Pinus_jeffreyi" in (imgs["rice"].get("source_page_url") or "")
    assert "Arabic_cauterization" in (imgs["cautery"].get("source_page_url") or "")


def test_card_summaries_are_relevant_and_exclude_homograph_senses():
    cards = {c["entity_id"]: c for c in jl(PUB / "jsonl" / "knowledge_cards.jsonl")}
    assert len(cards) == 226
    back = cards["back"]
    bsum = plain(back["summary_ar"])
    assert "ظهر القدم" not in bsum
    assert "القدم" not in bsum
    assert "الظهر" in bsum
    for c in cards.values():
        assert c["summary_ar"].strip()
        assert len(c["summary_ar"]) <= 360
    assert "شهاده لكل مسلم" not in bsum
    # black seed summary comes from its own entry, not from the preceding henna entry
    assert "حناء" not in plain(cards["black_seed"]["summary_ar"])


def test_benefits_extraction_has_verbatim_provenance_and_targets():
    cards = {c["entity_id"]: c for c in jl(PUB / "jsonl" / "knowledge_cards.jsonl")}
    passages = {p["passage_id"]: p for p in jl(PUB / "jsonl" / "passages.jsonl")}
    with_benefits = 0
    total = 0
    for c in cards.values():
        bens = json.loads(c.get("benefits_json") or "[]")
        if bens:
            with_benefits += 1
        total += len(bens)
        for b in bens:
            assert b["passage_id"] in passages
            assert 11 <= b["page"] <= 598
            assert b["targets"], b
            txt = b["text"].rstrip(" …").strip()
            assert txt and txt[:40] in passages[b["passage_id"]]["text"], (c["entity_id"], txt[:50])
            for t in b["targets"]:
                assert t.get("name_ar")
                if t.get("entity_id"):
                    assert t["entity_id"] in cards
    assert with_benefits >= 100 and total >= 300
    bs = json.loads(cards["black_seed"]["benefits_json"])
    assert len(bs) >= 8
    assert any("شفاء" in plain(b["text"]) for b in bs)
    target_names = {t["name_ar"] for b in bs for t in b["targets"]}
    assert {"البرص", "الحمى", "الصداع", "وجع الأسنان", "الأنف"} & target_names


def test_no_unrelated_chain_of_mentions_for_homographs():
    mentions = jl(PUB / "jsonl" / "entity_mentions.jsonl")
    by_e: dict[str, list[dict]] = {}
    for m in mentions:
        by_e.setdefault(m["entity_id"], []).append(m)
    # عين: must not include evil-eye passages (pages 239-259) or "الحور العين" index pages
    eye_pages = {m["page_number"] for m in by_e["eye"]}
    assert not ({239, 240, 241, 242, 243, 246, 247, 250, 255, 256, 257, 258, 259} & eye_pages)
    # ظهر: must not count the verb "ظهر" occurrences on pp. 65-67, 182-184...
    assert not ({65, 67, 182}) & {m["page_number"] for m in by_e["back"]}
    # أذن: must not count "بإذن الله" (pages 23,25,28,50...)
    assert 23 not in {m["page_number"] for m in by_e["ear"]}
    # كلى: no "كُلّي/كلية" pages (e.g. 124, 158, 362)
    assert not ({124, 158, 362, 585}) & {m["page_number"] for m in by_e["kidney"]}


def test_site_renders_benefits_panel_and_corrected_back_card():
    back = (SITE / "entities" / "back" / "index.html").read_text(encoding="utf-8")
    desc_m = re.search(r'<meta name="description" content="([^"]+)"', back)
    sum_m = re.search(r'<section class="panel" id="summary">.*?</section>', back, re.S)
    assert desc_m and "ظهر القدم" not in plain(desc_m.group(1))
    assert sum_m and "ظهر القدم" not in plain(sum_m.group(0))
    assert "id=\"benefits\"" in back
    assert "assets/img/back.jpg" in back
    assert "Back_Muscles" in back
    bs = (SITE / "entities" / "black_seed" / "index.html").read_text(encoding="utf-8")
    bs_plain = plain(bs)
    assert "id=\"benefits\"" in bs
    assert "الفوائد والمنافع في الكتاب" in bs_plain
    assert "شفاء" in bs_plain
