"""Stage 16: build the SQLite database from processed/knowledge outputs and insert indexes."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from . import config
from .normalize import normalize_arabic_search

SCHEMA_PATH = config.path("schemas", "sqlite_schema.sql")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                out.append(json.loads(line))
    return out


def _read_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def build_database(db_path: str = "data/database/pmkb.sqlite", public_only: bool = False) -> dict[str, Any]:
    cfg = config.load_pipeline()
    book_cfg = config.load_book()
    book = book_cfg["book"]
    db_file = Path(db_path)
    if not db_file.is_absolute():
        db_file = config.ROOT / db_file
    db_file.parent.mkdir(parents=True, exist_ok=True)
    if db_file.exists():
        db_file.unlink()
    con = sqlite3.connect(str(db_file))
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    insp = _read_json(config.path("data", "raw", "inspection.json"), {})
    pub_lo, pub_hi = cfg["release"]["public_pages"]
    total = insp.get("page_count", 0)
    structure = _read_json(config.path("data", "processed", "structure.json"), {})
    quality = _read_json(config.path("data", "processed", "page_quality.json"), {"pages": []})
    q_by_page = {p["page_number"]: p for p in quality.get("pages", [])}
    passages = _read_jsonl(config.path("data", "processed", "passages.jsonl"))
    kdir = config.path("data", "knowledge")
    ents_doc = _read_json(kdir / "entities.json", {"entities": []})
    entities = ents_doc.get("entities", [])
    cards_doc = _read_json(kdir / "cards.json", {"cards": []})
    cards = cards_doc.get("cards", [])
    mentions = _read_jsonl(kdir / "mentions.jsonl")
    claims = _read_jsonl(kdir / "claims.jsonl")
    hadiths = _read_jsonl(kdir / "hadiths.jsonl")
    quran = _read_jsonl(kdir / "quran_references.jsonl")
    recipes = _read_jsonl(kdir / "recipes.jsonl")
    relations = _read_jsonl(kdir / "relations.jsonl")
    safety = _read_jsonl(kdir / "safety_notes.jsonl")
    taxver_doc = _read_json(kdir / "taxonomy_verification.json", {"items": []})
    taxver_by_entity = {it["entity_id"]: it for it in taxver_doc.get("items", [])}
    taxonomy = config.load_taxonomy()

    now = _now()
    con.execute("INSERT INTO meta(key,value) VALUES (?,?)", ("built_at", now))
    con.execute("INSERT INTO meta(key,value) VALUES (?,?)", ("project_version", config.VERSION))
    con.execute("INSERT INTO meta(key,value) VALUES (?,?)", ("book_id", book["id"]))
    con.execute("INSERT INTO meta(key,value) VALUES (?,?)", ("public_only", str(public_only).lower()))

    # books & editions
    con.execute(
        "INSERT INTO books(book_id,title_ar,title_en,author_ar,author_en,language,direction,source_pdf_name,source_pdf_sha256,page_count,rights_note,notes) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (book["id"], book["title_ar"], book["title_en"], book["author_ar"], book["author_en"], book["language"],
         book["direction"], insp.get("file_name"), insp.get("sha256"), total,
         "نص المؤلف في الملك العام (توفي 751هـ)؛ مقدمات وحواشي وصور الطبعة الحديثة حقوقها غير محسومة ولا تُنشر افتراضياً (راجع LICENSE-DATA).",
         "الكتاب مستخرج من نسخة PDF مصورة (سكان) عبر OCR محلي؛ كل نصوص المشروع مشتقة آلياً وتحتاج مراجعة بشرية قبل الاعتماد."))
    con.execute(
        "INSERT INTO editions(edition_id,book_id,title,publisher,year_text,pages,format,source_file,sha256,rights_status,note) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (f"{book['id']}-pdf-scan", book["id"], "الطبعة المصورة قيد المعالجة (617 صفحة)", None, None, total,
         "PDF مصور (صفحة/صورة JPEG)", insp.get("file_name"), insp.get("sha256"),
         "edition_rights_unresolved",
         "لم تُنشر ملفات PDF الأصلية ضمن المستودع؛ حقوق الطبعة والتحقيق والصور غير محسومة."))

    # ocr_pages
    for p in range(1, total + 1):
        if public_only and not (pub_lo <= p <= pub_hi):
            continue
        r = _read_json(config.path("data", "raw", "ocr", f"p{p:04d}.json"))
        if not r:
            continue
        con.execute("INSERT OR REPLACE INTO ocr_pages(page_number,engine,model,text_chars,arabic_words,arabic_ratio,elapsed_s,error,created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                    (p, r.get("engine"), r.get("model"), r.get("text_chars"), r.get("arabic_words"),
                     r.get("arabic_ratio"), r.get("elapsed_s"), r.get("error"), r.get("created_at")))
        q = q_by_page.get(p)
        if q:
            con.execute("INSERT OR REPLACE INTO ocr_quality(page_number,heuristic_quality_score,review_priority,flags_json,neighbor_median_chars,repeated_ngram_max,mean_conf,quality_method) VALUES (?,?,?,?,?,?,?,?)",
                        (p, q.get("heuristic_quality_score"), q.get("review_priority"), json.dumps(q.get("flags", []), ensure_ascii=False),
                         q.get("neighbor_median_chars"), q.get("repeated_ngram_max"), q.get("mean_conf"), q.get("quality_method")))

    # pages
    pub_lo, pub_hi = cfg["release"]["public_pages"]
    for pinfo in insp.get("pages", []):
        p = pinfo["page_number"]
        if public_only and not (pub_lo <= p <= pub_hi):
            continue
        q = q_by_page.get(p, {})
        ob = _read_json(config.path("data", "raw", "ocr", f"p{p:04d}.json"), {})
        release = "public" if pub_lo <= p <= pub_hi else "edition_restricted"
        printed = next((x.get("printed_page_number") for x in structure.get("pages", []) if x["page_number"] == p), None)
        con.execute("""INSERT INTO pages(page_number,book_id,printed_page_number,width_pt,height_pt,page_type,text_layer,image_count,needs_ocr,
                       ocr_engine,ocr_model,ocr_chars,arabic_ratio,heuristic_quality_score,review_priority,release_status)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (p, book["id"], printed, pinfo.get("width_pt"), pinfo.get("height_pt"), pinfo.get("page_type"),
                     1 if pinfo.get("text_layer") else 0, pinfo.get("image_count"), 1 if pinfo.get("needs_ocr") else 0,
                     ob.get("engine"), ob.get("model"), ob.get("text_chars"), ob.get("arabic_ratio"),
                     q.get("heuristic_quality_score"), q.get("review_priority"), release))

    # categories
    for c in taxonomy["categories"]:
        con.execute("INSERT INTO categories(category_id,name_ar,name_en,parent_id,entity_types_json,description) VALUES (?,?,?,?,?,?)",
                    (c["id"], c["name_ar"], c.get("name_en"), c.get("parent_id"), json.dumps(c.get("entity_types", []), ensure_ascii=False), c.get("description")))
    # chapters & sections
    kept_chapters = {ch["chapter_id"] for ch in structure.get("chapters", []) if (not public_only) or ch["page_end"] >= pub_lo}
    kept_sections = {s["section_id"] for s in structure.get("sections", []) if (not public_only) or (s["page_end"] >= pub_lo and (not s.get("chapter_id") or s.get("chapter_id") in kept_chapters))}
    for ch in structure.get("chapters", []):
        if ch["chapter_id"] not in kept_chapters:
            continue
        parent_ch = ch.get("parent_chapter_id") if ch.get("parent_chapter_id") in kept_chapters else None
        con.execute("""INSERT INTO chapters(chapter_id,book_id,chapter_number,level,title,title_search,page_start,page_end,parent_chapter_id,heading_match_score,heading_verified,toc_index)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (ch["chapter_id"], book["id"], ch["chapter_number"], ch["level"], ch["title"], ch["title_search"],
                     ch["page_start"], ch["page_end"], parent_ch, ch.get("heading_match_score"),
                     1 if ch.get("heading_verified") else 0, ch.get("toc_index")))
    for s in structure.get("sections", []):
        if s["section_id"] not in kept_sections:
            continue
        parent_sec = s.get("parent_section_id") if s.get("parent_section_id") in kept_sections else None
        ch_id = s.get("chapter_id") if s.get("chapter_id") in kept_chapters else None
        con.execute("""INSERT INTO sections(section_id,book_id,chapter_id,parent_section_id,section_number,level,title,title_search,page_start,page_end,heading_match_score,heading_verified,toc_index)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (s["section_id"], book["id"], ch_id, parent_sec, s["section_number"], s["level"],
                     s["title"], s["title_search"], s["page_start"], s["page_end"], s.get("heading_match_score"),
                     1 if s.get("heading_verified") else 0, s.get("toc_index")))
    # passages
    pub_passages = [p for p in passages if (not public_only or p["release_status"] == "public")]
    for p in pub_passages:
        con.execute("""INSERT INTO passages(passage_id,book_id,page_number,printed_page_number,chapter_id,section_id,order_index,text,text_search,n_chars,n_words,has_tashkeel,release_status)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (p["passage_id"], book["id"], p["page_number"], p.get("printed_page_number"), p.get("chapter_id"), p.get("section_id"),
                     p["order_index"], p["text"], p["text_search"], p["n_chars"], p["n_words"], 1 if p.get("has_tashkeel") else 0, p["release_status"]))
    passage_ids = {p["passage_id"] for p in pub_passages}

    # entities
    def in_scope(rel: str | None) -> bool:
        return (not public_only) or rel == "public"

    kept_entity_ids: set[str] = set()
    for e in entities:
        if public_only and e.get("status") == "lexicon_only":
            continue
        kept_entity_ids.add(e["entity_id"])
        con.execute("""INSERT INTO entities(entity_id,name_ar,entity_type,category_id,scientific_name,scientific_name_status,identification_note,identification_source,
                       mentions,passage_count,page_count,first_page,toc_section_id,has_dedicated_section,status,release_status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (e["entity_id"], e["name_ar"], e["entity_type"], e.get("category_id"), e.get("scientific_name"),
                     e.get("scientific_name_status"), e.get("identification_note"), e.get("identification_source"),
                     e.get("mentions", 0), e.get("passage_count", 0), e.get("page_count", 0), e.get("first_page"),
                     e.get("toc_section_id"), 1 if e.get("has_dedicated_section") else 0, e.get("status"), e.get("release_status", "public")))
        seen_alias_norm: set[str] = set()
        for i, a in enumerate(e.get("aliases", [])):
            an = normalize_arabic_search(a)
            if an in seen_alias_norm:
                continue
            seen_alias_norm.add(an)
            con.execute("INSERT INTO entity_aliases(entity_id,alias,alias_search,is_primary) VALUES (?,?,?,?)",
                        (e["entity_id"], a, an, 1 if i == 0 else 0))
        t = e["entity_type"]
        if t == "plant":
            tv = taxver_by_entity.get(e["entity_id"])
            tv_note = ("ترشيح تعريفي من فريق المشروع (درجة التعريف في scientific_name_status)؛ "
                       + (f"تحقق الاسم اللاتيني خارجياً: {tv['verification_status']} — {tv.get('accepted_name') or ''} (GBIF/iNaturalist). راجع جدول taxonomy_verifications."
                          if tv else "لم يُتحقق من الاسم اللاتيني خارجياً بعد."))
            con.execute("INSERT INTO plants(entity_id,scientific_name,scientific_name_status,identification_note,verification_notes) VALUES (?,?,?,?,?)",
                        (e["entity_id"], e.get("scientific_name"), e.get("scientific_name_status"), e.get("identification_note"),
                         tv_note))
        elif t == "food":
            cat = next((c for c in taxonomy["categories"] if c["id"] == e.get("category_id")), {})
            con.execute("INSERT INTO foods(entity_id,food_group,notes) VALUES (?,?,?)", (e["entity_id"], cat.get("name_ar"), e.get("identification_note")))
        elif t == "beverage":
            con.execute("INSERT INTO beverages(entity_id,notes) VALUES (?,?)", (e["entity_id"], e.get("identification_note")))
        elif t in ("disease", "symptom"):
            con.execute("INSERT INTO diseases(entity_id,category_id,notes) VALUES (?,?,?)", (e["entity_id"], e.get("category_id"), e.get("identification_note")))
        elif t == "method":
            con.execute("INSERT INTO remedies(entity_id,method_category,notes) VALUES (?,?,?)", (e["entity_id"], e.get("category_id"), e.get("identification_note")))

    # external verification of scientific names / chemical identities
    for eid, tv in taxver_by_entity.items():
        if eid not in kept_entity_ids:
            continue
        gbif = tv.get("gbif")
        gbif0 = gbif[0] if isinstance(gbif, list) and gbif else (gbif if isinstance(gbif, dict) else {})
        gbif0 = gbif0 or {}
        inat = tv.get("inat")
        inat_candidates = [x for x in (inat if isinstance(inat, list) else [inat]) if isinstance(x, dict)]
        inat0 = inat_candidates[0] if inat_candidates else {}
        pc = tv.get("pubchem") if isinstance(tv.get("pubchem"), dict) else {}
        src_url = (f"https://www.gbif.org/species/{gbif0.get('usageKey')}" if gbif0.get("usageKey")
                   else (tv.get("sources") and None))
        if pc.get("cid"):
            src_url = f"https://pubchem.ncbi.nlm.nih.gov/compound/{pc.get('cid')}"
        elif inat0.get("source_url") and not gbif0.get("usageKey"):
            src_url = inat0.get("source_url")
        con.execute("""INSERT INTO taxonomy_verifications(entity_id,scientific_name_raw,verification_type,verification_status,accepted_name,canonical_name,
                       rank,kingdom,family,genus,gbif_usage_key,gbif_match_type,gbif_confidence,gbif_taxon_status,inat_taxon_id,inat_name,inat_rank,inat_active,
                       pubchem_cid,molecular_formula,molecular_weight,sources,source_url,verified_at,notes,details_json,release_status)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (eid, tv.get("scientific_name_raw"), tv.get("verification_type"), tv.get("verification_status"),
                     tv.get("accepted_name"), tv.get("canonical_name"), tv.get("rank"), tv.get("kingdom"), tv.get("family"), tv.get("genus"),
                     gbif0.get("usageKey"), gbif0.get("matchType"), gbif0.get("confidence"), gbif0.get("status"),
                     inat0.get("id"), inat0.get("name"), inat0.get("rank"), 1 if inat0.get("is_active") else (0 if inat0 else None),
                     pc.get("cid"), pc.get("molecular_formula"), str(pc.get("molecular_weight")) if pc.get("molecular_weight") is not None else None,
                     " | ".join(tv.get("sources") or []), src_url, tv.get("verified_at"), tv.get("notes"),
                     json.dumps(tv.get("results") or [], ensure_ascii=False), tv.get("release_status", "public")))

    # mentions (only in-scope passages/entities)
    ent_ids = kept_entity_ids
    for m in mentions:
        if m["passage_id"] not in passage_ids or m["entity_id"] not in ent_ids:
            continue
        con.execute("INSERT INTO entity_mentions(entity_id,passage_id,page_number,alias_matched,match_method,confidence) VALUES (?,?,?,?,?,?)",
                    (m["entity_id"], m["passage_id"], m["page_number"], m.get("alias_matched"), m.get("match_method"), m.get("confidence")))
    if public_only:
        # Public-scope counters only: mentions/pages outside pp. 11-598 are never reflected here.
        con.execute("""UPDATE entities SET
            mentions = COALESCE((SELECT COUNT(*) FROM entity_mentions m WHERE m.entity_id = entities.entity_id), 0),
            passage_count = COALESCE((SELECT COUNT(DISTINCT m.passage_id) FROM entity_mentions m WHERE m.entity_id = entities.entity_id), 0),
            page_count = COALESCE((SELECT COUNT(DISTINCT m.page_number) FROM entity_mentions m WHERE m.entity_id = entities.entity_id), 0),
            first_page = (SELECT MIN(m.page_number) FROM entity_mentions m WHERE m.entity_id = entities.entity_id)""")

    # claims
    for c in claims:
        if c["passage_id"] not in passage_ids:
            continue
        con.execute("""INSERT INTO claims(claim_id,book_id,passage_id,page_number,section_id,chapter_id,claim_type,claim_text,attributed_to,source_document,source_page,source_passage_id,
                       historical_context,historical_context_type,modern_evidence_status,medical_safety_notes,verification_status,classification_method,classification_confidence,review_flags_json,release_status)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (c["claim_id"], book["id"], c["passage_id"], c["page_number"], c.get("section_id"), c.get("chapter_id"), c["claim_type"],
                     c["claim_text"], c.get("attributed_to"), c.get("source_document"), c.get("source_page"), c.get("source_passage_id"),
                     c.get("historical_context"), c.get("historical_context_type"), c.get("modern_evidence_status", "not_reviewed"),
                     c.get("medical_safety_notes"), c.get("verification_status"), c.get("classification_method"),
                     c.get("classification_confidence"), json.dumps(c.get("review_flags", []), ensure_ascii=False), c.get("release_status", "public")))
        for eid in c.get("entity_ids") or []:
            if eid in ent_ids:
                con.execute("INSERT OR IGNORE INTO claim_entities(claim_id,entity_id) VALUES (?,?)", (c["claim_id"], eid))

    # hadiths
    kept_hadith_ids: set[str] = set()
    for h in hadiths:
        if h["passage_id"] not in passage_ids:
            continue
        kept_hadith_ids.add(h["hadith_id"])
        con.execute("""INSERT INTO hadiths(hadith_id,book_id,passage_id,page_number,section_id,hadith_text,matn,narrator,source_reference_raw,source_book_guess,isnad_or_context_raw,
                       footnote_marker,external_source_id,external_hadith_number,external_url,grade,grade_by,grade_source,verification_status,takhrij_status,verification_notes,
                       classification_method,review_flags_json,release_status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (h["hadith_id"], book["id"], h["passage_id"], h["page_number"], h.get("section_id"), h["hadith_text"], h.get("matn"),
                     h.get("narrator"), h.get("source_reference_raw"), h.get("source_book_guess"), h.get("isnad_or_context_raw"),
                     h.get("footnote_marker"), None, None, None, None, None, None, h.get("verification_status"), h.get("takhrij_status"),
                     h.get("verification_notes"), h.get("classification_method"), json.dumps(h.get("review_flags", []), ensure_ascii=False), h.get("release_status", "public")))
    # edition-footnote takhrij hints — LOCAL ONLY (edition rights unresolved; not independent verification)
    if not public_only:
        for tkh in _read_jsonl(kdir / "takhrij_hints_local.jsonl"):
            hid = tkh.get("hadith_id") if tkh.get("hadith_id") in kept_hadith_ids else None
            con.execute("""INSERT INTO takhrij_hints(hint_id,hadith_id,page_number,footnote_marker,hint_text,grade_hint,books_json,numbers_json,
                           hadith_match,source,confidence,verification_status,release_status,note) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (tkh["hint_id"], hid, tkh.get("page_number"), tkh.get("footnote_marker"), tkh.get("hint_text"),
                         tkh.get("grade_hint"), json.dumps(tkh.get("books_mentioned") or [], ensure_ascii=False),
                         json.dumps(tkh.get("numbers_mentioned") or [], ensure_ascii=False), tkh.get("hadith_match") or ("linked" if hid else "unmatched"),
                         tkh.get("source") or "edition_footnote_ocr", tkh.get("confidence"),
                         tkh.get("verification_status") or "editor_footnote_extracted_not_independently_verified",
                         "edition_restricted", tkh.get("note")))

    # quran
    for q in quran:
        if q["passage_id"] not in passage_ids:
            continue
        con.execute("""INSERT INTO quran_references(quran_ref_id,book_id,passage_id,page_number,verse_text,reference_raw,surah_name,surah_number,ayah,verification_status,classification_method,release_status)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (q["quran_ref_id"], book["id"], q["passage_id"], q["page_number"], q.get("verse_text"), q.get("reference_raw"),
                     q.get("surah_name"), q.get("surah_number"), q.get("ayah"), q.get("verification_status"), q.get("classification_method"), q.get("release_status", "public")))

    # recipes
    for r in recipes:
        if r["passage_id"] not in passage_ids:
            continue
        con.execute("""INSERT INTO recipes(recipe_id,book_id,passage_id,page_number,section_id,title,kind,form,text,quantities_json,actions_json,method_note,review_flag,verification_status,release_status)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (r["recipe_id"], book["id"], r["passage_id"], r["page_number"], r.get("section_id"), r.get("title"), r.get("kind"),
                     r.get("form"), r.get("text"), json.dumps(r.get("quantities", []), ensure_ascii=False), json.dumps(r.get("actions", []), ensure_ascii=False),
                     r.get("method_note"), r.get("review_flag"), r.get("verification_status"), r.get("release_status", "public")))
        for eid in r.get("ingredient_entity_ids") or []:
            if eid in ent_ids:
                con.execute("INSERT OR IGNORE INTO recipe_ingredients(recipe_id,entity_id,role) VALUES (?,?,?)", (r["recipe_id"], eid, "mentioned_in_text"))

    # external sources
    sources_cfg = config.load_sources()
    for s in sources_cfg.get("sources", []):
        con.execute("INSERT INTO external_sources(source_id,title,author,source_type,url,accessed_date,license,trust_note,verification_status) VALUES (?,?,?,?,?,?,?,?,?)",
                    (s["id"], s.get("title"), s.get("author"), s.get("type"), s.get("url"), s.get("accessed"), s.get("license"), s.get("note"), s.get("verification_status", "documented")))

    # citations (explicit source references inside the text)
    cit_n = 0
    for h in hadiths:
        if h["passage_id"] not in passage_ids or not h.get("source_reference_raw"):
            continue
        cit_n += 1
        con.execute("INSERT INTO citations(citation_id,book_id,passage_id,page_number,target_type,target_id,citation_text,reference_raw,release_status) VALUES (?,?,?,?,?,?,?,?,?)",
                    (f"cit-{cit_n:05d}", book["id"], h["passage_id"], h["page_number"], "hadith", h["hadith_id"],
                     h["source_reference_raw"], h["source_reference_raw"], h.get("release_status", "public")))
    for q in quran:
        if q["passage_id"] not in passage_ids or not q.get("reference_raw"):
            continue
        cit_n += 1
        con.execute("INSERT INTO citations(citation_id,book_id,passage_id,page_number,target_type,target_id,citation_text,reference_raw,release_status) VALUES (?,?,?,?,?,?,?,?,?)",
                    (f"cit-{cit_n:05d}", book["id"], q["passage_id"], q["page_number"], "quran", q["quran_ref_id"],
                     f"[{q['reference_raw']}]", q["reference_raw"], q.get("release_status", "public")))

    # images
    manifest = _read_json(config.path("data", "images", "manifest.json"), {"images": []})
    img_ids = set()
    for im in manifest.get("images", []):
        if public_only and im.get("publication_status") != "publishable":
            continue
        if im.get("entity_id") and im["entity_id"] not in ent_ids:
            continue
        con.execute("""INSERT INTO images(image_id,source_type,entity_id,file_path,width,height,page_number,bbox_json,crop_method,source_url,source_page_url,author,license,license_url,
                       attribution_text,retrieved_at,scientific_name,identification_status,verification_notes,review_status,publication_status,confidence)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (im["image_id"], im.get("source_type"), im.get("entity_id"), im.get("file_path"), im.get("width"), im.get("height"),
                     im.get("page_number"), json.dumps(im.get("bbox"), ensure_ascii=False) if im.get("bbox") else None, im.get("crop_method"),
                     im.get("source_url"), im.get("source_page_url"), im.get("author"), im.get("license"), im.get("license_url"),
                     im.get("attribution_text"), im.get("retrieved_at"), im.get("scientific_name"), im.get("identification_status"),
                     im.get("verification_notes"), im.get("review_status"), im.get("publication_status"), im.get("confidence")))
        if im.get("entity_id"):
            con.execute("INSERT OR IGNORE INTO entity_images(entity_id,image_id,role,confidence) VALUES (?,?,?,?)",
                        (im["entity_id"], im["image_id"], im.get("role", "illustration"), im.get("confidence")))
        img_ids.add(im["image_id"])

    # relations
    for r in relations:
        if r["src_entity_id"] not in ent_ids:
            continue
        if r["dst_entity_id"] not in ent_ids:
            continue
        if r.get("evidence_passage_id") not in passage_ids:
            continue
        con.execute("INSERT INTO relations(relation_id,src_entity_id,dst_entity_id,relation_type,weight,evidence_passage_id,evidence_page,method,confidence,note) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (r["relation_id"], r["src_entity_id"], r["dst_entity_id"], r["relation_type"], r.get("weight"),
                     r.get("evidence_passage_id"), r.get("evidence_page"), r.get("method"), r.get("confidence"), r.get("note")))

    # safety notes
    note_n = 0
    for s in safety:
        if s["passage_id"] not in passage_ids:
            continue
        note_n += 1
        con.execute("INSERT INTO safety_notes(note_id,book_id,passage_id,page_number,entity_id,note_text,note_source,note_type,modern_evidence_status,release_status) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (f"sft-b-{note_n:05d}", book["id"], s["passage_id"], s["page_number"], (s.get("entity_ids") or [None])[0],
                     s["note_text"], s.get("note_source"), s.get("note_type"), s.get("modern_evidence_status", "not_reviewed"), s.get("release_status", "public")))
    for c in cards:
        for mn in c.get("modern_safety_notes") or []:
            note_n += 1
            con.execute("INSERT INTO safety_notes(note_id,book_id,passage_id,page_number,entity_id,note_text,note_source,note_type,modern_evidence_status,release_status) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (f"sft-m-{note_n:05d}", book["id"], None, None, c["entity_id"], mn["text"], "project_curation",
                         "modern_safety_flag", mn.get("modern_evidence_status", "not_reviewed"), "public"))

    # knowledge cards
    for c in cards:
        if public_only and c["release_status"] != "public":
            continue
        con.execute("""INSERT INTO knowledge_cards(card_id,entity_id,title,category_id,category_name_ar,summary_ar,summary_method,scientific_name,scientific_name_status,mentions,
                       passage_count,page_count,card_confidence,verification_status,modern_evidence_status,review_flags_json,benefits_json,release_status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (c["card_id"], c["entity_id"], c["title"], c.get("category_id"), c.get("category_name_ar"), c.get("summary_ar"),
                     c.get("summary_method"), c.get("scientific_name"), c.get("scientific_name_status"), c.get("mentions"),
                     c.get("passage_count"), c.get("page_count"), c.get("card_confidence"), c.get("verification_status"),
                     c.get("modern_evidence_status"), json.dumps(c.get("review_flags", []), ensure_ascii=False),
                     json.dumps(c.get("benefits_in_book", []), ensure_ascii=False), c.get("release_status", "public")))
        for pid in c.get("summary_source_passage_ids", []):
            if pid in passage_ids:
                con.execute("INSERT OR IGNORE INTO card_passages(card_id,passage_id,role) VALUES (?,?,?)", (c["card_id"], pid, "summary_source"))
        for pid in c.get("source_passage_ids", []):
            if pid in passage_ids:
                con.execute("INSERT OR IGNORE INTO card_passages(card_id,passage_id,role) VALUES (?,?,?)", (c["card_id"], pid, "related_passage"))

    # quality reviews
    rv: list[tuple] = []
    for p in range(1, total + 1):
        q = q_by_page.get(p)
        if q and q.get("review_priority") in ("high", "medium"):
            rv.append(("page", str(p), p, "ocr_quality", "high" if q["review_priority"] == "high" else "medium",
                       "flags=" + ",".join(q.get("flags", [])) + f"; heuristic_score={q.get('heuristic_quality_score')}"))
    hq = _read_json(config.path("data", "review", "heading_verification.json"), {"items": []})
    for it in hq.get("items", []):
        rv.append(("heading", str(it["id"]), it.get("page"), "heading_not_matched_in_ocr", "low",
                   f"title={it['title']} score={it['heading_match_score']}"))
    for h in hadiths:
        rv.append(("hadith", h["hadith_id"], h["page_number"], "takhrij_pending", "medium",
                   "الحديث مستخرج آلياً ولم يُخرَّج خارجياً؛ الحكم والدرجة فارغان."))
    for c in claims:
        if c.get("classification_confidence", 1) < 0.6:
            rv.append(("claim", c["claim_id"], c["page_number"], "claim_type_low_confidence", "low",
                       "flags=" + ",".join(c.get("review_flags", []))))
    for r in recipes:
        if r.get("review_flag") == "rule_based_recipe_candidate":
            rv.append(("recipe", r["recipe_id"], r["page_number"], "recipe_candidate_needs_review", "medium", r.get("method_note", "")))
    rev_id = 0
    for ttype, tid, page, issue, sev, desc in rv:
        if public_only and ttype == "page" and page and not (pub_lo <= page <= pub_hi):
            continue
        rev_id += 1
        con.execute("INSERT INTO quality_reviews(review_id,target_type,target_id,page_number,issue_type,severity,description,status,created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                    (f"qrv-{rev_id:05d}", ttype, tid, page, issue, sev, desc, "open", now))

    # search docs + FTS
    def add_doc(kind: str, ref_id: str, title: str, body: str, norm_text: str, release: str) -> None:
        con.execute("INSERT INTO search_docs(kind,ref_id,title,body,body_norm,release_status) VALUES (?,?,?,?,?,?)",
                    (kind, ref_id, title or "", body or "", norm_text or "", release))

    for p in pub_passages:
        add_doc("passage", p["passage_id"], "", p["text"], p["text_search"], p["release_status"])
    cat_by_id = {c["id"]: c for c in taxonomy["categories"]}
    card_by_entity = {c["entity_id"]: c for c in cards}
    for e in entities:
        if public_only and e.get("status") == "lexicon_only":
            continue
        c = card_by_entity.get(e["entity_id"], {})
        body = " | ".join(x for x in [", ".join(e.get("aliases", [])), e.get("scientific_name") or "", c.get("summary_ar") or ""] if x)
        add_doc("entity", e["entity_id"], e["name_ar"], body, normalize_arabic_search(e["name_ar"] + " " + body), e.get("release_status", "public"))
    for c in cards:
        if public_only and c["release_status"] != "public":
            continue
        body = " ".join([c.get("summary_ar") or "", " ".join(a.get("text", "") for a in c.get("what_the_book_says", [])[:3])])
        add_doc("card", c["card_id"], c["title"], body, normalize_arabic_search(c["title"] + " " + body), c["release_status"])
    for h in hadiths:
        if h["passage_id"] not in passage_ids:
            continue
        add_doc("hadith", h["hadith_id"], "حديث نبوي منقول", h["hadith_text"],
                normalize_arabic_search(h["hadith_text"]), h.get("release_status", "public"))
    con.execute("INSERT INTO search_fts(rowid,title,body_norm) SELECT doc_id,title,body_norm FROM search_docs")
    con.commit()

    # indexes
    idx = [
        "CREATE INDEX IF NOT EXISTS idx_passages_page ON passages(page_number)",
        "CREATE INDEX IF NOT EXISTS idx_passages_section ON passages(section_id)",
        "CREATE INDEX IF NOT EXISTS idx_passages_chapter ON passages(chapter_id)",
        "CREATE INDEX IF NOT EXISTS idx_mentions_entity ON entity_mentions(entity_id)",
        "CREATE INDEX IF NOT EXISTS idx_mentions_passage ON entity_mentions(passage_id)",
        "CREATE INDEX IF NOT EXISTS idx_claims_page ON claims(page_number)",
        "CREATE INDEX IF NOT EXISTS idx_claims_passage ON claims(passage_id)",
        "CREATE INDEX IF NOT EXISTS idx_claims_type ON claims(claim_type)",
        "CREATE INDEX IF NOT EXISTS idx_hadiths_page ON hadiths(page_number)",
        "CREATE INDEX IF NOT EXISTS idx_quran_page ON quran_references(page_number)",
        "CREATE INDEX IF NOT EXISTS idx_relations_src ON relations(src_entity_id)",
        "CREATE INDEX IF NOT EXISTS idx_relations_dst ON relations(dst_entity_id)",
        "CREATE INDEX IF NOT EXISTS idx_aliases_entity ON entity_aliases(entity_id)",
        "CREATE INDEX IF NOT EXISTS idx_search_docs_kind ON search_docs(kind, ref_id)",
        "CREATE INDEX IF NOT EXISTS idx_search_docs_release ON search_docs(release_status)",
        "CREATE INDEX IF NOT EXISTS idx_reviews_status ON quality_reviews(status, severity)",
        "CREATE INDEX IF NOT EXISTS idx_entities_type ON entities(entity_type)",
        "CREATE INDEX IF NOT EXISTS idx_entities_category ON entities(category_id)",
        "CREATE INDEX IF NOT EXISTS idx_taxver_status ON taxonomy_verifications(verification_status)",
        "CREATE INDEX IF NOT EXISTS idx_images_entity ON images(entity_id)",
        "CREATE INDEX IF NOT EXISTS idx_takhrij_hadith ON takhrij_hints(hadith_id)",
        "CREATE INDEX IF NOT EXISTS idx_takhrij_release ON takhrij_hints(release_status)",
    ]
    for stmt in idx:
        con.execute(stmt)
    con.execute("PRAGMA optimize")
    con.commit()

    counts: dict[str, int] = {}
    for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
        counts[t] = con.execute(f"SELECT COUNT(*) FROM \"{t}\"").fetchone()[0]
    con.execute("INSERT OR REPLACE INTO meta(key,value) VALUES ('table_counts', ?)", (json.dumps(counts, ensure_ascii=False),))
    con.commit()
    con.close()
    return {"db_path": config.rel_to_root(db_file), "size_mb": round(db_file.stat().st_size / 1e6, 2), "table_counts": counts}
