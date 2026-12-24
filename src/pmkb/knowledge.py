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
from .normalize import normalize_arabic_search, normalize_with_map, split_sentences, strip_tashkeel

USAGE_RE = re.compile(r"(يؤخذ|يؤكل|يشرب|يوضع|يدهن|يخلط|يطبخ|يسحق|يدق|يسعط|يكتحل|يضمد|يستعمل|يعالج|يداوى|يشم|يجلس|ينام|يلزم|يتعاهد|يحجم|يكوى|يفعل)")

# عبارات تدل على فائدة/منفعة منسوبة للعنصر (استخراج حرفي من الكتاب؛ ليست توصية طبية).
BENEFIT_CUE_RE = re.compile(
    r"(?:ينفع|نافع[ةه]?|نفع(?:ه|ها|هم|ا|اً|ت|نا)?|منافع|منفعة|فوائد|فائدة|"
    r"يشفي|شفاء|يبر[ئىي]|يذهب|تذهب|يذهبه|يذهبها|يزيل|تزيل|يقطع|تقطع|يقلع|تقلع|"
    r"يجلو|تجلو|يقوي|تقوي|يزيد|تزيد|يدر|تدر|يفتح|تفتح|يحلل|تحلل|يهضم|تهضم|"
    r"يطرد|تطرد|يدفع|تدفع|يعالج|تعالج|يسكن|تسكن|يخفف|تخفف|ينقي|تنقي|ينظف|"
    r"ينبت|ينبتها|يصلح|تصلح|يذكي|يحد|يشد|يشده|يحبس|يعقل|يسهل|تسهل|يسخن|"
    r"يبرد|يجفف|يلين|يذيب|أذاب|اذاب|تذيب|ينضج|ينضجه|يطيب|يحسن|يسمن|"
    r"ينوم|يمسك|يمنعه|يمنعها|يولد|توليد|مُخرج|مخرج|مذهبة|مذهب|قاتل|يقتل|تقتل)"
)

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


NEG_BEFORE_RE = re.compile(r"(?:لا|لم|لن|ما|غير|ليس|دون|بلا|ولا|فلا|ولم|فلم)\s+$")


class _SentIndex:
    """Sentence spans in raw text + normalized-index mapping for mention alignment."""
    def __init__(self, raw: str):
        self.raw = raw
        self.norm, self.imap = normalize_with_map(raw)
        self.sentences: list[tuple[str, int, int]] = []
        cursor = 0
        for s in split_sentences(raw):
            pos = raw.find(s, cursor)
            if pos < 0:
                pos = cursor
            self.sentences.append((s, pos, pos + len(s)))
            cursor = pos + len(s)

    def raw_pos(self, norm_pos: int) -> int | None:
        if self.imap and 0 <= norm_pos < len(self.imap):
            return self.imap[norm_pos]
        return None

    def sent_index(self, raw_pos: int | None) -> int | None:
        if raw_pos is None:
            return None
        for i, (_s, a, b) in enumerate(self.sentences):
            if a <= raw_pos < b:
                return i
        return None


def is_benefit_sentence(sentence: str) -> bool:
    """True when the (undiacritized) sentence has a non-negated benefit cue."""
    plain = strip_tashkeel(sentence)
    for m in BENEFIT_CUE_RE.finditer(plain):
        before = plain[max(0, m.start() - 16):m.start()]
        if NEG_BEFORE_RE.search(before):
            continue
        return True
    return False


class _SentIndexCache(dict):
    def __init__(self, passages: dict[str, dict[str, Any]]):
        super().__init__()
        self.passages = passages

    def get_idx(self, pid: str) -> _SentIndex:
        if pid not in self:
            self[pid] = _SentIndex(self.passages[pid]["text"])
        return self[pid]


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
    mentions_by_pid_all: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for l in open(kdir / "mentions.jsonl", encoding="utf-8"):
        if l.strip():
            m = json.loads(l)
            mentions[m["entity_id"]].append(m)
            mentions_by_pid_all[m["passage_id"]].append(m)
    sindex = _SentIndexCache(passages)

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
    section_owner = {e["toc_section_id"]: e["entity_id"] for e in ents if e.get("toc_section_id")}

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
        allowed_pids = set(ranked)
        e_mentions = [m for m in mlist if m["passage_id"] in allowed_pids]

        def mention_sent_indices(pid: str) -> list[int]:
            idx = sindex.get_idx(pid)
            out: list[int] = []
            for m in e_mentions:
                if m["passage_id"] != pid:
                    continue
                si = idx.sent_index(idx.raw_pos(m["char_start"]))
                if si is not None and si not in out:
                    out.append(si)
            return sorted(out)

        # -------- extractive summary (sentences that actually contain a validated mention)
        summary_parts: list[str] = []
        summary_src: list[str] = []
        for pid in ranked[:5]:
            idx = sindex.get_idx(pid)
            for si in mention_sent_indices(pid):
                s = idx.sentences[si][0].strip()
                if len(s) < 25 or s in summary_parts:
                    continue
                norm_s = normalize_arabic_search(s)
                if "تقدم" in norm_s and ("ذكر" in norm_s or "الكلام" in norm_s or "منافع" in norm_s):
                    continue
                if len(summary_parts) >= 1 and ("تقدم ذكره" in norm_s or "انظر" in norm_s or len(s) < 45):
                    continue
                summary_parts.append(s)
                summary_src.append(pid)
                if sum(len(x) for x in summary_parts) >= 160:
                    break
            if sum(len(x) for x in summary_parts) >= 160:
                break
        if not summary_parts and ranked:
            first = split_sentences(passages[ranked[0]]["text"])
            if first:
                summary_parts = [first[0]]
                summary_src = [ranked[0]]
        summary_text = _clip(" ".join(summary_parts), 340) if summary_parts else ""

        # -------- benefits / manfa'a statements (verbatim from the book, with span-level provenance)
        BODY_TYPES = {"body_part", "symptom", "disease"}
        BODY_WORD_RE = re.compile(r"(?:الجسم|الجسد|البدن|الأبدان|الابدان|البدن)")
        benefit_rows: list[tuple[int, int, int, dict[str, Any]]] = []
        seen_b: set[str] = set()

        def benefit_targets(pid: str, a: int, b: int, sentence: str) -> list[dict[str, Any]]:
            idx = sindex.get_idx(pid)
            targets: list[dict[str, Any]] = []
            seen_t: set[str] = set()
            for om in mentions_by_pid_all.get(pid, []):
                oid = om["entity_id"]
                if oid == eid or oid not in ebyid:
                    continue
                oe = ebyid[oid]
                if oe["entity_type"] not in BODY_TYPES:
                    continue
                ri = idx.raw_pos(om["char_start"])
                if ri is None or not (a <= ri < b):
                    continue
                if oid in seen_t:
                    continue
                seen_t.add(oid)
                targets.append({"entity_id": oid, "name_ar": oe["name_ar"]})
            if BODY_WORD_RE.search(strip_tashkeel(sentence)):
                targets.append({"entity_id": None, "name_ar": "الجسم والبدن"})
            if not targets:
                targets.append({"entity_id": None, "name_ar": "عام"})
            return targets

        def add_benefit(pid: str, si: int, from_section: bool = False) -> None:
            idx = sindex.get_idx(pid)
            sent, a, b = idx.sentences[si]
            sent = sent.strip()
            if len(sent) < 22:
                return
            if not from_section:
                owner = section_owner.get(passages[pid].get("section_id") or "")
                if owner and owner != eid:
                    own_sec = sections.get(e.get("toc_section_id") or "") if e.get("toc_section_id") else None
                    owner_sec = sections.get(passages[pid].get("section_id") or "")
                    # multi-entry pages: allow the subject heuristic when both entries begin on the same page
                    same_page_entry = bool(own_sec and owner_sec and own_sec.get("page_start") == owner_sec.get("page_start"))
                    if not same_page_entry:
                        return  # sentence belongs to another element's dedicated entry
                own_raw = []
                for m in e_mentions:
                    if m["passage_id"] != pid:
                        continue
                    ri = idx.raw_pos(m["char_start"])
                    if ri is not None and a <= ri < b:
                        own_raw.append(ri)
                if not own_raw or (min(own_raw) - a) > 60:
                    return  # element is only mentioned incidentally late in the sentence
            else:
                # inside a dedicated entry: skip asides that begin with another entity and never name this one
                own_in_sent = any(
                    m["passage_id"] == pid and (idx.raw_pos(m["char_start"]) is not None and a <= idx.raw_pos(m["char_start"]) < b)
                    for m in e_mentions)
                if not own_in_sent:
                    for om in mentions_by_pid_all.get(pid, []):
                        if om["entity_id"] == eid or om["entity_id"] not in ebyid:
                            continue
                        ori = idx.raw_pos(om["char_start"])
                        if ori is not None and a <= ori < a + 10:
                            return
                    if any(k in sent for k in ("صاحب القانون", "صاحب التيسير", "قال جالينوس", "قال أبقراط")):
                        return
            if not is_benefit_sentence(sent):
                return
            if re.search(r"تقدم\s+ذكر\s+(?:منافعه|منافعها|ذكره|ذكرها)", strip_tashkeel(sent)):
                return
            key = normalize_arabic_search(sent)
            if key in seen_b:
                return
            row = {
                "text": _clip(sent, 420),
                "passage_id": pid,
                "page": passages[pid]["page_number"],
                "targets": benefit_targets(pid, a, b, sent),
            }
            order = passages[pid].get("order_index") or 0
            # dedicated-entry sentences first, then subject mentions, each in source order
            benefit_rows.append((0 if from_section else 1, order, si, row))
            seen_b.add(key)

        # (1) sentences with a validated mention of the entity (subject position only)
        for pid in ranked:
            for si in mention_sent_indices(pid):
                add_benefit(pid, si, from_section=False)
        # (2) dedicated section continuation (pronoun clauses after the entry begins)
        toc_sid = e.get("toc_section_id")
        if toc_sid and toc_sid in sections and e.get("has_dedicated_section"):
            sec_passages = sorted(
                [p for p in passages.values() if p.get("section_id") == toc_sid and p.get("release_status") == "public"],
                key=lambda p: (p["page_number"], p.get("order_index") or 0))
            started = False
            for p in sec_passages:
                pid = p["passage_id"]
                idx = sindex.get_idx(pid)
                if not started:
                    if pid in allowed_pids:
                        si_list = mention_sent_indices(pid)
                        if si_list:
                            for si in range(si_list[0], len(idx.sentences)):
                                add_benefit(pid, si, from_section=True)
                            started = True
                    continue
                for si in range(len(idx.sentences)):
                    add_benefit(pid, si, from_section=True)
        benefit_rows.sort(key=lambda x: (x[0], x[1], x[2]))
        picked = benefit_rows[:16]
        picked_sorted = sorted(picked, key=lambda x: (x[1], x[2]))
        benefits = [r[3] for r in picked_sorted]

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
            "benefits_in_book": benefits,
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
               "cards_with_benefits": sum(1 for c in cards if c["benefits_in_book"]),
               "benefit_items_total": sum(len(c["benefits_in_book"]) for c in cards),
               "cards_with_modern_safety_flags": sum(1 for c in cards if c["modern_safety_notes"]),
               "mean_card_confidence": round(sum(c["card_confidence"] for c in cards) / max(1, len(cards)), 3)}
    (kdir / "cards_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return summary
