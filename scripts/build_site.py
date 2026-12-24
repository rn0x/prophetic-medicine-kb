#!/usr/bin/env python3
"""Build the interactive static showcase page data for `site/` from the PUBLIC export only.

Reads only data/exports/public (policy-filtered, public pages 11-598, publishable images) and writes:
  site/assets/data.js       compact embedded dataset (window.PMKB_DATA)
  site/assets/img/*.jpg     downscaled copies of publishable external images (max 760px)
  site/data/{manifest.json,schema.sql,coverage.json}
  site/manifest.json        build manifest (counts, sizes)
The hand-written UI lives in site/index.html, site/assets/style.css and site/assets/app.js.

Usage: python scripts/build_site.py
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pmkb import config  # noqa: E402

PUB = ROOT / "data" / "exports" / "public"
OUT = ROOT / "site"
IMG_OUT = OUT / "assets" / "img"

TYPE_META: dict[str, dict[str, str]] = {
    "plant": {"ar": "نبات", "plural": "نباتات", "emoji": "🌿", "tone": "emerald"},
    "food": {"ar": "غذاء", "plural": "أغذية", "emoji": "🍯", "tone": "amber"},
    "disease": {"ar": "مرض", "plural": "أمراض", "emoji": "🩺", "tone": "rose"},
    "symptom": {"ar": "عَرَض", "plural": "أعراض", "emoji": "🌡️", "tone": "rose"},
    "body_part": {"ar": "عضو", "plural": "أعضاء الجسم", "emoji": "🫀", "tone": "violet"},
    "method": {"ar": "طريقة علاج", "plural": "طرق العلاج", "emoji": "🩹", "tone": "sky"},
    "mineral": {"ar": "معدن", "plural": "معادن", "emoji": "💎", "tone": "slate"},
    "animal": {"ar": "حيوان", "plural": "حيوانات", "emoji": "🐝", "tone": "lime"},
    "oil": {"ar": "زيت", "plural": "زيوت", "emoji": "🫒", "tone": "yellow"},
    "substance": {"ar": "مادة", "plural": "مواد", "emoji": "🧪", "tone": "teal"},
    "beverage": {"ar": "شراب", "plural": "أشربة ومياه", "emoji": "💧", "tone": "blue"},
    "person": {"ar": "عَلَم", "plural": "أعلام وأطباء", "emoji": "📜", "tone": "orange"},
    "book": {"ar": "كتاب", "plural": "كتب ومصادر", "emoji": "📚", "tone": "brown"},
}
SCI_STATUS: dict[str, str] = {
    "commonly_identified": "تعريف شائع معروف",
    "genus_level": "تعيين على مستوى الجنس",
    "uncertain": "تعيين غير مؤكد (يحتاج مراجعة)",
}
TAX_STATUS: dict[str, str] = {
    "verified_accepted": "اسم مقبول متحقق",
    "verified_genus": "جنس متحقق",
    "verified_synonym": "مرادف باسم مقبول",
    "verified_name_in_use": "مستخدم وفعّال (مع تحفظ GBIF)",
    "verified_multi_candidate": "مرشحان متحققان",
    "verified_chemical_identity": "هوية كيميائية متحققة",
    "verified_inat_only": "موجود في iNaturalist فقط",
    "partially_verified": "تحقق جزئي",
    "needs_review": "يحتاج مراجعة",
    "not_found": "غير موجود",
}
CLAIM_TYPES: dict[str, str] = {
    "author_statement": "كلام ابن القيم",
    "quoted_other": "نقل عن الغير",
    "hadith": "حديث نبوي",
    "quran_verse": "آية قرآنية",
    "transmitted_experience": "تجربة منقولة",
    "author_inference": "استنتاج المؤلف",
}
RECIPE_KINDS: dict[str, str] = {
    "ingredient_formula_candidate": "وصفة/تركيب مرشح",
    "prophetic_written_ruqyah_formula": "رقية مكتوبة منقولة",
}


def jl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_file(p: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    jd = PUB / "jsonl"
    entities = jl(jd / "entities.jsonl")
    cards = jl(jd / "knowledge_cards.jsonl")
    passages = jl(jd / "passages.jsonl")
    card_passages = jl(jd / "card_passages.jsonl")
    mentions = jl(jd / "entity_mentions.jsonl")
    claims = jl(jd / "claims.jsonl")
    claim_entities = jl(jd / "claim_entities.jsonl")
    hadiths = jl(jd / "hadiths.jsonl")
    quran = jl(jd / "quran_references.jsonl")
    recipes = jl(jd / "recipes.jsonl")
    recipe_ingredients = jl(jd / "recipe_ingredients.jsonl")
    safety = jl(jd / "safety_notes.jsonl")
    relations = jl(jd / "relations.jsonl")
    images = jl(jd / "images.jsonl")
    entity_images = jl(jd / "entity_images.jsonl")
    chapters_all = jl(jd / "chapters.jsonl")
    sections_all = jl(jd / "sections.jsonl")
    categories = jl(jd / "categories.jsonl")
    tax_all = jl(jd / "taxonomy_verifications.jsonl")
    aliases = jl(jd / "entity_aliases.jsonl")

    # ---------- index passages ----------
    passages.sort(key=lambda p: (p["page_number"], p.get("order_index") or 0, p["passage_id"]))
    pid_to_idx = {p["passage_id"]: i for i, p in enumerate(passages)}

    # ---------- entities (exclude editorial TOC heading extras from the browsable set) ----------
    toc_entities = [e for e in entities if e["entity_id"].startswith("toc_")]
    real_entities = [e for e in entities if not e["entity_id"].startswith("toc_")]
    if toc_entities:
        # keep only real card entities; none of toc_* is linked to a card
        cards = [c for c in cards if c["entity_id"] in {e["entity_id"] for e in real_entities}]
    eid_to_idx = {e["entity_id"]: i for i, e in enumerate(real_entities)}
    cat_by_id = {c["category_id"]: c for c in categories}

    # passages per entity
    mentions_by_entity: dict[str, list[list[Any]]] = defaultdict(list)
    for m in mentions:
        eid = m["entity_id"]
        if eid in eid_to_idx and m["passage_id"] in pid_to_idx:
            mentions_by_entity[eid].append([pid_to_idx[m["passage_id"]], m["page_number"], m.get("alias_matched") or ""])
    for eid in mentions_by_entity:
        mentions_by_entity[eid].sort(key=lambda x: (x[1], passages[x[0]]["order_index"] if passages[x[0]].get("order_index") else 0))

    # cards
    card_by_eid = {c["entity_id"]: c for c in cards}
    card_idx_by_id = {c["card_id"]: i for i, c in enumerate(cards)}
    cp_by_card: dict[str, dict[str, list[int]]] = defaultdict(lambda: {"summary_source": [], "related_passage": []})
    for cp in card_passages:
        if cp["card_id"] in card_idx_by_id and cp["passage_id"] in pid_to_idx:
            pid_i = pid_to_idx[cp["passage_id"]]
            arr = cp_by_card[cp["card_id"]].setdefault(cp.get("role") or "related_passage", [])
            if pid_i not in arr:
                arr.append(pid_i)

    # chapters & sections (public page range only; + actual passages linked)
    ch_ids = {c["chapter_id"] for c in chapters_all}
    kept_sections = [s for s in sections_all if s.get("chapter_id") in ch_ids]
    sec_by_id = {s["section_id"]: s for s in kept_sections}
    covered_secs = {p.get("section_id") for p in passages if p.get("section_id")}
    sec_ids_kept = set(sec_by_id) | covered_secs
    chapters = []
    ch_index = {}
    for c in chapters_all:
        ch_index[c["chapter_id"]] = len(chapters)
        chapters.append({
            "id": c["chapter_id"], "title": c["title"], "num": c.get("chapter_number"), "level": c.get("level") or 1,
            "start": c.get("page_start"), "end": c.get("page_end"), "parent": c.get("parent_chapter_id"),
            "verified": bool(c.get("heading_verified")), "sections": [],
        })
    for s in kept_sections:
        if s.get("chapter_id") not in ch_index:
            continue
        chapters[ch_index[s["chapter_id"]]]["sections"].append({
            "id": s["section_id"], "title": s["title"], "level": s.get("level") or 3,
            "start": s.get("page_start"), "end": s.get("page_end"), "verified": bool(s.get("heading_verified")),
        })
    for ch in chapters:
        ch["passages"] = sum(1 for p in passages if p.get("chapter_id") == ch["id"])
        ch["sections"].sort(key=lambda s: (s.get("level") or 9, s.get("start") or 9999, s["id"]))

    # taxonomy verification
    tax_by_eid = {t["entity_id"]: t for t in tax_all}

    # images: public publishable external images mapped to entities
    image_by_id = {im["image_id"]: im for im in images}
    eid_img: dict[str, dict[str, Any]] = {}
    for ei in entity_images:
        eid = ei["entity_id"]
        if eid not in eid_to_idx or eid in eid_img:
            continue
        im = image_by_id.get(ei["image_id"])
        if im and im.get("publication_status") == "publishable":
            eid_img[eid] = im
    IMG_OUT.mkdir(parents=True, exist_ok=True)
    for old in IMG_OUT.glob("*.jpg"):
        old.unlink()
    copied_images = 0
    img_items: dict[str, dict[str, Any]] = {}
    for eid, im in eid_img.items():
        src = ROOT / (im.get("file_path") or "")
        if not src.exists():
            continue
        try:
            pil = Image.open(src)
            pil.seek(0)
            pil = pil.convert("RGB")
            pil.thumbnail((760, 760), Image.LANCZOS)
            dst = IMG_OUT / f"{eid}.jpg"
            pil.save(dst, "JPEG", quality=82, optimize=True)
            copied_images += 1
            img_items[eid] = {
                "file": f"assets/img/{eid}.jpg", "w": pil.width, "h": pil.height,
                "author": (im.get("author") or "—")[:160],
                "license": im.get("license") or "—", "licenseUrl": im.get("license_url") or "",
                "pageUrl": im.get("source_page_url") or "", "sourceUrl": im.get("source_url") or "",
                "sourceType": im.get("source_type") or "", "credit": (im.get("attribution_text") or "")[:400],
                "ident": im.get("identification_status") or "",
            }
        except Exception as e:  # noqa: BLE001
            print(f"[warn] image {eid}: {e}", file=sys.stderr)
    print(f"images copied: {copied_images}")

    # relations aggregated by unordered pair
    rel_by_pair: dict[tuple[str, str], dict[str, Any]] = {}
    for r in relations:
        a, b = r["src_entity_id"], r["dst_entity_id"]
        if a not in eid_to_idx or b not in eid_to_idx or a == b:
            continue
        key = tuple(sorted((a, b)))
        ent = rel_by_pair.setdefault(key, {"weight": 0, "count": 0, "page": r.get("evidence_page"), "pidx": None, "type": r.get("relation_type") or "co_mentioned"})
        ent["weight"] += int(r.get("weight") or 0)
        ent["count"] += 1
        pi = pid_to_idx.get(r.get("evidence_passage_id"))
        if pi is not None and (ent["pidx"] is None or passages[pi]["page_number"] < (passages[ent["pidx"]]["page_number"])):
            ent["pidx"] = pi
            ent["page"] = r.get("evidence_page")
    edges = []
    related_by_eid: dict[str, list[list[Any]]] = defaultdict(list)
    for (a, b), v in sorted(rel_by_pair.items(), key=lambda kv: -kv[1]["weight"]):
        ia, ib = eid_to_idx[a], eid_to_idx[b]
        edges.append([ia, ib, v["weight"], v["count"], v["page"], v["pidx"] if v["pidx"] is not None else -1])
        related_by_eid[a].append([b, v["weight"], v["count"]])
        related_by_eid[b].append([a, v["weight"], v["count"]])

    # safety notes by entity
    safety_by_eid: dict[str, list[int]] = defaultdict(list)
    for i, s in enumerate(safety):
        if s.get("entity_id") in eid_to_idx:
            safety_by_eid[s["entity_id"]].append(i)

    # claim_entities
    ce_by_claim: dict[str, list[int]] = defaultdict(list)
    for ce in claim_entities:
        eid = ce["entity_id"]
        if eid in eid_to_idx:
            ce_by_claim[ce["claim_id"]].append(eid_to_idx[eid])
    claim_by_pidx: dict[int, list[int]] = defaultdict(list)
    claims_sorted = sorted(claims, key=lambda c: (c.get("page_number") or 0, c["claim_id"]))
    claim_compact = []
    for ci, c in enumerate(claims_sorted):
        pi = pid_to_idx.get(c["passage_id"])
        claim_by_pidx[pi].append(ci) if pi is not None else None
        item: dict[str, Any] = {
            "p": pi if pi is not None else -1, "pg": c.get("page_number"), "t": c.get("claim_type"),
            "x": c.get("claim_text") or "", "a": c.get("attributed_to") or "", "ctx": c.get("historical_context") or "",
            "s": c.get("medical_safety_notes") or "", "cf": round(c.get("classification_confidence") or 1.0, 2),
        }
        ce = ce_by_claim.get(c["claim_id"])
        if ce:
            item["e"] = sorted(set(ce))
        fl = c.get("review_flags_json")
        if fl and fl not in ("[]", "null"):
            try:
                f = json.loads(fl)
                if f:
                    item["f"] = f
            except Exception:  # noqa: BLE001
                pass
        claim_compact.append(item)

    # entity cards summary
    def tax_obj(t: dict[str, Any]) -> dict[str, Any]:
        inat = None
        if t.get("inat_taxon_id"):
            inat = {"id": t.get("inat_taxon_id"), "name": t.get("inat_name"), "rank": t.get("inat_rank"),
                    "active": bool(t.get("inat_active")), "url": f"https://www.inaturalist.org/taxa/{t.get('inat_taxon_id')}"}
        pubchem = None
        if t.get("pubchem_cid"):
            pubchem = {"cid": t.get("pubchem_cid"), "formula": t.get("molecular_formula"), "mw": t.get("molecular_weight"),
                       "url": f"https://pubchem.ncbi.nlm.nih.gov/compound/{t.get('pubchem_cid')}"}
        gbif = None
        if t.get("gbif_usage_key"):
            gbif = {"key": t.get("gbif_usage_key"), "match": t.get("gbif_match_type"), "status": t.get("gbif_taxon_status"),
                    "confidence": t.get("gbif_confidence"), "url": f"https://www.gbif.org/species/{t.get('gbif_usage_key')}"}
        return {
            "status": t.get("verification_status"), "label": TAX_STATUS.get(t.get("verification_status") or "", t.get("verification_status")),
            "type": t.get("verification_type"), "accepted": t.get("accepted_name"), "canonical": t.get("canonical_name"),
            "rank": t.get("rank"), "family": t.get("family"), "kingdom": t.get("kingdom"),
            "gbif": gbif, "inat": inat, "pubchem": pubchem, "sources": t.get("sources"),
            "url": t.get("source_url"), "notes": t.get("notes") or "", "at": t.get("verified_at"),
        }

    ent_out: list[dict[str, Any]] = []
    type_counts = Counter()
    for e in real_entities:
        eid = e["entity_id"]
        type_counts[e["entity_type"]] += 1
        card = card_by_eid.get(eid)
        al = [a["alias"] for a in aliases if a["entity_id"] == eid and a.get("alias") != e["name_ar"]]
        # de-dup preserving order
        seen = set()
        al = [x for x in al if not (x in seen or seen.add(x))]
        rels = related_by_eid.get(eid, [])[:10]
        t = tax_by_eid.get(eid)
        cat = cat_by_id.get(e.get("category_id") or "", {})
        item = {
            "id": eid, "name": e["name_ar"], "type": e["entity_type"],
            "typeLabel": TYPE_META.get(e["entity_type"], {}).get("ar", e["entity_type"]),
            "cat": e.get("category_id") or "", "catName": cat.get("name_ar") or (card or {}).get("category_name_ar") or "",
            "sci": e.get("scientific_name") or "", "sciStatus": e.get("scientific_name_status") or "",
            "sciStatusLabel": SCI_STATUS.get(e.get("scientific_name_status") or "", ""),
            "identNote": e.get("identification_note") or "",
            "mentions": e.get("mentions") or 0, "pages": e.get("page_count") or 0, "pCount": e.get("passage_count") or 0,
            "firstPage": e.get("first_page"), "aliases": al, "hasSection": bool(e.get("has_dedicated_section")),
            "cardId": card["card_id"] if card else "", "summary": (card or {}).get("summary_ar") or "",
            "cardConfidence": (card or {}).get("card_confidence"),
            "tax": tax_obj(t) if t else None,
            "img": img_items.get(eid),
            "safety": safety_by_eid.get(eid, []),
            "related": rels,
        }
        ent_out.append(item)

    cards_out: list[dict[str, Any]] = []
    card_cat_counts = Counter()
    for c in cards:
        eid = c["entity_id"]
        if eid not in eid_to_idx:
            continue
        cp = cp_by_card.get(c["card_id"], {})
        item = {
            "id": c["card_id"], "eid": eid, "eidx": eid_to_idx[eid], "title": c["title"],
            "cat": c.get("category_id") or "", "catName": c.get("category_name_ar") or "",
            "summary": c.get("summary_ar") or "", "conf": c.get("card_confidence"),
            "sci": c.get("scientific_name") or "", "status": c.get("verification_status") or "",
            "flags": [], "src": cp.get("summary_source", [])[:4], "rel": cp.get("related_passage", [])[:8],
        }
        try:
            fl = json.loads(c.get("review_flags_json") or "[]")
            if fl:
                item["flags"] = fl
        except Exception:  # noqa: BLE001
            pass
        card_cat_counts[c.get("category_name_ar") or "غير مصنف"] += 1
        cards_out.append(item)

    pass_out = [
        {"id": p["passage_id"], "pg": p["page_number"], "ch": p.get("chapter_id") or "", "sec": p.get("section_id") or "",
         "text": p.get("text") or ""}
        for p in passages
    ]

    chapters_out = [{
        "id": c["id"], "title": c["title"], "num": c["num"], "level": c["level"], "start": c["start"], "end": c["end"],
        "parent": c.get("parent"), "verified": c.get("verified"), "passages": c.get("passages", 0),
        "sections": c.get("sections", []),
    } for c in chapters if c.get("passages", 0) > 0]
    chapter_ids_out = {c["id"] for c in chapters_out}
    sections_out = [{"id": s["section_id"], "ch": s.get("chapter_id"), "title": s["title"], "level": s.get("level") or 3,
                     "start": s.get("page_start"), "end": s.get("page_end")} for s in kept_sections if s.get("chapter_id") in chapter_ids_out]

    hadiths_out = []
    for h in hadiths:
        pi = pid_to_idx.get(h["passage_id"])
        hadiths_out.append({
            "id": h["hadith_id"], "p": pi if pi is not None else -1, "pg": h.get("page_number"),
            "text": h.get("hadith_text") or "", "narrator": h.get("narrator") or "",
            "ref": h.get("source_reference_raw") or "", "guess": h.get("source_book_guess") or "",
            "ctx": h.get("isnad_or_context_raw") or "", "marker": h.get("footnote_marker") or "",
            "status": h.get("verification_status") or "", "takhrij": h.get("takhrij_status") or "",
            "notes": h.get("verification_notes") or "",
        })
    quran_out = []
    for q in quran:
        pi = pid_to_idx.get(q["passage_id"])
        quran_out.append({
            "id": q["quran_ref_id"], "p": pi if pi is not None else -1, "pg": q.get("page_number"),
            "text": q.get("verse_text") or "", "ref": q.get("reference_raw") or "",
            "surah": q.get("surah_name") or "", "sn": q.get("surah_number"), "ayah": q.get("ayah"),
            "status": q.get("verification_status") or "",
        })
    ing_by_recipe: dict[str, list[str]] = defaultdict(list)
    for ri in recipe_ingredients:
        if ri.get("entity_id") in eid_to_idx:
            ing_by_recipe[ri["recipe_id"]].append(ri["entity_id"])
    recipes_out = []
    for r in recipes:
        pi = pid_to_idx.get(r["passage_id"])
        qty, acts = [], []
        for key, dest in (("quantities_json", qty), ("actions_json", acts)):
            try:
                v = json.loads(r.get(key) or "[]")
                if isinstance(v, list):
                    dest.extend(str(x) for x in v[:10])
            except Exception:  # noqa: BLE001
                pass
        recipes_out.append({
            "id": r["recipe_id"], "p": pi if pi is not None else -1, "pg": r.get("page_number"),
            "title": r.get("title") or "", "kind": r.get("kind") or "", "kindLabel": RECIPE_KINDS.get(r.get("kind") or "", r.get("kind") or ""),
            "form": r.get("form") or "", "text": r.get("text") or "", "qty": qty, "actions": acts,
            "methodNote": r.get("method_note") or "", "flag": r.get("review_flag") or "",
            "status": r.get("verification_status") or "", "ings": ing_by_recipe.get(r["recipe_id"], []),
        })
    safety_out = []
    for s in safety:
        pi = pid_to_idx.get(s["passage_id"]) if s.get("passage_id") else None
        safety_out.append({
            "id": s["note_id"], "p": pi if pi is not None else -1, "pg": s.get("page_number"),
            "eid": s.get("entity_id") or "", "text": s.get("note_text") or "",
            "src": s.get("note_source") or "", "type": s.get("note_type") or "",
            "modern": s.get("modern_evidence_status") or "not_reviewed",
        })

    coverage = {}
    cov_path = ROOT / "data" / "review" / "coverage.json"
    if cov_path.exists():
        cov = json.loads(cov_path.read_text(encoding="utf-8"))
        coverage = {
            "validation": {k: cov.get(k) for k in ("generated_at",)},
            "ocr": cov.get("ocr"), "structure": cov.get("structure"), "entities": cov.get("entities"),
            "knowledge": cov.get("knowledge"), "images": cov.get("images"),
            "taxonomy_verification": cov.get("taxonomy_verification"),
            # edition-footnote hints are local-only and intentionally NOT embedded in the public site
        }
        try:
            rep = json.loads((ROOT / "data" / "review" / "validation_report.json").read_text(encoding="utf-8"))
            coverage["validation"] = {k: rep.get(k) for k in ("ok", "checks_passed", "checks_total", "critical_failed", "generated_at")}
        except Exception:  # noqa: BLE001
            pass

    pub_manifest = json.loads((PUB / "manifest.json").read_text(encoding="utf-8")) if (PUB / "manifest.json").exists() else {}
    counts = {
        "entities": len(ent_out), "cards": len(cards_out), "passages": len(pass_out), "hadiths": len(hadiths_out),
        "quran": len(quran_out), "recipes": len(recipes_out), "safety": len(safety_out), "claims": len(claim_compact),
        "relations": len(edges), "images": copied_images, "chapters": len(chapters_out),
        "entities_total_public": len(entities), "toc_headings": len(toc_entities), "taxonomy_verified": len([1 for e in ent_out if e["tax"] and e["tax"]["status"] in ("verified_accepted", "verified_genus", "verified_synonym", "verified_name_in_use", "verified_multi_candidate", "verified_chemical_identity")]),
        "tables": len([t for t in (pub_manifest.get("table_counts") or {}) if t != "meta"]),
    }
    stats = {
        "byType": [{"type": t, "count": c, **TYPE_META.get(t, {"ar": t, "plural": t, "emoji": "•", "tone": "slate"})} for t, c in type_counts.most_common()],
        "cardsByCategory": [{"name": n, "count": c} for n, c in card_cat_counts.most_common()],
        "claimsByType": [{"type": t, "label": CLAIM_TYPES.get(t, t), "count": c} for t, c in Counter(c.get("claim_type") for c in claims_sorted).most_common()],
        "safetyBySource": dict(Counter(s["src"] for s in safety_out)),
        "topEntities": [{"id": e["id"], "name": e["name"], "mentions": e["mentions"], "type": e["type"]} for e in sorted(ent_out, key=lambda x: -x["mentions"])[:12]],
        "licenseCounts": dict(Counter(v["license"] for v in img_items.values())),
        "sourceCounts": dict(Counter(v["sourceType"] for v in img_items.values())),
        "totalMentions": sum(e["mentions"] for e in ent_out),
        "pages": [11, 598],
    }
    data = {
        "meta": {
            "generated_at": now(), "version": config.VERSION, "title": "الطب النبوي لابن قيم الجوزية",
            "author": "ابن قيم الجوزية (ت 751هـ / 1350م)", "pages_total": 617, "public_pages": [11, 598],
            "counts": counts, "stats": stats, "coverage": coverage,
            "notes": [
                "جميع البيانات من التصدير العام فقط (صفحات 11–598)؛ لا تتضمن مقدمات الطبعة ولا الفهرس ولا حواشي المحقق.",
                "الأسماء العلمية متحققة كأسماء لاتينية/كيميائية خارجياً (GBIF + iNaturalist + PubChem)؛ أما تعيين الاسم العربي التاريخي على النوع فتقدير المشروع (commonly_identified / genus_level / uncertain).",
                "الادعاءات والبطاقات والوصفات مستخرجة آلياً وغير مراجعة بشرياً؛ حالة الدليل الحديث not_reviewed افتراضاً.",
                "الأحاديث المنقولة بلا تخريج خارجي متحقق؛ لا أحكام صحة أو ضعف في البيانات العامة.",
                "الصور توضيحية مرشحة بتراخيص حرة (CC0/PD/CC BY/CC BY-SA) من Wikimedia Commons وiNaturalist؛ ليست تحققاً تصنيفياً.",
            ],
        },
        "typeMeta": TYPE_META, "claimLabels": CLAIM_TYPES, "recipeLabels": RECIPE_KINDS,
        "chapters": chapters_out, "sections": sections_out,
        "entities": ent_out, "cards": cards_out, "passages": pass_out, "hadiths": hadiths_out, "quran": quran_out,
        "recipes": recipes_out, "safety": safety_out, "claims": claim_compact, "edges": edges,
        "mentions": {k: v for k, v in mentions_by_entity.items()},
        "imgItems": img_items,
    }
    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    data_js = OUT / "assets" / "data.js"
    data_js.write_text("window.PMKB_DATA=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")

    # copy small public reference files for the "data" section
    sd = OUT / "data"
    sd.mkdir(exist_ok=True)
    for src, name in [(PUB / "manifest.json", "export_manifest.json"), (PUB / "schema.sql", "schema.sql")]:
        if src.exists():
            shutil.copyfile(src, sd / name)
    # public-safe coverage copy: strip local-only edition-footnote hint statistics
    cov_public = dict(coverage)
    cov_public.pop("takhrij_hints_local", None)
    (sd / "coverage.json").write_text(json.dumps(cov_public, ensure_ascii=False, indent=1), encoding="utf-8")

    manifest = {
        "generated_at": now(), "data_js_bytes": data_js.stat().st_size, "images": copied_images,
        "image_bytes": sum(p.stat().st_size for p in IMG_OUT.glob("*.jpg")),
        "counts": counts, "public_export_manifest": pub_manifest.get("generated_at"),
        "data_js_sha256": sha256_file(data_js),
        "notes": "generated from data/exports/public only; see site/README.md and docs/demo-site.md",
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"counts": counts, "data_js_mb": round(data_js.stat().st_size / 1e6, 2), "images": copied_images}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
