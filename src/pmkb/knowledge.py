"""Stage 14: knowledge cards — one concise Arabic card per extracted entity.

Cards are EXTRACTIVE: summary, usage, dosage and warning fields quote sentences from the
book (cleaned OCR text) and never add facts that are not in the source. Modern safety flags
are stored separately with their own source label (`project_curation`) and are never
attributed to Ibn al-Qayyim.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from . import config
from .extract import QUANTITY_RE
from .normalize import normalize_arabic_search, split_sentences

USAGE_RE = re.compile(r"(يؤخذ|يؤكل|يشرب|يوضع|يدهن|يخلط|يطبخ|يسحق|يدق|يسعط|يكتحل|يضمد|يستعمل|يعالج|يداوى|يشم|يجلس|ينام|يلزم|يتعاهد|يحجم|يكوى|يفعل)")

MODERN_RISK_FLAGS = {
    "colocynth": "نبات الحنظل معروف بسمّيته الشديدة وقد يسبب قيئاً وإسهالاً حاداً واضطرابات كهارل؛ لا يُستعمل بلا إشراف طبي مختص.",
    "shabram": "الشبرم من النباتات الملينة القوية التي قد تسبب تهيّجاً شديداً واضطرابات هضمية؛ التحذير هنا من إعداد المشروع ولا يُنسب للكتاب.",
    "harmal": "الحرمل يحتوي قلويدات قد تكون سامة للإنسان؛ لا يُستعمل بلا إشراف مختص.",
    "lime": "النورة (هيدروكسيد الكالسيوم) مادة كاوية تسبب حروقاً كيميائية للجلد والعين؛ الاستخدام الشعبي لإزالة الشعر يستوجب حذراً طبياً بالغاً.",
    "antimony": "الإثمد (كبريتيد الإثمد) قد يحمل شوائب رصاص وزرنيخ؛ مستحضرات الكحل التقليدية تحتاج فحص سلامة ولا تُستعمل للأطفال دون تحقق.",
    "agarwood_alt": "",
}


def _sentence_with(text: str, aliases_norm: list[str]) -> str | None:
    cands = []
    for s in split_sentences(text):
        ns = normalize_arabic_search(s)
        if any(a and a in ns for a in aliases_norm):
            cands.append(s.strip())
    if not cands:
        return None
    # prefer informative sentences over cross-reference fragments like «عسل: قد تقدم ذكر منافعه»
    good = [s for s in cands if 70 <= len(s) <= 340 and "تقدم" not in s and "انظر" not in s]
    return good[0] if good else cands[0]


def _clip(text: str, limit: int = 320) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    pos = max(cut.rfind("."), cut.rfind("،"), cut.rfind("؛"), cut.rfind(" "))
    return cut[: pos if pos > 120 else limit].strip() + " …"


def build_cards() -> dict[str, Any]:
    book_id = config.load_book()["book"]["id"]
    kdir = config.path("data", "knowledge")
    kdir.mkdir(parents=True, exist_ok=True)
    ents = json.loads((kdir / "entities.json").read_text(encoding="utf-8"))["entities"]
    ebyid = {e["entity_id"]: e for e in ents}
    passages = {json.loads(l)["passage_id"]: json.loads(l) for l in open(config.path("data", "processed", "passages.jsonl"), encoding="utf-8") if l.strip()}
    structure = json.loads(config.path("data", "processed", "structure.json").read_text(encoding="utf-8"))
    sections = {s["section_id"]: s for s in structure["sections"]}
    chapters = {c["chapter_id"]: c for c in structure["chapters"]}
    taxonomy = {c["id"]: c for c in config.load_taxonomy()["categories"]}

    mentions: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for l in open(kdir / "mentions.jsonl", encoding="utf-8"):
        if l.strip():
            m = json.loads(l)
            mentions[m["entity_id"]].append(m)

    claims_by_entity: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for l in open(kdir / "claims.jsonl", encoding="utf-8"):
        if l.strip():
            c = json.loads(l)
            for eid in c.get("entity_ids") or []:
                claims_by_entity[eid].append(c)
    hadiths_by_passage: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for l in open(kdir / "hadiths.jsonl", encoding="utf-8"):
        if l.strip():
            h = json.loads(l)
            hadiths_by_passage[h["passage_id"]].append(h)
    quran_by_passage: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for l in open(kdir / "quran_references.jsonl", encoding="utf-8"):
        if l.strip():
            q = json.loads(l)
            quran_by_passage[q["passage_id"]].append(q)
    safety_by_entity: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for l in open(kdir / "safety_notes.jsonl", encoding="utf-8"):
        if l.strip():
            s = json.loads(l)
            for eid in s.get("entity_ids") or []:
                safety_by_entity[eid].append(s)

    # entity -> dedicated section passages (for TOC-level-4 items)
    section_first_page: dict[str, int] = {}
    for l in open(kdir / "toc_entities.jsonl", encoding="utf-8") if (kdir / "toc_entities.jsonl").exists() else []:
        pass
    for e in ents:
        if e.get("toc_section_id") and e["toc_section_id"] in sections:
            section_first_page[e["entity_id"]] = sections[e["toc_section_id"]]["page_start"]

    cards: list[dict[str, Any]] = []
    n = 0
    for e in ents:
        if e["mentions"] == 0:
            continue
        eid = e["entity_id"]
        n += 1
        card_id = f"card-{n:04d}"
        aliases_norm = [normalize_arabic_search(a) for a in e["aliases"] if len(a) >= 3]
        mlist = mentions.get(eid, [])
        per_passage_all: dict[str, int] = defaultdict(int)
        for m in mlist:
            per_passage_all[m["passage_id"]] += 1
        # Public entities are summarised from public passages only (11-598): a card's stats,
        # summary, usage and sources never come from edition front matter/index pages.
        public_here = {pid: n for pid, n in per_passage_all.items() if passages.get(pid, {}).get("release_status") == "public"}
        if public_here:
            per_passage: dict[str, int] = defaultdict(int, public_here)
            card_release = "public"
        else:
            per_passage = per_passage_all
            card_release = "edition_restricted"
        card_mentions = sum(per_passage.values())
        card_pages = sorted({passages[pid]["page_number"] for pid in per_passage if pid in passages})
        toc_page = section_first_page.get(eid)

        def rank(pid: str) -> tuple:
            p = passages[pid]
            cnt = per_passage[pid]
            # prefer the entity's dedicated section (TOC item) and pages shortly after its heading
            if toc_page is not None and p["page_number"] >= toc_page and (toc_page + 6 >= p["page_number"]):
                dedicated = 0
            elif p.get("section_id") and eid and normalize_arabic_search(e["name_ar"]) in normalize_arabic_search((sections.get(p["section_id"]) or {}).get("title", "")):
                dedicated = 1
            else:
                dedicated = 2
            return (dedicated, -cnt, p["order_index"])

        ranked = sorted(per_passage.keys(), key=rank)
        top = ranked[:6]
        # -------- extractive summary
        summary_parts: list[str] = []
        summary_src: list[str] = []
        for pid in ranked[:3]:
            s = _sentence_with(passages[pid]["text"], aliases_norm)
            if s and s not in summary_parts and len(s) >= 25:
                summary_parts.append(s)
                summary_src.append(pid)
            if sum(len(x) for x in summary_parts) >= 160:
                break
        if not summary_parts and ranked:
            first = split_sentences(passages[ranked[0]]["text"])
            if first:
                summary_parts = [first[0]]
                summary_src = [ranked[0]]
        summary_text = _clip(" ".join(summary_parts), 340) if summary_parts else ""

        # -------- claims, usage, dosage, warnings
        pclaims = claims_by_entity.get(eid, [])
        if card_release == "public":
            # public cards never draw usage/dosage/warnings from edition front matter or index pages
            pclaims = [c for c in pclaims if (passages.get(c.get("passage_id")) or {}).get("release_status") == "public"]
        usage: list[dict[str, Any]] = []
        dosage: list[dict[str, Any]] = []
        warnings_book: list[dict[str, Any]] = []
        what_book: list[dict[str, Any]] = []
        seen_u, seen_d, seen_w = set(), set(), set()
        for c in sorted(pclaims, key=lambda c: c["page_number"]):
            t = c["claim_text"]
            nts = normalize_arabic_search(t)
            linked = any(a in nts for a in aliases_norm)
            if not linked:
                continue
            if c["claim_type"] in ("author_statement", "quoted_other", "transmitted_experience", "author_inference") and USAGE_RE.search(t) and len(t) <= 420 and t not in seen_u:
                seen_u.add(t)
                usage.append({"text": t, "passage_id": c["passage_id"], "page": c["page_number"], "claim_type": c["claim_type"]})
            if QUANTITY_RE.search(t) and len(t) <= 380 and t not in seen_d:
                seen_d.add(t)
                dosage.append({"text": t, "passage_id": c["passage_id"], "page": c["page_number"]})
            if len(what_book) < 8 and c["claim_type"] in ("author_statement", "quoted_other", "transmitted_experience", "author_inference", "hadith", "quran_verse") and t not in {w["text"] for w in what_book}:
                what_book.append({"text": _clip(t, 360), "claim_type": c["claim_type"], "attributed_to": c.get("attributed_to"),
                                  "passage_id": c["passage_id"], "page": c["page_number"]})
        for s in safety_by_entity.get(eid, []):
            if card_release == "public" and (passages.get(s.get("passage_id")) or {}).get("release_status") != "public":
                continue
            t = s["note_text"]
            if t in seen_w:
                continue
            seen_w.add(t)
            warnings_book.append({"text": _clip(t, 320), "passage_id": s["passage_id"], "page": s["page_number"]})
            if len(warnings_book) >= 4:
                break
        # recipes linked (counted at DB build from recipes.jsonl)
        hadith_pages = sorted({h["page_number"] for pid in ranked for h in hadiths_by_passage.get(pid, [])})
        quran_pages = sorted({q["page_number"] for pid in ranked for q in quran_by_passage.get(pid, [])})
        modern = MODERN_RISK_FLAGS.get(eid)
        modern_notes = [{"text": modern, "source": "project_curation", "modern_evidence_status": "not_reviewed",
                         "note": "تنبيه سلامة عام من فريق المشروع وليس من كلام ابن القيم ولا حكماً علمياً نهائياً."}] if modern else []

        dedicated = bool(e.get("has_dedicated_section"))
        confidence = round(min(1.0, 0.35 + 0.08 * min(e["mentions"], 5) + (0.15 if dedicated else 0) + (0.1 if len(ranked) >= 2 else 0)), 3)
        flags = []
        if e["mentions"] < 2:
            flags.append("few_mentions")
        if not dedicated:
            flags.append("no_dedicated_section")
        if e["status"] == "toc_item_only":
            flags.append("toc_item_only_no_body_match")
        if e.get("scientific_name_status") in ("uncertain", "genus_level"):
            flags.append("scientific_identification_not_final")
        card = {
            "card_id": card_id, "entity_id": eid, "title": e["name_ar"], "entity_type": e["entity_type"],
            "category_id": e["category_id"], "category_name_ar": taxonomy.get(e["category_id"], {}).get("name_ar"),
            "aliases": e["aliases"], "scientific_name": e.get("scientific_name"),
            "scientific_name_status": e.get("scientific_name_status"), "identification_note": e.get("identification_note"),
            "summary_ar": summary_text, "summary_method": "extractive_from_source_sentences",
            "summary_source_passage_ids": summary_src,
            "what_the_book_says": what_book,
            "usage_methods_in_book": usage[:5],
            "dosage_in_book": dosage[:4],
            "warnings_in_book": warnings_book,
            "modern_safety_notes": modern_notes,
            "mentions": card_mentions, "passage_count": len(per_passage), "page_count": len(card_pages),
            "pages": card_pages[:60],
            "section_ids": sorted({passages[pid].get("section_id") for pid in per_passage if passages[pid].get("section_id")}),
            "chapter_ids": sorted({passages[pid].get("chapter_id") for pid in per_passage if passages[pid].get("chapter_id")}),
            "source_passage_ids": [passages[pid]["passage_id"] for pid in ranked[:12]],
            "related_hadith_pages": hadith_pages[:20], "related_quran_pages": quran_pages[:20],
            "toc_section_id": e.get("toc_section_id"),
            "book_id": book_id, "source_document": "الطب النبوي — ابن قيم الجوزية",
            "card_confidence": confidence, "review_flags": flags,
            "verification_status": "extractive_unreviewed",
            "modern_evidence_status": "not_reviewed",
            "release_status": card_release,
        }
        cards.append(card)

    # write
    (kdir / "cards.json").write_text(json.dumps({"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                                 "count": len(cards), "cards": cards}, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(kdir / "cards.jsonl", "w", encoding="utf-8") as fh:
        for c in cards:
            fh.write(json.dumps(c, ensure_ascii=False) + "\n")
    summary = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "cards": len(cards),
               "public_cards": sum(1 for c in cards if c["release_status"] == "public"),
               "cards_with_usage": sum(1 for c in cards if c["usage_methods_in_book"]),
               "cards_with_dosage": sum(1 for c in cards if c["dosage_in_book"]),
               "cards_with_book_warnings": sum(1 for c in cards if c["warnings_in_book"]),
               "cards_with_modern_safety_flags": sum(1 for c in cards if c["modern_safety_notes"]),
               "mean_card_confidence": round(sum(c["card_confidence"] for c in cards) / max(1, len(cards)), 3)}
    (kdir / "cards_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return summary
