"""Acceptance tests for the interactive static showcase page (site/)."""
import hashlib
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
PUB = ROOT / "data/exports/public/jsonl"
pytestmark = pytest.mark.skipif(not (SITE / "manifest.json").exists() or not PUB.exists(),
                                reason="site not built (run: python scripts/build_site.py)")


def jl(path: Path) -> list[dict]:
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


@pytest.fixture(scope="module")
def site_data():
    js = (SITE / "assets/data.js").read_text(encoding="utf-8")
    assert js.startswith("window.PMKB_DATA=")
    payload = js[len("window.PMKB_DATA="):].strip()
    assert payload.endswith(";")
    return json.loads(payload[:-1])


def test_site_files_present_and_self_contained():
    for rel in ("index.html", "assets/style.css", "assets/app.js", "assets/data.js",
                "assets/fonts/amiri-400.woff2", "assets/fonts/amiri-700.woff2",
                "assets/fonts/plex-arabic-400.woff2", "assets/fonts/plex-arabic-600.woff2",
                "data/schema.sql", "data/coverage.json", "README.md"):
        assert (SITE / rel).exists(), f"missing site asset: {rel}"
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert 'lang="ar"' in html and 'dir="rtl"' in html
    assert "assets/style.css" in html and "assets/data.js" in html and "assets/app.js" in html
    # no external CDN scripts/styles (page must work fully offline)
    assert not re.search(r'<(?:script|link)[^>]+(?:src|href)="https?://', html, re.I)
    assert "@font-face" in (SITE / "assets/style.css").read_text(encoding="utf-8")


def test_site_manifest_matches_data_and_public_export(site_data):
    manifest = json.loads((SITE / "manifest.json").read_text(encoding="utf-8"))
    counts = manifest["counts"]
    assert counts == site_data["meta"]["counts"]
    assert hashlib.sha256((SITE / "assets/data.js").read_bytes()).hexdigest() == manifest["data_js_sha256"]
    pub_entities = jl(PUB / "entities.jsonl")
    pub_cards = jl(PUB / "knowledge_cards.jsonl")
    toc = {e["entity_id"] for e in pub_entities if e["entity_id"].startswith("toc_")}
    real_entities = [e for e in pub_entities if e["entity_id"] not in toc]
    real_cards = [c for c in pub_cards if c["entity_id"] not in toc]
    assert len(site_data["entities"]) == len(real_entities) == counts["entities"]
    assert len(site_data["cards"]) == len(real_cards) == counts["cards"]
    assert len(site_data["passages"]) == counts["passages"] == len(jl(PUB / "passages.jsonl"))
    assert len(site_data["hadiths"]) == counts["hadiths"] == len(jl(PUB / "hadiths.jsonl"))
    assert len(site_data["quran"]) == counts["quran"] == len(jl(PUB / "quran_references.jsonl"))
    assert len(site_data["claims"]) == counts["claims"] == len(jl(PUB / "claims.jsonl"))
    assert len(site_data["recipes"]) == counts["recipes"] == len(jl(PUB / "recipes.jsonl"))
    assert len(site_data["safety"]) == counts["safety"] == len(jl(PUB / "safety_notes.jsonl"))
    assert len(site_data["chapters"]) == counts["chapters"] and counts["chapters"] >= 15
    assert counts["entities_total_public"] == len(pub_entities) == 237
    assert counts["tables"] >= 35
    assert manifest["images"] == counts["images"] == len(site_data["imgItems"]) >= 220


def test_site_data_scope_public_only_and_no_footnote_leak(site_data):
    meta = site_data["meta"]
    assert meta["public_pages"] == [11, 598]
    for p in site_data["passages"]:
        assert 11 <= p["pg"] <= 598
        assert p["text"].strip()
    for h in site_data["hadiths"]:
        assert h["status"] == "not_verified_externally" and h["takhrij"] == "pending_external_verification"
    # edition footnote hints must never be embedded
    raw = (SITE / "assets/data.js").read_text(encoding="utf-8")
    assert "takhrij_hints" not in raw and "edition_restricted" not in raw and "editor_footnote" not in raw
    assert "takhrij_hints_local" not in raw
    # local-only working paths / footnotes from front matter must not be embedded
    assert "data/knowledge" not in raw and "data/raw" not in raw


def test_site_entities_have_verification_and_image_files(site_data):
    for e in site_data["entities"]:
        assert e["id"] and e["name"] and e["type"]
        if e["sci"]:
            assert e["tax"] is not None, f"entity {e['id']} has scientific name but no verification"
            assert e["tax"]["status"] in {
                "verified_accepted", "verified_genus", "verified_synonym", "verified_name_in_use",
                "verified_multi_candidate", "verified_chemical_identity",
            }, e["id"]
        if e["img"]:
            path = SITE / e["img"]["file"]
            assert path.exists() and path.stat().st_size > 3000, path
            assert e["img"]["license"] and e["img"]["pageUrl"] and e["img"]["author"]
    assert sum(1 for e in site_data["entities"] if e["img"]) == site_data["meta"]["counts"]["images"]
    # every copied image is referenced
    files = {p.name for p in (SITE / "assets/img").glob("*.jpg")}
    referenced = {Path(e["img"]["file"]).name for e in site_data["entities"] if e["img"]}
    assert files == referenced


def test_site_relations_and_mentions_consistent(site_data):
    n = len(site_data["entities"])
    for edge in site_data["edges"]:
        assert 0 <= edge[0] < n and 0 <= edge[1] < n and edge[0] != edge[1]
    for eid, rows in site_data["mentions"].items():
        for pidx, pg, _alias in rows:
            assert 0 <= pidx < len(site_data["passages"])
            assert site_data["passages"][pidx]["pg"] == pg
    # every card points to a known entity and valid source passages
    eids = {e["id"] for e in site_data["entities"]}
    for c in site_data["cards"]:
        assert c["eid"] in eids
        assert all(0 <= pi < len(site_data["passages"]) for pi in c["src"] + c["rel"])
