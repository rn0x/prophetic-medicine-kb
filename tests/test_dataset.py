"""Integration / acceptance tests over built artifacts. Skipped automatically if data was not built."""
import json
import sqlite3
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/database/pmkb.sqlite"
pytestmark = pytest.mark.skipif(not DB.exists(), reason="database not built yet (run python -m pmkb build-db)")


@pytest.fixture(scope="module")
def con():
    c = sqlite3.connect(str(DB))
    c.row_factory = sqlite3.Row
    yield c
    c.close()


def test_database_integrity_and_fks(con):
    assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert con.execute("PRAGMA foreign_key_check").fetchall() == []


def test_no_orphans(con):
    checks = [
        "SELECT COUNT(*) FROM passages p LEFT JOIN pages g ON g.page_number=p.page_number WHERE g.page_number IS NULL",
        "SELECT COUNT(*) FROM entity_mentions m LEFT JOIN entities e ON e.entity_id=m.entity_id WHERE e.entity_id IS NULL",
        "SELECT COUNT(*) FROM claims c LEFT JOIN passages p ON p.passage_id=c.passage_id WHERE p.passage_id IS NULL",
        "SELECT COUNT(*) FROM hadiths h LEFT JOIN passages p ON p.passage_id=h.passage_id WHERE p.passage_id IS NULL",
        "SELECT COUNT(*) FROM knowledge_cards c WHERE NOT EXISTS (SELECT 1 FROM card_passages cp WHERE cp.card_id=c.card_id)",
        "SELECT COUNT(*) FROM quran_references q LEFT JOIN passages p ON p.passage_id=q.passage_id WHERE p.passage_id IS NULL",
    ]
    for sql in checks:
        assert con.execute(sql).fetchone()[0] == 0, sql


def test_full_page_coverage(con):
    assert con.execute("SELECT COUNT(*) FROM pages").fetchone()[0] == 617
    assert con.execute("SELECT COUNT(*) FROM ocr_pages").fetchone()[0] == 617
    failed_pages = {r[0] for r in con.execute("SELECT page_number FROM ocr_pages WHERE error IS NOT NULL AND error != ''")}
    # explained non-text pages: p.40 full-page photograph, pp.614-616 blank/faint scans
    assert failed_pages <= {40, 614, 615, 616}, f"unexplained failed OCR pages: {sorted(failed_pages)}"
    photo_pages = {r[0] for r in con.execute("SELECT page_number FROM images WHERE source_type='book_scan_photo'")}
    assert 40 in photo_pages


def test_text_layer_absent_and_ocr_engine_recorded(con):
    assert con.execute("SELECT COUNT(*) FROM pages WHERE text_layer=1").fetchone()[0] == 0
    engines = {r[0] for r in con.execute("SELECT DISTINCT engine FROM ocr_pages")}
    assert engines == {"nuqta"}


def test_sample_pages_text(con):
    for page, needle in [(13, "الْأَبْدَانِ"), (491, "الْعَسَلِ"), (56, "الْعَسَلَ"), (107, "السَّنَا")]:
        r = con.execute("SELECT text FROM passages WHERE page_number=? LIMIT 1", (page,)).fetchone()
        assert r is not None, f"no passage on page {page}"
        assert needle in r["text"], f"expected {needle!r} on page {page}"


def test_claims_verbatim_and_sources(con):
    bad = 0
    n = 0
    for r in con.execute("SELECT c.claim_text, p.text, c.source_page, c.source_passage_id FROM claims c JOIN passages p ON p.passage_id=c.passage_id"):
        n += 1
        assert r["source_page"] is not None and r["source_passage_id"] is not None
        if " ".join(r["claim_text"].split()) not in " ".join(r["text"].split()):
            bad += 1
    assert n > 1000, f"too few claims: {n}"
    assert bad == 0, f"{bad} claims are not verbatim substrings of their source passage"


def test_no_fabricated_takhrij_or_grades(con):
    assert con.execute("SELECT COUNT(*) FROM hadiths WHERE grade IS NOT NULL OR grade_by IS NOT NULL OR grade_source IS NOT NULL OR external_url IS NOT NULL").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM hadiths WHERE verification_status != 'not_verified_externally'").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM claims WHERE modern_evidence_status != 'not_reviewed'").fetchone()[0] == 0


def test_scientific_names_have_status(con):
    assert con.execute("SELECT COUNT(*) FROM entities WHERE scientific_name IS NOT NULL AND (scientific_name_status IS NULL OR scientific_name_status NOT IN ('commonly_identified','genus_level','uncertain'))").fetchone()[0] == 0


def test_cards_have_sources_and_extractive_summary(con):
    n = con.execute("SELECT COUNT(*) FROM knowledge_cards").fetchone()[0]
    assert n >= 100
    rows = con.execute("SELECT c.card_id, c.summary_ar, (SELECT COUNT(*) FROM card_passages cp WHERE cp.card_id=c.card_id) AS s FROM knowledge_cards c").fetchall()
    assert all(r["s"] > 0 for r in rows), "card without source passages"
    checked = 0
    checked_with_probe = 0
    for r in rows:
        summary = (r["summary_ar"] or "").strip()
        if not summary:
            continue
        assert 20 <= len(summary) <= 360, f"card {r['card_id']} summary length out of bounds: {len(summary)}"
        srcs = [x[0] for x in con.execute(
            "SELECT REPLACE(p.text, char(10), ' ') FROM card_passages cp JOIN passages p ON p.passage_id=cp.passage_id WHERE cp.card_id=?",
            (r["card_id"],))]
        joined = " ⏎ ".join(srcs)
        # at least one verbatim probe from the summary must exist in one of the card's source passages
        probes = [summary[:35], summary[len(summary) // 2: len(summary) // 2 + 35], summary[:60]]
        if any(len(pb.strip()) >= 20 and pb.strip() in joined for pb in probes):
            checked_with_probe += 1
        checked += 1
    assert checked >= 100
    assert checked_with_probe >= int(checked * 0.85), f"only {checked_with_probe}/{checked} summaries have a verbatim probe in their source passages"


def test_entities_and_relations(con):
    n = con.execute("SELECT COUNT(*) FROM entities WHERE mentions > 0").fetchone()[0]
    assert n >= 80
    assert con.execute("SELECT COUNT(*) FROM entities WHERE entity_id='black_seed' AND mentions > 0").fetchone()[0] == 1
    # duplicate aliases must not exist
    assert con.execute("SELECT COUNT(*) FROM (SELECT alias_search FROM entity_aliases GROUP BY alias_search HAVING COUNT(*) > 1)").fetchone()[0] == 0
    # relations only between known entities
    assert con.execute("SELECT COUNT(*) FROM relations r LEFT JOIN entities a ON a.entity_id=r.src_entity_id LEFT JOIN entities b ON b.entity_id=r.dst_entity_id WHERE a.entity_id IS NULL OR b.entity_id IS NULL").fetchone()[0] == 0


def test_arabic_search_behaviour(con):
    from pmkb.search import search
    variants = ["الحبة السوداء", "الحبه السودا", "الحَبَّةُ السَّوْدَاءُ"]
    result_sets = []
    for q in variants:
        res = search(q, limit=5, con=con)
        assert res, f"no results for {q}"
        result_sets.append({(r["kind"], r["ref_id"]) for r in res})
    assert result_sets[0] & result_sets[1] & result_sets[2], "spelling/diacritic variants do not share results"
    assert search("زنجبيل", limit=3, con=con)
    assert search("التلبينه", limit=3, con=con)
    # substring inside a word (not just prefix)
    assert search("سوداء", kind="all", limit=3, con=con)


def test_public_export_excludes_restricted(con):
    pub = ROOT / "data/exports/public"
    assert (pub / "manifest.json").exists()
    pages_ok = True
    for line in open(pub / "jsonl/passages.jsonl", encoding="utf-8"):
        p = json.loads(line)
        if not (11 <= p["page_number"] <= 598):
            pages_ok = False
            break
    assert pages_ok
    for line in open(pub / "jsonl/images.jsonl", encoding="utf-8"):
        im = json.loads(line)
        assert im["publication_status"] == "publishable" and im["license"] and im["source_url"] and im["attribution_text"]
    for line in open(pub / "jsonl/knowledge_cards.jsonl", encoding="utf-8"):
        assert json.loads(line)["release_status"] == "public"


def test_exports_all_formats_readable():
    import csv
    pub = ROOT / "data/exports/public"
    for t in ["entities", "knowledge_cards", "passages", "hadiths"]:
        assert (pub / "json" / f"{t}.json").exists()
        json.loads((pub / "json" / f"{t}.json").read_text(encoding="utf-8"))
        assert (pub / "jsonl" / f"{t}.jsonl").exists()
        with open(pub / "csv" / f"{t}.csv", encoding="utf-8") as fh:
            assert next(csv.reader(fh))
    try:
        import pyarrow.parquet as pq
    except Exception:
        pytest.skip("pyarrow not installed")
    for t in ["entities", "knowledge_cards", "passages"]:
        tbl = pq.read_table(pub / "parquet" / f"{t}.parquet")
        assert tbl.num_rows > 0


def test_rag_and_training_artifacts():
    rag = ROOT / "data/exports/rag"
    meta = json.loads((rag / "manifest.json").read_text(encoding="utf-8"))
    rows = [json.loads(l) for l in open(rag / "corpus_public.jsonl", encoding="utf-8") if l.strip()]
    assert len(rows) == meta["chunks_public"] and len(rows) > 500
    assert all(11 <= r["page_number"] <= 598 and r["text"].strip() and r["chunk_id"] for r in rows)
    assert all("source_ref" in r and "release_status" in r for r in rows)
    ids = [r["chunk_id"] for r in rows]
    assert len(ids) == len(set(ids))
    tr = ROOT / "data/exports/training"
    stats = json.loads((tr / "stats.json").read_text(encoding="utf-8"))
    total = 0
    for split in ("train", "val", "test"):
        rows_ = [json.loads(l) for l in open(tr / f"{split}.jsonl", encoding="utf-8") if l.strip()]
        total += len(rows_)
        for it in rows_:
            assert it["source"]["page"] and it["source"]["passage_ids"] or it["task_type"] == "section_start_page"
            assert it["question_ar"] and it["answer_ar"]
            if it["task_type"] == "quran_reference":
                assert it["split"] == ("test" if it["source"]["page"] % 10 == 0 else "val" if it["source"]["page"] % 10 == 1 else "train")
    assert total == stats["total"] and total > 100


def test_validation_report_ok():
    rep = ROOT / "data/review/validation_report.json"
    assert rep.exists()
    data = json.loads(rep.read_text(encoding="utf-8"))
    assert data["ok"] is True, f"failed checks: {data.get('critical_failed')}"
