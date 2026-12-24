"""Tests for the v0.3.0 enrichment: scientific-name verification, image enrichment and
local-only edition-footnote takhrij hints (public exports must stay clean)."""
import json
import re
import sqlite3
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PUB = ROOT / "data/exports/public/jsonl"
KDIR = ROOT / "data/knowledge"
IMG_DIR = ROOT / "data/images/external"
pytestmark = pytest.mark.skipif(not (PUB / "entities.jsonl").exists(), reason="public exports not built")


def jl(path: Path) -> list[dict]:
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


ALLOWED_RESOLVED = {
    "verified_accepted", "verified_genus", "verified_synonym", "verified_name_in_use",
    "verified_multi_candidate", "verified_chemical_identity",
}
BAD_LICENSE_RE = re.compile(r"(non-?commercial|\bNC\b|-NC\b|no ?deriv|\bND\b|-ND\b|gfdl)", re.I)


def test_public_taxonomy_verifications_complete_and_resolved():
    ents = jl(PUB / "entities.jsonl")
    tax = jl(PUB / "taxonomy_verifications.jsonl")
    assert len(tax) >= 80, "public taxonomy verification export missing/too small"
    tax_by = {t["entity_id"]: t for t in tax}
    # every public entity that carries a scientific name has a verification row
    need = {e["entity_id"] for e in ents if e.get("scientific_name")}
    assert need <= set(tax_by), f"entities with scientific names missing verification: {sorted(need - set(tax_by))}"
    assert len(tax_by) == len(tax), "duplicate entity_id in taxonomy_verifications"
    for t in tax:
        assert t["verification_status"] in ALLOWED_RESOLVED, (t["entity_id"], t["verification_status"])
        assert t["accepted_name"], t["entity_id"]
        assert t["verified_at"] and t["sources"]
        if t["verification_type"] == "chemical":
            assert t["pubchem_cid"] and t["molecular_formula"], t["entity_id"]
        else:
            assert t["gbif_usage_key"] or t["inat_taxon_id"], t["entity_id"]
    # curated checks for tricky names discovered during verification
    assert tax_by["black_seed"]["accepted_name"].startswith("Nigella sativa")
    assert "Dolomiaea costus" in tax_by["costus"]["accepted_name"]
    assert tax_by["costus"]["verification_status"] == "verified_synonym"
    assert "Vicia lens" in tax_by["lentil"]["accepted_name"]
    assert "Prunus amygdalus" in tax_by["almond"]["accepted_name"]
    assert tax_by["almond"]["verification_status"] == "verified_synonym"
    assert tax_by["shabram"]["verification_status"] == "verified_name_in_use"
    assert tax_by["pumpkin"]["verification_status"] == "verified_multi_candidate"
    assert tax_by["mustard"]["gbif_usage_key"] and "Sinapis" in tax_by["mustard"]["accepted_name"]
    assert tax_by["salt"]["pubchem_cid"] == 5234
    for chem in ("salt", "silver", "gold", "antimony", "lime"):
        assert tax_by[chem]["verification_status"] == "verified_chemical_identity"
    # public export must not contain lexicon-only entities
    assert all(t["entity_id"] in {e["entity_id"] for e in ents} for t in tax)


def test_local_taxonomy_verification_artifact():
    p = KDIR / "taxonomy_verification.json"
    if not p.exists():
        pytest.skip("local working artifacts not present (tracked public export is covered separately)")
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["total"] == 98 and len(d["items"]) == 98
    assert all(it["verification_status"] in ALLOWED_RESOLVED for it in d["items"])
    assert "GBIF" in d["method"] and "iNaturalist" in d["method"] and "PubChem" in d["method"]
    assert "لا يثبت" in d["scope_note"]


def test_external_image_manifest_quality():
    manifest = json.loads((ROOT / "data/images/external_manifest.json").read_text(encoding="utf-8"))
    items = manifest["items"]
    assert manifest["downloaded"] == len(items) >= 230
    assert manifest["targets"] >= 240
    by_src: dict[str, int] = {}
    for it in items:
        by_src[it["source_type"]] = by_src.get(it["source_type"], 0) + 1
        assert it["publication_status"] == "publishable"
        assert it["file_path"].startswith("data/images/external/")
        assert (ROOT / it["file_path"]).exists(), it["file_path"]
        assert it["source_url"] and it["source_page_url"] and it["author"] and it["license"] and it["attribution_text"]
        assert not BAD_LICENSE_RE.search(it["license"]), (it["entity_id"], it["license"])
        assert it["retrieved_at"]
    assert by_src.get("wikimedia_commons", 0) >= 200
    assert by_src.get("inaturalist", 0) >= 10
    assert manifest["errors_count"] <= 5, f"too many target failures: {manifest['errors']}"


def test_public_images_are_publishable_and_licensed():
    imgs = jl(PUB / "images.jsonl")
    assert len(imgs) == 218
    for im in imgs:
        assert im["publication_status"] == "publishable"
        assert im["license"] and not BAD_LICENSE_RE.search(im["license"]), im["license"]
        assert im["source_url"] and im["source_page_url"] and im["attribution_text"]
        assert im["license_url"] or im["license"] == "Public domain"
        assert (ROOT / im["file_path"]).exists(), im["file_path"]
        assert im["entity_id"]
    # no book-scan images may leak into the public export
    assert not any((im["source_type"] or "").startswith("book_scan") for im in imgs)


def test_takhrij_hints_are_local_only():
    pub_hint = PUB / "takhrij_hints.jsonl"
    if pub_hint.exists():
        assert jl(pub_hint) == [], "edition footnote hints leaked into public JSONL export"
    for pubdb in (ROOT / "data/exports/public/pmkb_public.sqlite", ROOT / "data/database/pmkb.sqlite"):
        if not pubdb.exists():
            continue
        con = sqlite3.connect(str(pubdb))
        if pubdb.name == "pmkb_public.sqlite":
            assert con.execute("SELECT COUNT(*) FROM takhrij_hints").fetchone()[0] == 0
            assert con.execute("SELECT COUNT(*) FROM hadiths WHERE grade IS NOT NULL OR grade_by IS NOT NULL OR grade_source IS NOT NULL OR external_url IS NOT NULL").fetchone()[0] == 0
        con.close()
    local = KDIR / "takhrij_hints_local.jsonl"
    if not local.exists():
        return
    hints = jl(local)
    assert len(hints) >= 500
    assert all(h["release_status"] == "edition_restricted" for h in hints)
    assert all(h["verification_status"] == "editor_footnote_extracted_not_independently_verified" for h in hints)
    assert len({h["hint_id"] for h in hints}) == len(hints)
    linked = [h for h in hints if h.get("hadith_id")]
    assert len(linked) >= 200
    assert any(h.get("grade_hint") for h in hints)
    local_db = ROOT / "data/database/pmkb.sqlite"
    if local_db.exists():
        con = sqlite3.connect(str(local_db))
        assert con.execute("SELECT COUNT(*) FROM takhrij_hints").fetchone()[0] == len(hints)
        assert con.execute("SELECT COUNT(*) FROM hadiths WHERE grade IS NOT NULL OR grade_by IS NOT NULL OR grade_source IS NOT NULL").fetchone()[0] == 0
        con.close()


def test_ocr_reviewed_empty_pages_recorded():
    p = ROOT / "data/review/ocr_reviewed.json"
    assert p.exists()
    d = json.loads(p.read_text(encoding="utf-8"))
    accepted = {int(it["page"]) for it in d["items"] if it["decision"] == "accepted_no_text"}
    assert accepted == {40, 238, 406, 614, 615, 616}
    assert len(d.get("reocr_items", [])) == 3
    rep = json.loads((ROOT / "data/review/validation_report.json").read_text(encoding="utf-8"))
    assert rep["checks_passed"] == rep["checks_total"] >= 27, "validation should pass all checks after review record"
    assert rep["ok"] is True
