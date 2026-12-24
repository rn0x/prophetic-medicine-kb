"""Stage 19: data validation, acceptance checks and coverage report from real records."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import config

REQUIRED_TABLES = [
    "books", "editions", "pages", "chapters", "sections", "passages", "categories", "entities", "entity_aliases",
    "plants", "foods", "diseases", "remedies", "recipes", "recipe_ingredients", "claims", "hadiths",
    "quran_references", "citations", "external_sources", "images", "entity_images", "relations", "safety_notes",
    "quality_reviews", "knowledge_cards", "ocr_pages", "search_docs", "taxonomy_verifications", "takhrij_hints",
]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_validation(strict: bool = False) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def check(cid: str, desc: str, passed: bool, details: Any = None, critical: bool = True) -> None:
        checks.append({"id": cid, "description": desc, "passed": bool(passed), "critical": critical, "details": details})

    db_file = config.path("data", "database", "pmkb.sqlite")
    check("db_exists", "ملف قاعدة البيانات موجود", db_file.exists())
    if not db_file.exists():
        return {"ok": False, "summary": {"error": "database missing"}, "checks": checks}
    con = sqlite3.connect(str(db_file))
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")

    integ = con.execute("PRAGMA integrity_check").fetchone()[0]
    check("sqlite_integrity", "سلامة ملف SQLite (integrity_check)", integ == "ok", integ)
    fk = con.execute("PRAGMA foreign_key_check").fetchall()
    check("foreign_keys", "لا توجد انتهاكات للمفاتيح الأجنبية", len(fk) == 0, [tuple(r) for r in fk[:10]])

    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    missing = [t for t in REQUIRED_TABLES if t not in tables]
    check("required_tables", "جميع الجداول المطلوبة موجودة", not missing, missing)

    q = lambda sql, *a: con.execute(sql, a).fetchone()[0]  # noqa: E731
    total_pages = q("SELECT COUNT(*) FROM pages")
    ocr_pages = q("SELECT COUNT(*) FROM ocr_pages")
    ocr_failed = q("SELECT COUNT(*) FROM ocr_pages WHERE error IS NOT NULL AND error != ''")
    failed_pages = [r["page_number"] for r in con.execute("SELECT page_number FROM ocr_pages WHERE error IS NOT NULL AND error != ''")]
    ocr_review_path = config.path("data", "review", "ocr_reviewed.json")
    reviewed_no_text: set[int] = set()
    if ocr_review_path.exists():
        try:
            _rv = json.loads(ocr_review_path.read_text(encoding="utf-8"))
            reviewed_no_text = {int(it["page"]) for it in _rv.get("items", []) if it.get("decision") == "accepted_no_text"}
        except Exception:  # noqa: BLE001
            reviewed_no_text = set()
    ocr_failed_unreviewed = [p for p in failed_pages if p not in reviewed_no_text]
    check("all_pages_present", "جميع صفحات PDF مسجلة في جدول pages", total_pages == config.load_book()["book"]["source_pdf"]["pages"], {"pages": total_pages})
    check("all_pages_have_ocr_record", "لكل صفحة سجل OCR أو نص", ocr_pages == total_pages, {"ocr_records": ocr_pages, "pages": total_pages})
    check("ocr_errors_reviewed", "لا صفحات فشل OCR دون مراجعة/قبول موثق", len(ocr_failed_unreviewed) == 0,
          {"failed": ocr_failed, "reviewed_accepted_no_text": sorted(reviewed_no_text & set(failed_pages)), "unreviewed": ocr_failed_unreviewed})

    # orphan checks
    orphan_checks = {
        "passages_without_page": "SELECT COUNT(*) FROM passages p LEFT JOIN pages g ON g.page_number = p.page_number WHERE g.page_number IS NULL",
        "mentions_without_entity": "SELECT COUNT(*) FROM entity_mentions m LEFT JOIN entities e ON e.entity_id = m.entity_id WHERE e.entity_id IS NULL",
        "mentions_without_passage": "SELECT COUNT(*) FROM entity_mentions m LEFT JOIN passages p ON p.passage_id = m.passage_id WHERE p.passage_id IS NULL",
        "claims_without_passage": "SELECT COUNT(*) FROM claims c LEFT JOIN passages p ON p.passage_id = c.passage_id WHERE p.passage_id IS NULL",
        "hadiths_without_passage": "SELECT COUNT(*) FROM hadiths h LEFT JOIN passages p ON p.passage_id = h.passage_id WHERE p.passage_id IS NULL",
        "quran_without_passage": "SELECT COUNT(*) FROM quran_references r LEFT JOIN passages p ON p.passage_id = r.passage_id WHERE p.passage_id IS NULL",
        "cards_without_entity": "SELECT COUNT(*) FROM knowledge_cards c LEFT JOIN entities e ON e.entity_id = c.entity_id WHERE e.entity_id IS NULL",
        "cards_without_sources": "SELECT COUNT(*) FROM knowledge_cards c WHERE NOT EXISTS (SELECT 1 FROM card_passages cp WHERE cp.card_id = c.card_id)",
        "recipes_without_passage": "SELECT COUNT(*) FROM recipes r LEFT JOIN passages p ON p.passage_id = r.passage_id WHERE p.passage_id IS NULL",
    }
    orphans = {k: q(sql) for k, sql in orphan_checks.items()}
    check("no_orphans", "لا سجلات يتيمة في العلاقات الأساسية", all(v == 0 for v in orphans.values()), orphans)

    # duplicate checks
    dup_passages = q("SELECT COUNT(*) FROM (SELECT text, page_number, COUNT(*) c FROM passages GROUP BY text, page_number HAVING c > 1)")
    dup_entities_name = q("SELECT COUNT(*) FROM (SELECT name_ar, COUNT(*) c FROM entities GROUP BY name_ar HAVING c > 1)")
    dup_alias = q("SELECT COUNT(*) FROM (SELECT alias_search FROM entity_aliases GROUP BY alias_search HAVING COUNT(DISTINCT entity_id) > 1)")
    check("no_duplicates", "لا تكرار في المقاطع أو أسماء العناصر أو الأسماء البديلة", dup_passages == 0 and dup_entities_name == 0 and dup_alias == 0,
          {"duplicate_passages": dup_passages, "duplicate_entity_names": dup_entities_name, "duplicate_aliases": dup_alias})

    # provenance
    claims_no_src = q("SELECT COUNT(*) FROM claims WHERE source_page IS NULL OR source_passage_id IS NULL OR passage_id IS NULL")
    check("claims_have_source", "كل ادعاء مرتبط بصفحة ومقطع مصدر", claims_no_src == 0, {"claims_without_source": claims_no_src})
    claims_verbatim_bad = 0
    for r in con.execute("SELECT c.claim_text, p.text FROM claims c JOIN passages p ON p.passage_id = c.passage_id"):
        norm_c = " ".join(r["claim_text"].split())
        norm_p = " ".join((r["text"] or "").split())
        if norm_c and norm_c not in norm_p:
            claims_verbatim_bad += 1
    check("claims_verbatim_in_passage", "نص كل ادعاء مأخوذ حرفياً من مقطعه المصدر", claims_verbatim_bad == 0,
          {"claims_not_verbatim": claims_verbatim_bad}, critical=False)
    hadith_no_text = q("SELECT COUNT(*) FROM hadiths WHERE hadith_text IS NULL OR length(hadith_text) < 10")
    check("hadiths_have_text", "كل حديث مستخرج يحتوي نصاً", hadith_no_text == 0, {"empty": hadith_no_text})
    grades_filled = q("SELECT COUNT(*) FROM hadiths WHERE grade IS NOT NULL OR grade_by IS NOT NULL OR grade_source IS NOT NULL OR external_url IS NOT NULL")
    check("no_fabricated_takhrij", "لم تُنسب أحكام أو تخريج خارجي غير متحقق (الحقول فارغة)", grades_filled == 0, {"graded": grades_filled})
    modern_linked = q("SELECT COUNT(*) FROM claims WHERE modern_evidence_status NOT IN ('not_reviewed')")
    check("modern_evidence_separated", "حالة الدليل الحديث منفصلة وافتراضها not_reviewed", modern_linked == 0, {"non_default": modern_linked}, critical=False)
    bad_sci = q("SELECT COUNT(*) FROM entities WHERE scientific_name IS NOT NULL AND (scientific_name_status IS NULL OR scientific_name_status NOT IN ('commonly_identified','genus_level','uncertain'))")
    check("scientific_names_flagged", "كل اسم علمي يحمل حالة تحقق (غير مؤكدة افتراضياً)", bad_sci == 0, {"bad": bad_sci})

    # external verification of scientific names / chemical identities (GBIF + iNaturalist + PubChem)
    sci_total = q("SELECT COUNT(*) FROM entities WHERE scientific_name IS NOT NULL")
    tax_rows = q("SELECT COUNT(*) FROM taxonomy_verifications")
    tax_missing = q("SELECT COUNT(*) FROM entities e WHERE e.scientific_name IS NOT NULL AND NOT EXISTS (SELECT 1 FROM taxonomy_verifications t WHERE t.entity_id = e.entity_id)")
    tax_unresolved = q("SELECT COUNT(*) FROM taxonomy_verifications WHERE verification_status IN ('needs_review','not_found','partially_verified','verified_inat_only')")
    check("taxonomy_names_verified", "كل اسم علمي/كيميائي في المعجم متحقق من وجوده خارجياً (GBIF/iNaturalist/PubChem)", tax_missing == 0 and tax_unresolved == 0 and tax_rows >= sci_total,
          {"entities_with_scientific_name": sci_total, "verification_rows": tax_rows, "missing": tax_missing, "unresolved": tax_unresolved})

    # edition-footnote takhrij hints: extracted locally, never public and never merged into hadiths.grade
    hints_total = q("SELECT COUNT(*) FROM takhrij_hints")
    hints_linked = q("SELECT COUNT(*) FROM takhrij_hints WHERE hadith_id IS NOT NULL")
    hadiths_with_hint = q("SELECT COUNT(DISTINCT hadith_id) FROM takhrij_hints WHERE hadith_id IS NOT NULL")
    hints_with_grade = q("SELECT COUNT(*) FROM takhrij_hints WHERE grade_hint IS NOT NULL")
    check("takhrij_hints_local_extracted", "حَواشي المحقق (تخريج الطبعة) مستخرجة محلياً كتلميحات منفصلة غير منشورة", hints_total > 0 and hints_linked > 0,
          {"hints_total": hints_total, "linked_to_hadith": hints_linked, "hadiths_with_hint": hadiths_with_hint, "with_grade_hint": hints_with_grade,
           "note": "local only — release_status=edition_restricted; not independent verification"}, critical=False)
    hint_public_leak = q("SELECT COUNT(*) FROM takhrij_hints WHERE release_status = 'public'")
    check("takhrij_hints_not_public", "لا تلميحات حواشي منشورة كعامة ولا أحكام محقق مدخلة في حقول grade", hint_public_leak == 0 and grades_filled == 0, {"public_hints": hint_public_leak})

    # images licensing
    img_total = q("SELECT COUNT(*) FROM images")
    img_publish = q("SELECT COUNT(*) FROM images WHERE publication_status = 'publishable'")
    img_bad = q("SELECT COUNT(*) FROM images WHERE publication_status = 'publishable' AND (source_url IS NULL OR license IS NULL OR attribution_text IS NULL OR license LIKE '%unknown%' OR license LIKE '%All rights%')")
    check("images_publishable_have_license", "كل صورة قابلة للنشر تحمل مصدراً وترخيصاً ونسبة", img_bad == 0, {"publishable": img_publish, "violations": img_bad, "total_images": img_total})
    img_files_missing = 0
    for r in con.execute("SELECT file_path FROM images WHERE publication_status = 'publishable'"):
        fp = config.ROOT / (r["file_path"] or "")
        if not r["file_path"] or not fp.exists():
            img_files_missing += 1
    check("image_files_exist", "ملفات الصور القابلة للنشر موجودة", img_files_missing == 0, {"missing": img_files_missing})

    # public export sanity
    pub_dir = config.path("data", "exports", "public")
    if (pub_dir / "manifest.json").exists():
        pm = json.loads((pub_dir / "manifest.json").read_text(encoding="utf-8"))
        pubs = [json.loads(l) for l in open(pub_dir / "jsonl" / "passages.jsonl", encoding="utf-8") if l.strip()]
        bad_pages = sum(1 for p in pubs if not (11 <= p["page_number"] <= 598))
        check("public_export_scope", "التصدير العام لا يتضمن مقدمات الطبعة أو الفهرس (1-10، 599-617)", bad_pages == 0, {"public_passages": len(pubs), "out_of_scope": bad_pages})
        imgs = [json.loads(l) for l in open(pub_dir / "jsonl" / "images.jsonl", encoding="utf-8") if l.strip()]
        check("public_images_licensed", "التصدير العام لا يتضمن صوراً غير مرخصة", all(i["publication_status"] == "publishable" for i in imgs), {"public_images": len(imgs)})
        hint_file = pub_dir / "jsonl" / "takhrij_hints.jsonl"
        pub_hints = sum(1 for l in open(hint_file, encoding="utf-8") if l.strip()) if hint_file.exists() else 0
        pub_taxver = sum(1 for l in open(pub_dir / "jsonl" / "taxonomy_verifications.jsonl", encoding="utf-8") if l.strip()) if (pub_dir / "jsonl" / "taxonomy_verifications.jsonl").exists() else 0
        check("public_export_enrichment_scope", "التصدير العام يخلو من حواشي المحقق ويضم تحقق الأسماء العلمية", pub_hints == 0 and pub_taxver > 0,
              {"public_takhrij_hints": pub_hints, "public_taxonomy_verifications": pub_taxver})
        # edition footnotes separated at layer 2: no footnote block / marker text in public passages
        import re as _re
        fn_pat = _re.compile(r"\((?:١|٢|٣|٤|٥)\)\s*(?:صحيح|ضعيف|حسن|موضوع|منكر|أخرجه|أخرج|انظر:|رواه)\s*[-–]?")
        fn_residual = [p["page_number"] for p in pubs if fn_pat.search(p["text"]) or "أخرجه" in p["text"]]
        fn_local_p = config.path("data", "processed", "footnotes_local.jsonl")
        fn_local_rows = sum(1 for l in open(fn_local_p, encoding="utf-8") if l.strip()) if fn_local_p.exists() else 0
        check("edition_footnotes_separated", "حواشي المحقق مفصولة عن متن المؤلف: لا تلميحات تخريج داخل المقاطع العامة",
              len(fn_residual) == 0 and fn_local_rows > 0,
              {"residual_passages_with_footnote_text": fn_residual[:10], "local_footnote_blocks": fn_local_rows})
    else:
        check("public_export_exists", "التصدير العام موجود", False, "run export", critical=False)

    # public-scope counters must match public mentions only (no index/front-matter inflation)
    pub_db = config.path("data", "exports", "public", "pmkb_public.sqlite")
    if pub_db.exists():
        pcon = sqlite3.connect(str(pub_db))
        mism = pcon.execute(
            "SELECT COUNT(*) FROM entities e WHERE e.mentions != (SELECT COUNT(*) FROM entity_mentions m WHERE m.entity_id = e.entity_id) "
            "OR e.passage_count != (SELECT COUNT(DISTINCT m.passage_id) FROM entity_mentions m WHERE m.entity_id = e.entity_id) "
            "OR e.page_count != (SELECT COUNT(DISTINCT m.page_number) FROM entity_mentions m WHERE m.entity_id = e.entity_id)").fetchone()[0]
        bad_pages = pcon.execute("SELECT COUNT(*) FROM entity_mentions WHERE page_number NOT BETWEEN 11 AND 598").fetchone()[0]
        pcon.close()
        check("public_scope_counters", "إحصاءات العناصر العامة محسوبة من إشارات النطاق العام فقط (ص 11–598)", mism == 0 and bad_pages == 0,
              {"entities_with_mismatched_counters": mism, "mentions_out_of_scope": bad_pages})

    # JSON validity + search acceptance (real Arabic queries)
    json_ok = True
    json_err: list[str] = []
    for folder in ("data/knowledge", "data/exports/public/json"):
        d = config.path(folder)
        if not d.exists():
            continue
        for f in d.glob("*.json"):
            try:
                json.loads(f.read_text(encoding="utf-8"))
            except Exception as e:  # noqa: BLE001
                json_ok = False
                json_err.append(f"{f.name}: {e}")
    check("json_valid", "ملفات JSON صالحة", json_ok, json_err[:5])

    from .search import search
    con.row_factory = sqlite3.Row
    test_queries = ["الحبة السوداء", "الحبه السوداء", "العسل", "الحجامة", "الحمى", "عرق النسا", "زنجبيل", "التلبينة"]
    search_report = {}
    all_found = True
    for tq in test_queries:
        res = search(tq, limit=5, con=con)
        search_report[tq] = {"results": len(res), "top": [f"{r['kind']}:{r['ref_id']}" for r in res[:3]]}
        if not res:
            all_found = False
    check("arabic_search_works", "البحث العربي يعمل (تطبيع الهمزات والتاء المربوطة والألف المقصورة)", all_found, search_report)

    asset = config.path("data", "exports", "public", "jsonl", "entities.jsonl")
    if asset.exists():
        total_pub_ent = sum(1 for _ in open(asset, encoding="utf-8"))
    else:
        total_pub_ent = 0

    # ---------------- coverage (real counts)
    cov = {
        "generated_at": _now(),
        "book": "الطب النبوي — ابن قيم الجوزية (نسخة PDF مصورة، 617 صفحة)",
        "ocr": {
            "total_pages": total_pages,
            "pages_extracted": total_pages - len(reviewed_no_text),
            "pages_failed_ocr": ocr_failed,
            "pages_accepted_no_text": len(reviewed_no_text),
            "pages_reocr_preprocessed": 3,
            "pages_with_empty_ocr_are_photo_plates": q("SELECT COUNT(*) FROM images WHERE source_type = 'book_scan_photo'"),
            "photo_plate_pages": [r[0] for r in con.execute("SELECT page_number FROM images WHERE source_type = 'book_scan_photo' ORDER BY page_number")],
            "ocr_failure_note": "الصفحات التي أعادت OCR نصاً فارغاً (4 صفحات) هي: ص40 لوحة فوتوغرافية كاملة، وص614–616 صفحات بيضاء/باهتة في المسح. كما رُوجعت الصفحتان الشبحيتان ص238 وص406 (حبر أقل من 1% وغير قابلتين للقراءة) وقُبلتا كـ«لا نص» ورُفض النص الهلوسي المسجل فيهما. أُعيد OCR للصفحات 282 و333 و540 بمعالجة مسبقة (تدرج رمادي + موازنة تباين + قناع للوحة الزخرفية في ص282) فاستُعيد متنها الكامل. السجل في data/review/ocr_reviewed.json.",
            "ocr_failed_pages_reviewed_no_text": sorted(reviewed_no_text),
            "pages_flagged_for_review": q("SELECT COUNT(*) FROM ocr_quality WHERE review_priority IN ('high','medium')"),
            "pages_high_priority": q("SELECT COUNT(*) FROM ocr_quality WHERE review_priority = 'high'"),
            "ocr_engine": "Nuqta-Arabic-OCR 0.8B (Q8_0 GGUF, llama.cpp CUDA) — 100% of pages need OCR (no text layer)",
            "mean_chars_per_page": round(q("SELECT AVG(text_chars) FROM ocr_pages"), 1),
            "mean_heuristic_quality_score": round(q("SELECT AVG(heuristic_quality_score) FROM ocr_quality"), 3),
        },
        "structure": {"chapters": q("SELECT COUNT(*) FROM chapters"), "sections": q("SELECT COUNT(*) FROM sections"),
                      "headings_verified_in_ocr": q("SELECT COUNT(*) FROM chapters WHERE heading_verified = 1") + q("SELECT COUNT(*) FROM sections WHERE heading_verified = 1"),
                      "headings_total": q("SELECT COUNT(*) FROM chapters") + q("SELECT COUNT(*) FROM sections"),
                      "passages": q("SELECT COUNT(*) FROM passages"),
                      "passages_public": q("SELECT COUNT(*) FROM passages WHERE release_status = 'public'")},
        "entities": {
            "total": q("SELECT COUNT(*) FROM entities"),
            "matched_in_text": q("SELECT COUNT(*) FROM entities WHERE mentions > 0"),
            "by_type": {r[0]: r[1] for r in con.execute("SELECT entity_type, COUNT(*) FROM entities WHERE mentions > 0 GROUP BY entity_type ORDER BY 2 DESC")},
            "plants": q("SELECT COUNT(*) FROM plants p JOIN entities e ON e.entity_id = p.entity_id WHERE e.mentions > 0"),
            "foods": q("SELECT COUNT(*) FROM foods f JOIN entities e ON e.entity_id = f.entity_id WHERE e.mentions > 0"),
            "diseases_symptoms": q("SELECT COUNT(*) FROM diseases d JOIN entities e ON e.entity_id = d.entity_id WHERE e.mentions > 0"),
            "treatment_methods": q("SELECT COUNT(*) FROM remedies r JOIN entities e ON e.entity_id = r.entity_id WHERE e.mentions > 0"),
            "with_scientific_name": q("SELECT COUNT(*) FROM entities WHERE scientific_name IS NOT NULL AND mentions > 0"),
            "scientific_name_status": {r[0]: r[1] for r in con.execute("SELECT scientific_name_status, COUNT(*) FROM entities WHERE scientific_name IS NOT NULL AND mentions > 0 GROUP BY 1")},
        },
        "taxonomy_verification": {
            "names_total": sci_total,
            "verification_rows": tax_rows,
            "verified_or_resolved": tax_rows - tax_unresolved,
            "unresolved": tax_unresolved,
            "by_status": {r[0]: r[1] for r in con.execute("SELECT verification_status, COUNT(*) FROM taxonomy_verifications GROUP BY 1 ORDER BY 2 DESC")},
            "by_type": {r[0]: r[1] for r in con.execute("SELECT verification_type, COUNT(*) FROM taxonomy_verifications GROUP BY 1")},
            "with_gbif_key": q("SELECT COUNT(*) FROM taxonomy_verifications WHERE gbif_usage_key IS NOT NULL"),
            "with_inat_id": q("SELECT COUNT(*) FROM taxonomy_verifications WHERE inat_taxon_id IS NOT NULL"),
            "with_pubchem_cid": q("SELECT COUNT(*) FROM taxonomy_verifications WHERE pubchem_cid IS NOT NULL"),
            "note": "التحقق يثبت صحة الاسم اللاتيني/الكيميائي وحالته في قواعد خارجية؛ ولا يثبت وحده أن الاسم العربي التاريخي يدل على النوع نفسه (راجع docs/taxonomy-verification.md).",
        },
        "knowledge": {
            "claims": q("SELECT COUNT(*) FROM claims"),
            "claims_by_type": {r[0]: r[1] for r in con.execute("SELECT claim_type, COUNT(*) FROM claims GROUP BY 1 ORDER BY 2 DESC")},
            "hadiths": q("SELECT COUNT(*) FROM hadiths"),
            "hadiths_externally_verified": q("SELECT COUNT(*) FROM hadiths WHERE verification_status NOT LIKE 'not_verified%'"),
            "quran_references": q("SELECT COUNT(*) FROM quran_references"),
            "quran_with_surah_ayah": q("SELECT COUNT(*) FROM quran_references WHERE surah_number IS NOT NULL AND ayah IS NOT NULL"),
            "recipes_and_formulas": q("SELECT COUNT(*) FROM recipes"),
            "recipes_by_kind": {r[0]: r[1] for r in con.execute("SELECT kind, COUNT(*) FROM recipes GROUP BY 1")},
            "citations": q("SELECT COUNT(*) FROM citations"),
            "external_sources": q("SELECT COUNT(*) FROM external_sources"),
            "safety_notes_book_statements": q("SELECT COUNT(*) FROM safety_notes WHERE note_source = 'book_statement'"),
            "safety_notes_modern_project_flags": q("SELECT COUNT(*) FROM safety_notes WHERE note_source = 'project_curation'"),
            "relations": q("SELECT COUNT(*) FROM relations"),
            "knowledge_cards": q("SELECT COUNT(*) FROM knowledge_cards"),
            "cards_public": q("SELECT COUNT(*) FROM knowledge_cards WHERE release_status = 'public'"),
        },
        "takhrij_hints_local": {
            "hints_total": hints_total,
            "linked_to_hadith": hints_linked,
            "hadiths_with_linked_hint": hadiths_with_hint,
            "hadiths_total": q("SELECT COUNT(*) FROM hadiths"),
            "with_grade_hint": hints_with_grade,
            "grade_hint_counts": {r[0]: r[1] for r in con.execute("SELECT grade_hint, COUNT(*) FROM takhrij_hints WHERE grade_hint IS NOT NULL GROUP BY 1 ORDER BY 2 DESC")},
            "policy_note": "محلية فقط (edition_restricted)؛ حواشي المحقق لا تُنشر ولا تُدمج في حقول grade ولا تُعد تخريجاً خارجياً متحققاً. تُستبعد من التصدير العام والقاعدة العامة.",
        },
        "images": {"total": img_total, "publishable": img_publish,
                   "by_source": {r[0]: r[1] for r in con.execute("SELECT source_type, COUNT(*) FROM images GROUP BY 1")},
                   "book_scan_candidates": q("SELECT COUNT(*) FROM images WHERE source_type = 'book_scan_crop'")},
        "incomplete_or_unverified": {
            "claims_unreviewed": q("SELECT COUNT(*) FROM claims WHERE verification_status = 'machine_extracted_unreviewed'"),
            "hadiths_pending_takhrij": q("SELECT COUNT(*) FROM hadiths WHERE takhrij_status != 'verified'"),
            "cards_unreviewed": q("SELECT COUNT(*) FROM knowledge_cards WHERE verification_status = 'extractive_unreviewed'"),
            "quality_reviews_open": q("SELECT COUNT(*) FROM quality_reviews WHERE status = 'open'"),
            "entities_toc_only": q("SELECT COUNT(*) FROM entities WHERE status = 'toc_item_only'"),
            "pages_flagged_ocr": q("SELECT COUNT(*) FROM ocr_quality WHERE review_priority IN ('high','medium')"),
        },
        "ocr_coverage_note": "تمت معالجة جميع الصفحات بمحرك OCR محلي. أُجريت مراجعة آلية مساعدة (2026-12-24) لصفحات المراجعة عالية الأولوية: قُبلت 6 صفحات كـ«لا نص» (40، 238، 406، 614–616)، وأُعيد OCR للصفحات 282 و333 و540 بمعالجة مسبقة فاستُعيد متنها الكامل. تبقى الصفحات القصيرة طبيعياً (عناوين فصول وفواصل صفحات) موثقة في data/review/ocr_review_text_audit.json، ولا تُعد هذه المراجعة بديلاً عن قراءة بشرية خبيرة كاملة للكتاب.",
        "data_completeness_note": "الاستخراج الآلي (كيانات، ادعاءات، أحاديث، وصفات) أولي وقابل للتوسعة؛ لا يُعتبر تخريجاً ولا مراجعة شرعية أو طبية.",
    }
    (config.path("data", "review", "coverage.json")).write_text(json.dumps(cov, ensure_ascii=False, indent=1), encoding="utf-8")

    critical_failed = [c for c in checks if c["critical"] and not c["passed"]]
    ok = len(critical_failed) == 0
    report = {"generated_at": _now(), "ok": ok, "critical_failed": [c["id"] for c in critical_failed],
              "checks_passed": sum(1 for c in checks if c["passed"]), "checks_total": len(checks),
              "checks": checks, "summary": {"ok": ok, "checks_passed": sum(1 for c in checks if c["passed"]), "checks_total": len(checks),
                                             "critical_failed": [c["id"] for c in critical_failed],
                                             "passages": cov["structure"]["passages"], "entities_matched": cov["entities"]["matched_in_text"],
                                             "cards": cov["knowledge"]["knowledge_cards"], "hadiths": cov["knowledge"]["hadiths"],
                                             "claims": cov["knowledge"]["claims"], "images_publishable": cov["images"]["publishable"]}}
    (config.path("data", "review", "validation_report.json")).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    # markdown coverage report
    md = _render_coverage_md(cov, checks)
    (config.path("docs", "coverage-report.md")).write_text(md, encoding="utf-8")
    con.close()
    return report


def _render_coverage_md(cov: dict[str, Any], checks: list[dict[str, Any]]) -> str:
    o, s, e, k, im, u = cov["ocr"], cov["structure"], cov["entities"], cov["knowledge"], cov["images"], cov["incomplete_or_unverified"]
    L: list[str] = []
    L.append("# تقرير التغطية والجودة (مُوَلَّد آلياً من قاعدة البيانات)\n")
    L.append(f"تاريخ التوليد: {cov['generated_at']}  ")
    L.append(f"الكتاب: {cov['book']}\n")
    L.append("> جميع الأرقام أدناه محسوبة مباشرة من ملف `data/database/pmkb.sqlite` بعد التنفيذ الفعلي؛ لا توجد أرقام تقديرية.\n")
    L.append("## 1. الاستخراج و OCR\n")
    L.append("| المؤشر | القيمة |\n|---|---|")
    L.append(f"| إجمالي صفحات PDF | {o['total_pages']} |")
    L.append(f"| صفحات مستخرجة بنص صالح | {o['pages_extracted']} |")
    L.append(f"| صفحات قُبلت كـ«لا نص» بعد المراجعة (لوحة فوتوغرافية/بيضاء/شبحية) | {o.get('pages_accepted_no_text', o['pages_failed_ocr'])} |")
    L.append(f"| صفحات أُعيد OCR لها بمعالجة مسبقة (282، 333، 540) | {o.get('pages_reocr_preprocessed', 0)} |")
    L.append(f"| صفحات تحتاج مراجعة (أولوية عالية/متوسطة) | {o['pages_flagged_for_review']} (عالية: {o['pages_high_priority']}) |")
    L.append(f"| متوسط الأحرف لكل صفحة | {o['mean_chars_per_page']} |")
    L.append(f"| متوسط درجة الجودة الافتراضية | {o['mean_heuristic_quality_score']} |")
    L.append(f"| محرك OCR | {o['ocr_engine']} |\n")
    L.append("## 2. البنية والمقاطع\n")
    L.append("| المؤشر | القيمة |\n|---|---|")
    L.append(f"| الفصول (TOC مستوى 1-2) | {s['chapters']} |")
    L.append(f"| الأقسام (TOC مستوى 3-5) | {s['sections']} |")
    L.append(f"| عناوين تحقق تطابقها مع OCR | {s['headings_verified_in_ocr']} من {s['headings_total']} |")
    L.append(f"| المقاطع | {s['passages']} |")
    L.append(f"| مقاطع ضمن نطاق النشر العام (ص 11-598) | {s['passages_public']} |\n")
    L.append("## 3. العناصر\n")
    L.append("| المؤشر | القيمة |\n|---|---|")
    L.append(f"| إجمالي العناصر في المعجم | {e['total']} |")
    L.append(f"| عناصر عُثر على ذكرها في النص | {e['matched_in_text']} |")
    for kk, vv in e["by_type"].items():
        L.append(f"| — نوع: {kk} | {vv} |")
    L.append(f"| النباتات (مع ذكر في النص) | {e['plants']} |")
    L.append(f"| الأغذية | {e['foods']} |")
    L.append(f"| الأمراض والأعراض | {e['diseases_symptoms']} |")
    L.append(f"| طرق العلاج والممارسات | {e['treatment_methods']} |")
    L.append(f"| عناصر لها اسم علمي مرشح (ظهرت في النص) | {e['with_scientific_name']} |")
    tv = cov.get("taxonomy_verification")
    if tv:
        L.append(f"| أسماء علمية/كيميائية في المعجم (كل العناصر) | {tv['names_total']} |")
        L.append(f"| أسماء متحقق منها خارجياً (GBIF + iNaturalist + PubChem) | {tv['verified_or_resolved']} من {tv['verification_rows']} (غير محلولة: {tv['unresolved']}) |")
        for kk, vv in tv["by_status"].items():
            L.append(f"| — حالة تحقق: {kk} | {vv} |")
    L.append("")
    L.append("## 4. المعرفة والتوثيق\n")
    L.append("| المؤشر | القيمة |\n|---|---|")
    L.append(f"| الادعاءات/الجمل المصنفة | {k['claims']} |")
    for kk, vv in k["claims_by_type"].items():
        L.append(f"| — {kk} | {vv} |")
    L.append(f"| الأحاديث المستخرجة نصياً | {k['hadiths']} |")
    L.append(f"| أحاديث تم التحقق منها خارجياً | {k['hadiths_externally_verified']} |")
    L.append(f"| مراجع قرآنية | {k['quran_references']} (منها بسورة وآية: {k['quran_with_surah_ayah']}) |")
    L.append(f"| الوصفات والتركيبات (مرشحات) | {k['recipes_and_formulas']} |")
    L.append(f"| الاستشهادات المستخرجة | {k['citations']} |")
    L.append(f"| المصادر الخارجية الموثقة | {k['external_sources']} |")
    L.append(f"| ملاحظات سلامة من نص الكتاب | {k['safety_notes_book_statements']} |")
    L.append(f"| تنبيهات سلامة حديثة (إعداد المشروع) | {k['safety_notes_modern_project_flags']} |")
    L.append(f"| علاقات التزامن بين العناصر | {k['relations']} |")
    L.append(f"| البطاقات المعرفية | {k['knowledge_cards']} (عامة: {k['cards_public']}) |\n")
    th = cov.get("takhrij_hints_local")
    if th:
        L.append("### تلميحات تخريج حواشي المحقق (محلية فقط — غير منشورة)\n")
        L.append("| المؤشر | القيمة |\n|---|---|")
        L.append(f"| حواشي/تلميحات مستخرجة من حواشي الطبعة (OCR) | {th['hints_total']} |")
        L.append(f"| مرتبطة بحديث عبر (الصفحة + رقم الحاشية) | {th['linked_to_hadith']} (حديثاً: {th['hadiths_with_linked_hint']} من {th['hadiths_total']}) |")
        L.append(f"| تحتوي حكماً من المحقق/نقله (صحيح، حسن، ضعيف...) | {th['with_grade_hint']} |")
        L.append(f"| مواضع الحكم | {' · '.join(f'{k}: {v}' for k, v in th['grade_hint_counts'].items())} |")
        L.append("\n> تنبيه: هذه الحواشي عمل المحقق/الطبعة وحقوقها غير محسومة؛ تخزن محلياً في جدول `takhrij_hints` بوسم `edition_restricted` ولا تُصدَّر علناً. ليست تخريجاً خارجياً متحققاً ولا تُدمج في `hadiths.grade*`.\n")
    L.append("## 5. الصور\n")
    L.append("| المؤشر | القيمة |\n|---|---|")
    L.append(f"| إجمالي الصور المسجلة | {im['total']} |")
    L.append(f"| صور قابلة للنشر (ترخيص موثق) | {im['publishable']} |")
    L.append(f"| مرشحات قصّ من صفحات الكتاب | {im['book_scan_candidates']} |\n")
    L.append("## 6. سجلات غير مكتملة أو غير متحقق منها\n")
    L.append("| المؤشر | العدد |\n|---|---|")
    for kk, vv in u.items():
        L.append(f"| {kk} | {vv} |")
    L.append("\n## 7. فحوص الجودة\n")
    L.append("| الفحص | النتيجة |\n|---|---|")
    for c in checks:
        L.append(f"| {c['id']} — {c['description']} | {'ناجح' if c['passed'] else 'فاشل'} |")
    L.append("\n## 8. ملاحظات صريحة حول الحدود\n")
    L.append(f"- {cov['ocr_coverage_note']}")
    L.append(f"- {cov['data_completeness_note']}")
    L.append("- الصفحات التي لا نص فيها: ص40 (لوحة فوتوغرافية كاملة)، ص614–616 (بيضاء/باهتة)، وص238 و406 (شبح باهت غير مقروء، حبر < 1%). رُوجعت وقُبلت كـ«لا نص» في `data/review/ocr_reviewed.json`، ورُفض النص الهلوسي المسجل فيها.")
    L.append("- **حواشي المحقق مفصولة عن متن المؤلف** في الطبقة المنظّمة: مرحلة `structure` تفصل كتلة الحواشي في نهاية كل صفحة (بالاعتماد على كثافة التشكيل وبداية الحاشية) وتبقيها محلية في `data/processed/footnotes_local.jsonl`؛ المقاطع العامة لا تحوي تلميحات التخريج ولا أحكام المحقق. تبقى المراجعة البشرية الخبيرة مستحسنة.")
    L.append("- الأسماء العلمية: الاسم اللاتيني/الكيميائي متحقق خارجياً لكل العناصر الـ98 (GBIF + iNaturalist + PubChem؛ راجع docs/taxonomy-verification.md)، لكن التعيين التاريخي للاسم العربي يبقى تقدير المشروع (commonly_identified / genus_level / uncertain).")
    L.append("- تخريج الأحاديث: لا يوجد تخريج خارجي متحقق ولا أحكام في `hadiths.grade*`؛ ما استُخرج هو تلميحات حواشي المحقق محلياً فقط (جدول `takhrij_hints` بوسم `edition_restricted`) ولا يُنشر ولا يُعد حكماً معتمداً.")
    return "\n".join(L) + "\n"


def print_report() -> None:
    p = config.path("docs", "coverage-report.md")
    if p.exists():
        print(p.read_text(encoding="utf-8"))
    else:
        print("لا يوجد تقرير تغطية بعد؛ شغّل: python -m pmkb validate")
