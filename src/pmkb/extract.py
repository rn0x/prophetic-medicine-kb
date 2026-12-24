"""Stage 8-11: entity extraction, claim typing, hadith/Quran references, recipes, safety notes.

All output is stored with provenance (passage_id, page_number) so every fact can be traced
back to the book. Claim types are assigned by transparent rules (rule_based_v1) and are
explicitly marked `verification_status = machine_extracted_unreviewed`.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import config
from .normalize import TASHKEEL, normalize_arabic_search, normalize_digits, normalize_with_map, strip_tashkeel, split_sentences

SURAHS = (
    "الفاتحة البقرة آل عمران النساء المائدة الأنعام الأعراف الأنفال التوبة يونس هود يوسف الرعد إبراهيم الحجر النحل الإسراء الكهف مريم طه الأنبياء الحج المؤمنون النور الفرقان الشعراء النمل القصص العنكبوت الروم لقمان السجدة الأحزاب سبأ فاطر يس الصافات ص الزمر غافر فصلت الشورى الزخرف الدخان الجاثية الأحقاف محمد الفتح الحجرات ق قارعة? "
)
SURAH_NAMES = [
    "الفاتحة", "البقرة", "آل عمران", "النساء", "المائدة", "الأنعام", "الأعراف", "الأنفال", "التوبة", "يونس",
    "هود", "يوسف", "الرعد", "إبراهيم", "الحجر", "النحل", "الإسراء", "الكهف", "مريم", "طه",
    "الأنبياء", "الحج", "المؤمنون", "النور", "الفرقان", "الشعراء", "النمل", "القصص", "العنكبوت", "الروم",
    "لقمان", "السجدة", "الأحزاب", "سبأ", "فاطر", "يس", "الصافات", "ص", "الزمر", "غافر",
    "فصلت", "الشورى", "الزخرف", "الدخان", "الجاثية", "الأحقاف", "محمد", "الفتح", "الحجرات", "ق",
    "الذاريات", "الطور", "النجم", "القمر", "الرحمن", "الواقعة", "الحديد", "المجادلة", "الحشر", "الممتحنة",
    "الصف", "الجمعة", "المنافقون", "التغابن", "الطلاق", "التحريم", "الملك", "القلم", "الحاقة", "المعارج",
    "نوح", "الجن", "المزمل", "المدثر", "القيامة", "الإنسان", "المرسلات", "النبأ", "النازعات", "عبس",
    "التكوير", "الانفطار", "المطففين", "الانشقاق", "البروج", "الطارق", "الأعلى", "الغاشية", "الفجر", "البلد",
    "الشمس", "الليل", "الضحى", "الشرح", "التين", "العلق", "القدر", "البينة", "الزلزلة", "العاديات",
    "القارعة", "التكاثر", "العصر", "الهمزة", "الفيل", "قريش", "الماعون", "الكوثر", "الكافرون", "النصر",
    "المسد", "الإخلاص", "الفلق", "الناس",
]
SURAH_INDEX = {normalize_arabic_search(n): i + 1 for i, n in enumerate(SURAH_NAMES)}
# common spelling variants
for variant, num in {"ال عمران": 3, "الفاتحه": 1, "المسد": 111, "اللهب": 111, "الاخلاص": 112, "الفلق": 113,
                     "الناس": 114, "المؤمن": 40, "غافر": 40, "الم السجده": 32, "السجده": 32, "فصلت": 41,
                     "حم السجده": 41, "الدهر": 76, "الانسان": 76, "عبس": 80, "التكوير": 81}.items():
    SURAH_INDEX.setdefault(normalize_arabic_search(variant), num)

QURAN_SPAN_RE = re.compile(r"﴿(.{4,600}?)﴾\s*(?:\[([^\]]{2,60})\])?")
QUOTE_SPAN_RE = re.compile(r"«([^«»]{15,1500})»")
HADITH_CONTEXT_RE = re.compile(r"(رسول\s+الله|النبي|النبي\s*ﷺ|ﷺ|عن\s+النبي|قال\s+النبي|قالت\s+النبي|مرفوع)")
NARRATOR_RE = re.compile(
    r"(?:عن|حدثنا|حدثني|أخبرنا)\s+([\u0621-\u064a]+(?:\s+[\u0621-\u064a]+){0,4}?)"
    r"(?=\s+(?:قال|قالت|أن|رضي|يحدث|حدثنا|سمعت|عن)\b|\s*[-–,،]|\s*$)"
)
SOURCE_BOOKS = ["البخاري", "مسلم", "أبو داود", "الترمذي", "النسائي", "ابن ماجه", "ابن ماجة", "أحمد", "مالك", "الدارمي", "ابن حبان", "الحاكم", "الطبراني", "عبد الرزاق", "ابن أبي شيبة", "أبو يعلى", "البزار", "الطيالسي"]
SOURCE_BOOK_RE = re.compile(r"(?:رواه|أخرجه|في)\s+[«\"]?(?:صحيح|سنن|جامع|مسند|موطأ)?\s*(" + "|".join(SOURCE_BOOKS) + r")")
ATTRIBUTION_RE = re.compile(
    r"(?:قال|وقال|ذكر|وذكر|حكى|وحكى|روى|وروى|عن)\s+(?:الإمام\s+|الشيخ\s+|أبو\s+|أبي\s+)?"
    r"(ابن\s+[\u0621-\u064a]{2,20}|ال[\u0621-\u064a]{3,20}|أبو\s+[\u0621-\u064a]{3,15}|أبي\s+[\u0621-\u064a]{3,15}|[\u0621-\u064a]{3,15}\s+بن\s+[\u0621-\u064a]{3,15})"
)
EXPERIENCE_RE = re.compile(r"(جربت|جربه|جربها|مجرب|مجربة|بالتجربة|تجربة|جرَّب|جُرِّب)")
INFERENCE_RE = re.compile(r"(فدل\s+ذلك|يدل\s+على|وهذا\s+يدل|فثبت\s+بذلك|فتبين|فتأمل|فانظر)")
WARNING_RE = re.compile(r"(يحذر|احذر|محذور|مضر|مضار|يضر|ضرر|خطر|خطير|سم\b|سام|قاتل|لا\s+ينبغي|لا\s+يصلح|لا\s+يجوز|يُنهى|ينهى|مهلك|تلف)"
                        r"|(?:و)?(?:مضره|ضرره|أذى|يؤذي|مؤذ)")
QUANTITY_RE = re.compile(
    r"(\d+|[٠-٩]+|مثقال|درهم|دينار|أوقية|أوقية|قيراط|جزء|أجزاء|درهمان|درهمين|مثقالين|ثلاث|أربع|خمس|ست|سبع|ثمان|تسع|عشر|"
    r"نصف|ثلث|ربع|قبضة|قبضات|حفنة|كف|ملعقة|ملاعق|رطل|أرطال|صاع|أصوع|مد|أمداد|وزن|مقدار|كمية|قدر)\b"
)
RECIPE_ACTION_RE = re.compile(r"(يؤخذ|خذ|يخلط|اخلط|يعجن|اعجن|يسحق|اسحق|يدق|ادق|يطبخ|اطبخ|ينقع|انقع|يعصر|اعصر|يجفف|يجف|يشرب|اشرب|يؤكل|يؤخذ منه|يستعمل|يوضع|اجعل|يطلى|يضمد|يكتحل|يسعط|يحجم|يرقى)")
# A real preparation candidate needs an explicit measure/weight unit (not just "ثلاث/خمس" in prose).
RECIPE_UNIT_RE = re.compile(
    r"(\d+|[٠-٩]+)\s*(?:درهم|دراهم|مثقال|مثاقيل|دينار|دنانير|أوقية|أوقيات|قيراط|قراريط|رطل|أرطال|صاع|أصوع|مد|أمداد|قبضة|قبضات|حفنة|حفنات|ملعقة|ملاعق|كف|كفوف|جزء|أجزاء|وزن|مقدار)\b"
    r"|(?:مثقال|درهم|دينار|أوقية|قيراط|قبضة|حفنة|ملعقة|رطل|صاع|وزن|مقدار)\s+(?:من\s+)?\w+"
)

CLAIM_TYPES = {
    "hadith": "نص حديث نبوي منقول في الكتاب",
    "quran_verse": "نص قرآني منقول في الكتاب",
    "author_statement": "كلام ابن قيم الجوزية أو تقريره (بحسب السياق)",
    "author_inference": "استنتاج أو استدلال ظاهر للمؤلف",
    "quoted_other": "نقل عن عالم أو طبيب أو راوٍ آخر",
    "transmitted_experience": "تجربة أو أمر مجرّب منقول",
    "historical_description": "وصف تاريخي أو خبر عن ممارسة سابقة (يُستخدم عند وضوحه)",
    "athar_or_report": "أثر أو خبر منقول عن غير النبي ﷺ",
    "modern_external_evidence": "معلومة من مصدر حديث خارج الكتاب (لا ينتجها المستخرج الآلي)",
}


def norm(s: str) -> str:
    return normalize_arabic_search(s)


class AliasMatcher:
    def __init__(self, entities: list[dict[str, Any]], min_len: int = 3):
        self.entries: list[tuple[str, str, str]] = []  # (pattern_base_norm, entity_id, alias_original)
        self._re_cache: dict[str, re.Pattern] = {}
        for e in entities:
            for alias in e["aliases"]:
                a = norm(alias)
                if len(a) < min_len:
                    continue
                self.entries.append((a, e["id"], alias))
        # longest first so that specific terms win over generic ones
        self.entries.sort(key=lambda x: -len(x[0]))

    @staticmethod
    def _pattern(alias_norm: str) -> str:
        base = alias_norm
        if base.startswith("ال") and len(base) > 4:
            base = base[2:]
            # allow optional article + up to two attached particles (و/ف/ب/ل/ك)
            return r"(?<![\w])(?:[وفبلك]{0,2})(?:ال)?" + re.escape(base) + r"(?![\w])"
        # aliases without article: allow one attached particle if word is reasonably long
        if len(base) >= 5:
            return r"(?<![\w])[وفبلك]?" + re.escape(base) + r"(?![\w])"
        return r"(?<![\w])" + re.escape(base) + r"(?![\w])"

    def find(self, text_norm: str) -> list[dict[str, Any]]:
        raw: list[dict[str, Any]] = []
        for alias_norm, eid, alias in self.entries:
            pat = self._re_cache.get(alias_norm)
            if pat is None:
                pat = re.compile(self._pattern(alias_norm))
                self._re_cache[alias_norm] = pat
            for m in pat.finditer(text_norm):
                raw.append({"start": m.start(), "end": m.end(), "entity_id": eid, "alias": alias,
                            "matched": m.group(0)})
        raw.sort(key=lambda x: (x["start"], -(x["end"] - x["start"])))
        chosen: list[dict[str, Any]] = []
        last_end = -1
        for m in raw:
            if m["start"] >= last_end:
                chosen.append(m)
                last_end = m["end"]
        return chosen


def parse_surah_ayah(ref: str | None) -> tuple[str | None, int | None, int | None]:
    if not ref:
        return None, None, None
    ref = normalize_digits(ref).strip()
    m = re.match(r"\s*(?:سورة\s+)?([^:：\d]+?)\s*[:：]\s*(\d+)", ref)
    if not m:
        return ref.strip(), None, None
    name = m.group(1).strip()
    key = norm(name)
    num = SURAH_INDEX.get(key)
    return name, num, int(m.group(2))


EXCLUDE_ATTRIBUTION = {"النبي", "الرسول", "تعالى", "الله", "المصنف", "المؤلف", "الراوي", "الحديث", "الأثر", "الاعتدال", "الأرواح", "الدخول", "الخلال", "الكلام"}
BOOK_TITLE_RE = re.compile(r"^(?:صحيح|سنن|جامع|مسند|موطأ|كتاب|تفسير|الموطأ|مسند الإمام|سنن أبي|سنن ابن|جامع الترمذي|سنن النسائي)")
HADITH_SENT_RE = re.compile(r"(رسول\s+الله|النبي|ﷺ|عن\s+النبي)")


def classify_sentence(sent: str) -> tuple[str, str | None, float]:
    """Return (claim_type, attributed_to, confidence) for a non-quoted sentence."""
    s = strip_tashkeel(sent)
    if EXPERIENCE_RE.search(s):
        return "transmitted_experience", None, 0.65
    if INFERENCE_RE.search(s):
        return "author_inference", "ابن قيم الجوزية", 0.55
    m = ATTRIBUTION_RE.search(s)
    if m:
        name = m.group(1).strip()
        if name in EXCLUDE_ATTRIBUTION:
            return "author_statement", "ابن قيم الجوزية", 0.45
        if re.search(r"ابن القيم|ابن قيم", name):
            return "author_statement", "ابن قيم الجوزية", 0.6
        return "quoted_other", name, 0.6
    return "author_statement", "ابن قيم الجوزية", 0.6


def _is_diacritic(ch: str) -> bool:
    return ch in TASHKEEL or "\u064b" <= ch <= "\u065f"


def _raw_window(text: str, imap: list[int] | None, start: int, end: int) -> tuple[str, str]:
    """Return (raw matched span with diacritics, next non-diacritic raw character)."""
    if not imap or end <= start or start >= len(imap):
        return "", ""
    rs = imap[start]
    re_ = imap[end - 1] + 1
    while re_ < len(text) and _is_diacritic(text[re_]):
        re_ += 1
    i = re_
    while i < len(text) and _is_diacritic(text[i]):
        i += 1
    nxt = text[i] if i < len(text) else ""
    return text[rs:re_], nxt


def apply_match_rules(m: dict[str, Any], rules: dict[str, Any] | None, text: str, text_norm: str,
                      imap: list[int] | None, page: int, section_title_norm: str) -> bool:
    """Return True if a raw dictionary match passes the entity's disambiguation rules."""
    if not rules:
        return True
    start, end = m["start"], m["end"]
    # page scope (e.g. homographs restricted to the entry page)
    for lo, hi in rules.get("page_allow") or []:
        if not (lo <= page <= hi):
            return False
    if rules.get("section_title_exclude"):
        for pat in rules["section_title_exclude"]:
            if re.search(pat, section_title_norm):
                return False
    ctx = text_norm[max(0, start - 100): min(len(text_norm), end + 100)]
    for pat in rules.get("context_exclude") or []:
        if re.search(pat, ctx):
            return False
    reqs = rules.get("context_require") or []
    if reqs and not any(re.search(pat, ctx) for pat in reqs):
        return False
    raw_span, raw_next = _raw_window(text, imap, start, end)
    has_tash = any(_is_diacritic(ch) for ch in raw_span)
    if has_tash:
        for pat in rules.get("diacritic_exclude") or []:
            if re.search(pat, raw_span):
                return False
        dreq = rules.get("diacritic_require") or []
        if dreq and not any(re.search(pat, raw_span) for pat in dreq):
            return False
    for pat in rules.get("diacritic_follow_exclude") or []:
        if raw_next and re.search(pat, raw_next):
            return False
    return True


def extract_from_passage(p: dict[str, Any], matcher: AliasMatcher,
                         rules_by_id: dict[str, dict[str, Any] | None] | None = None,
                         section_title: str = "") -> dict[str, Any]:
    text = p["text"]
    text_norm = p["text_search"]
    raw_mentions = matcher.find(text_norm)
    # Map normalized indices back to raw (diacritized) text for homograph rules.
    if rules_by_id:
        mapped_norm, imap = normalize_with_map(text)
        if mapped_norm != text_norm:
            imap = None
    else:
        imap = None
    section_title_norm = norm(section_title) if section_title else ""
    mentions = [m for m in raw_mentions
                if apply_match_rules(m, (rules_by_id or {}).get(m["entity_id"]), text, text_norm, imap,
                                     p.get("page_number") or 0, section_title_norm)]
    ent_ids = []
    for m in mentions:
        if m["entity_id"] not in ent_ids:
            ent_ids.append(m["entity_id"])
    # ---------------- Quran spans
    quran_refs = []
    quran_spans = []
    for m in QURAN_SPAN_RE.finditer(text):
        verse = m.group(1).strip()
        ref_raw = m.group(2).strip() if m.group(2) else None
        name, num, ayah = parse_surah_ayah(ref_raw)
        quran_spans.append((m.start(), m.end()))
        quran_refs.append({
            "verse_text": verse, "reference_raw": ref_raw, "surah_name": name, "surah_number": num,
            "ayah": ayah, "char_start": m.start(), "char_end": m.end(),
            "verification_status": "reference_parsed_unverified" if num and ayah else "reference_needs_review",
        })
    # ---------------- Hadith / quoted spans
    hadiths = []
    quote_spans = []
    for m in QUOTE_SPAN_RE.finditer(text):
        quote = m.group(1).strip()
        before = text[max(0, m.start() - 300):m.start()]
        after = text[m.end():m.end() + 30]
        before_plain = strip_tashkeel(before)
        after_plain = strip_tashkeel(after)
        # skip spans that are inside Quran verses or are clearly not hadith
        if any(a <= m.start() < b for a, b in quran_spans):
            continue
        # the quote is treated as hadith only when the preceding context names the Prophet ﷺ
        if not HADITH_CONTEXT_RE.search(before_plain):
            continue
        q_plain = strip_tashkeel(quote).strip()
        if len(q_plain) < 15 or len(q_plain.split()) < 3 or BOOK_TITLE_RE.match(q_plain):
            continue
        narrator = None
        nm = NARRATOR_RE.search(before_plain[-230:])
        if nm:
            cand = re.sub(r"\s+", " ", nm.group(1)).strip(" -–،,")
            bad_starts = ("قد ", "كان ", "أن ", "إن ", "هو ", "هي ", "قال ", "قالت ")
            if 2 <= len(cand) <= 45 and "رسول" not in cand and "النبي" not in cand and "الله" not in cand and "عن" not in cand.split() and not cand.startswith(bad_starts):
                narrator = cand
        sbm = SOURCE_BOOK_RE.search(before_plain[-140:]) or SOURCE_BOOK_RE.search(after_plain)
        fn_match = re.search(r"^\s*[\(\[（]([٠-٩0-9]+)[\)\]）]", after_plain)
        hadiths.append({
            "hadith_text": quote, "narrator": narrator,
            "source_reference_raw": sbm.group(0).strip() if sbm else None,
            "source_book_guess": sbm.group(1) if sbm else None,
            "context_before": before[-260:].strip(),
            "footnote_marker": normalize_digits(fn_match.group(1)) if fn_match else None,
            "char_start": m.start(), "char_end": m.end(),
            "verification_status": "not_verified_externally",
            "takhrij_status": "pending_external_verification",
            "isnad_or_context_raw": before[-200:].strip(),
        })
        quote_spans.append((m.start(), m.end()))
    # ---------------- Sentence-level claims
    claims = []
    sentences = split_sentences(text)
    # Assign filtered mentions to sentences through normalized sentence offsets.
    sent_spans: list[tuple[int, int] | None] = []
    cursor = 0
    for sent in sentences:
        sn = norm(sent)
        if sn:
            pos = text_norm.find(sn, cursor)
            if pos >= 0:
                sent_spans.append((pos, pos + len(sn)))
                cursor = pos + len(sn)
                continue
        sent_spans.append(None)
    for sent, span in zip(sentences, sent_spans):
        if len(sent) < 20:
            continue
        # entities in this sentence (only filtered, context-valid mentions)
        se_ids = []
        if span:
            s0, s1 = span
            for m in mentions:
                if m["start"] >= s0 and m["end"] <= s1 and m["entity_id"] not in se_ids:
                    se_ids.append(m["entity_id"])
        has_quote = "«" in sent and "»" in sent
        plain_sent = strip_tashkeel(sent)
        if "﴿" in sent and "﴾" in sent:
            ctype, attributed, conf = "quran_verse", None, 0.9
        elif has_quote and HADITH_SENT_RE.search(plain_sent):
            ctype, attributed, conf = "hadith", "النبي محمد ﷺ (نص منقول في الكتاب)", 0.8
        elif has_quote:
            ctype, attributed, conf = "quoted_other", None, 0.45
        else:
            ctype, attributed, conf = classify_sentence(sent)
        # entities in this sentence already assigned from filtered mentions
        flags = []
        if ctype == "quoted_other" and not attributed:
            flags.append("attribution_unclear")
        if ctype == "author_statement" and ("«" in sent or "﴿" in sent):
            flags.append("mixed_quotation_in_sentence")
        claims.append({
            "claim_type": ctype, "claim_text": sent, "attributed_to": attributed,
            "entity_ids": se_ids, "classification_confidence": conf, "flags": flags,
        })
    # ---------------- recipes / formulas
    recipes = []
    section_title = p.get("section_title") or p.get("_section_title") or ""
    if re.match(r"^كتاب\s+(?:ل|آخر|له|لل)", section_title.strip()):
        recipes.append({
            "kind": "prophetic_written_ruqyah_formula", "title": section_title.strip(),
            "text": text, "form": "written_ruqyah_or_taawidh",
            "quantities": [], "actions": [], "method_note": "صيغة رقية مكتوبة وردت في عنوان القسم كما في الطبعة",
            "review_flag": "ruqyah_formula_text_requires_editorial_review",
        })
    elif RECIPE_UNIT_RE.search(text) and RECIPE_ACTION_RE.search(text) and len(text) < 2200:
        quantities = [m.group(0) for m in RECIPE_UNIT_RE.finditer(text)][:8]
        actions = sorted(set(m.group(0) for m in RECIPE_ACTION_RE.finditer(text)))
        recipes.append({
            "kind": "ingredient_formula_candidate", "title": section_title or None,
            "text": text, "form": "compound_or_preparation_candidate",
            "quantities": quantities, "actions": actions,
            "method_note": "اقتُرح بقواعد الكلمات المفتاحية (مقدار + فعل تحضير)؛ يحتاج مراجعة بشرية",
            "review_flag": "rule_based_recipe_candidate",
        })
    # ---------------- safety notes (book statements)
    safety = []
    for sent in sentences:
        if len(sent) >= 30 and WARNING_RE.search(strip_tashkeel(sent)):
            safety.append({"note_text": sent, "note_source": "book_statement",
                           "note_type": "explicit_warning_or_harm_mention_in_text"})
    return {"mentions": mentions, "entity_ids": ent_ids, "quran_refs": quran_refs, "hadiths": hadiths,
            "claims": claims, "recipes": recipes, "safety": safety}


def run_extraction() -> dict[str, Any]:
    cfg = config.load_pipeline()
    book_id = config.load_book()["book"]["id"]
    lex = config.load_lexicon()
    entities = lex["entities"]
    matcher = AliasMatcher(entities, cfg["extraction"]["min_entity_alias_len"])
    matcher_by_id = {e["id"]: e for e in entities}

    structure = json.loads(config.path("data", "processed", "structure.json").read_text(encoding="utf-8"))
    sections = {s["section_id"]: s for s in structure["sections"]}
    chapters = {c["chapter_id"]: c for c in structure["chapters"]}
    toc_titles_norm = {norm(s["title"]): s["section_id"] for s in structure["sections"]}

    passages = [json.loads(l) for l in open(config.path("data", "processed", "passages.jsonl"), encoding="utf-8") if l.strip()]
    for p in passages:
        sec = sections.get(p.get("section_id"))
        p["_section_title"] = sec["title"] if sec else ""
        p["_chapter_title"] = chapters.get(p.get("chapter_id"), {}).get("title", "")

    # ---------- TOC-level-4 items -> entities
    toc_items = [s for s in structure["sections"] if s["level"] == 4]
    # عناوين مكررة لا تدل على عنصر طبي: sec-185 «صبر» مبحث الصبر (الفضيلة) وليس نبات الصَّبِر (sec-186).
    TOC_SECTION_BLOCK = {"sec-185": "مبحث الصبر (الفضيلة) لا نبات الصَّبِر"}
    extra_entities: list[dict[str, Any]] = []
    toc_entity_links: list[dict[str, Any]] = []
    def _base(s: str) -> str:
        return s[2:] if s.startswith("ال") and len(s) > 3 else s

    def match_lexicon_entity(n: str) -> str | None:
        nb = _base(n)
        for e in entities:
            for a in e["aliases"]:
                na = norm(a)
                if na == n:
                    return e["id"]
        for e in entities:
            for a in e["aliases"]:
                na = norm(a)
                if len(nb) >= 3 and len(_base(na)) >= 3 and _base(na) == nb:
                    return e["id"]
        return None

    for s in toc_items:
        if s["section_id"] in TOC_SECTION_BLOCK:
            continue
        t = s["title"].strip()
        n = norm(t)
        matched_entity = match_lexicon_entity(n)
        is_formula = bool(re.match(r"^كتاب\s+(ل|آخر|له|لل)", t))
        toc_entity_links.append({"section_id": s["section_id"], "title": t, "page": s["page_start"],
                                 "entity_id": matched_entity, "is_ruqyah_formula": is_formula})
    matched_ids = {l["entity_id"] for l in toc_entity_links if l["entity_id"]}
    # create entities for unmatched TOC items that are substantive (not formulas / acts of worship)
    SKIP_TOC = {"صلاة", "صوم", "قرآن", "فاتحة الكتاب", "حرف"}
    extra_by_norm: dict[str, dict[str, Any]] = {}
    for link in toc_entity_links:
        if link["entity_id"] or link["is_ruqyah_formula"] or link["title"] in SKIP_TOC:
            continue
        t = link["title"]
        if len(t) > 22 or len(t.split()) > 3 or t.startswith("فصل"):
            continue
        key = _base(norm(t))
        if key in extra_by_norm:
            link["entity_id"] = extra_by_norm[key]["id"]
            continue
        if re.match(r"^لحم\s+", t) or re.match(r"^لبن\s+", t) or re.match(r"^ماء\s+", t) or t in ("الدجاج", "الجراد", "اللبن"):
            typ, cat = "food", ("meats_poultry" if t.startswith("لحم") or t in ("الدجاج", "الجراد") else ("dairy_eggs" if t.startswith("لبن") else "water"))
        else:
            # Only substantive foods/ingredients become TOC entities; headings such as
            # «أشكال الجماع» أو «تحريم الدبر» أو «أنواع المحبة» ليست عناصر معرفية.
            continue
        eid = "toc_" + str(link["section_id"]).replace("sec-", "")
        new_e = {
            "id": eid, "name_ar": t, "type": typ, "category_id": cat, "aliases": [t],
            "scientific_name": None, "scientific_name_status": None, "identification_note": None,
            "identification_source": None, "toc_only": True, "toc_section_id": link["section_id"],
            "toc_page": link["page"],
        }
        extra_entities.append(new_e)
        extra_by_norm[key] = new_e
        link["entity_id"] = eid
    # aliases-only entities (not in lexicon) can also be recognised: rebuild matcher with extras
    all_entities = entities + extra_entities
    matcher = AliasMatcher(all_entities, cfg["extraction"]["min_entity_alias_len"])
    rules_by_id = {e["id"]: e.get("match_rules") for e in all_entities}

    # ---------- extract per passage
    mentions_out: list[dict[str, Any]] = []
    claims_out: list[dict[str, Any]] = []
    hadiths_out: list[dict[str, Any]] = []
    quran_out: list[dict[str, Any]] = []
    recipes_out: list[dict[str, Any]] = []
    safety_out: list[dict[str, Any]] = []
    ent_stats: dict[str, dict[str, Any]] = defaultdict(lambda: {"mentions": 0, "passages": set(), "pages": set(),
                                                               "sections": set(), "surface": Counter()})
    rel_counter: Counter = Counter()
    rel_examples: dict[tuple[str, str, str], dict[str, Any]] = {}
    had_n = claim_n = q_n = rec_n = note_n = 0

    for p in passages:
        res = extract_from_passage(p, matcher, rules_by_id, p.get("_section_title") or "")
        # mentions
        for m in res["mentions"]:
            mentions_out.append({
                "entity_id": m["entity_id"], "passage_id": p["passage_id"], "page_number": p["page_number"],
                "alias_matched": m["matched"], "alias_source": m["alias"], "char_start": m["start"], "char_end": m["end"],
                "match_method": "normalized_alias_dict_v1", "confidence": 0.75,
            })
            st = ent_stats[m["entity_id"]]
            st["mentions"] += 1
            st["passages"].add(p["passage_id"])
            st["pages"].add(p["page_number"])
            if p.get("section_id"):
                st["sections"].add(p["section_id"])
            st["surface"][m["matched"]] += 1
        # claims
        for c in res["claims"]:
            claim_n += 1
            cid = f"clm-{claim_n:05d}"
            claims_out.append({
                "claim_id": cid, "book_id": book_id, "passage_id": p["passage_id"], "page_number": p["page_number"],
                "section_id": p.get("section_id"), "chapter_id": p.get("chapter_id"),
                "claim_type": c["claim_type"], "claim_text": c["claim_text"], "attributed_to": c["attributed_to"],
                "source_document": "الطب النبوي — ابن قيم الجوزية (النسخة المصورة قيد المعالجة)",
                "source_page": p["page_number"], "source_passage_id": p["passage_id"],
                "historical_context": p.get("_section_title") or p.get("_chapter_title") or "",
                "historical_context_type": "section_title_in_source_edition",
                "modern_evidence_status": "not_reviewed",
                "medical_safety_notes": None,
                "verification_status": "machine_extracted_unreviewed",
                "classification_method": "rule_based_v1",
                "classification_confidence": c["classification_confidence"],
                "review_flags": c["flags"],
                "entity_ids": c["entity_ids"],
                "release_status": p["release_status"],
            })
        # hadiths
        for h in res["hadiths"]:
            had_n += 1
            hid = f"hdt-{had_n:05d}"
            hadiths_out.append({
                "hadith_id": hid, "book_id": book_id, "passage_id": p["passage_id"], "page_number": p["page_number"],
                "section_id": p.get("section_id"), "hadith_text": h["hadith_text"], "matn": h["hadith_text"],
                "narrator": h["narrator"], "source_reference_raw": h["source_reference_raw"],
                "source_book_guess": h["source_book_guess"], "isnad_or_context_raw": h["isnad_or_context_raw"],
                "footnote_marker": h["footnote_marker"],
                "external_source_id": None, "external_hadith_number": None, "external_url": None,
                "grade": None, "grade_by": None, "grade_source": None,
                "verification_status": h["verification_status"], "takhrij_status": h["takhrij_status"],
                "verification_notes": "استُخرج آلياً من النص المنقول بين «» في سياق نبوي؛ لم يتم تخريج خارجي ولا يجوز اعتباره صحيحاً أو ضعيفاً دون مراجعة.",
                "classification_method": "rule_based_v1", "review_flags": ["needs_external_takhrij"],
                "entity_ids": res["entity_ids"], "release_status": p["release_status"],
            })
        # quran
        for q in res["quran_refs"]:
            q_n += 1
            quran_out.append({
                "quran_ref_id": f"qrn-{q_n:05d}", "book_id": book_id, "passage_id": p["passage_id"],
                "page_number": p["page_number"], "verse_text": q["verse_text"], "reference_raw": q["reference_raw"],
                "surah_name": q["surah_name"], "surah_number": q["surah_number"], "ayah": q["ayah"],
                "verification_status": q["verification_status"], "classification_method": "bracket_and_span_parser_v1",
                "release_status": p["release_status"],
            })
        # recipes
        for r in res["recipes"]:
            rec_n += 1
            recipes_out.append({
                "recipe_id": f"rcp-{rec_n:05d}", "book_id": book_id, "passage_id": p["passage_id"],
                "page_number": p["page_number"], "section_id": p.get("section_id"), "title": r["title"],
                "kind": r["kind"], "form": r["form"], "text": r["text"], "quantities": r["quantities"],
                "actions": r["actions"], "method_note": r["method_note"], "review_flag": r["review_flag"],
                "ingredient_entity_ids": res["entity_ids"], "verification_status": "machine_extracted_unreviewed",
                "release_status": p["release_status"],
            })
        # safety
        for s in res["safety"]:
            note_n += 1
            safety_out.append({
                "note_id": f"sft-{note_n:05d}", "book_id": book_id, "passage_id": p["passage_id"],
                "page_number": p["page_number"], "note_text": s["note_text"], "note_source": s["note_source"],
                "note_type": s["note_type"], "entity_ids": res["entity_ids"],
                "modern_evidence_status": "not_reviewed", "release_status": p["release_status"],
            })
        # co-mention relations inside the passage
        ids = res["entity_ids"][: cfg["extraction"]["max_entities_per_passage"]]
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = sorted((ids[i], ids[j]))
                key = (a, b, "co_mentioned")
                rel_counter[key] += 1
                if key not in rel_examples:
                    rel_examples[key] = {"passage_id": p["passage_id"], "page_number": p["page_number"]}
        if res["recipes"]:
            for eid in ids:
                a = eid
                # recipe mentions entity
                key = ("__recipe__", a, "linked_recipe_candidate")
                rel_counter[key] += 1
                if key not in rel_examples:
                    rel_examples[key] = {"passage_id": p["passage_id"], "page_number": p["page_number"]}

    # ---------- relabel hadith claims' entity ids (already included) & add relations
    relations = []
    rel_n = 0
    for (a, b, rtype), w in sorted(rel_counter.items(), key=lambda x: -x[1]):
        if w < 1:
            continue
        rel_n += 1
        ex = rel_examples[(a, b, rtype)]
        relations.append({
            "relation_id": f"rel-{rel_n:05d}", "src_entity_id": a, "dst_entity_id": b, "relation_type": rtype,
            "weight": w, "evidence_passage_id": ex["passage_id"], "evidence_page": ex["page_number"],
            "method": "auto_cooccurrence_in_passage", "confidence": 0.5,
            "note": "علاقة مصاحبة آلية في نفس المقطع وليست حكماً طبياً؛ تحتاج مراجعة.",
        })

    # ---------- entity catalogue
    entities_out = []
    for e in all_entities:
        st = ent_stats.get(e["id"])
        n_mentions = st["mentions"] if st else 0
        toc_link = next((l for l in toc_entity_links if l["entity_id"] == e["id"]), None)
        rec = {
            "entity_id": e["id"], "name_ar": e["name_ar"], "entity_type": e["type"], "category_id": e["category_id"],
            "aliases": e["aliases"], "scientific_name": e.get("scientific_name"),
            "scientific_name_status": e.get("scientific_name_status"),
            "identification_note": e.get("identification_note"),
            "identification_source": e.get("identification_source"),
            "mentions": n_mentions, "passage_count": len(st["passages"]) if st else 0,
            "page_count": len(st["pages"]) if st else 0,
            "first_page": min(st["pages"]) if st and st["pages"] else (e.get("toc_page")),
            "pages": sorted(st["pages"])[:200] if st else ([e["toc_page"]] if e.get("toc_page") else []),
            "toc_section_id": e.get("toc_section_id") or (toc_link["section_id"] if toc_link else None),
            "has_dedicated_section": bool(e.get("toc_section_id") or toc_link),
            "top_surface_forms": [list(x) for x in st["surface"].most_common(5)] if st else [],
            "status": "matched_in_text" if n_mentions > 0 else ("toc_item_only" if e.get("toc_only") else "lexicon_only"),
            "release_status": "public" if (e.get("toc_page") or 1) <= 598 else "edition_restricted",
        }
        entities_out.append(rec)

    matched = [e for e in entities_out if e["mentions"] > 0 or e["toc_section_id"]]
    unmatched = [{"entity_id": e["entity_id"], "name_ar": e["name_ar"], "entity_type": e["entity_type"],
                  "category_id": e["category_id"], "note": "لم يُعثر على ذكر مطابق في النص المستخرج (قد يكون بسبب اختلاف رسم أو OCR)"}
                 for e in entities_out if e["mentions"] == 0 and not e.get("toc_section_id")]

    # ---------- write knowledge files
    kdir = config.path("data", "knowledge")
    kdir.mkdir(parents=True, exist_ok=True)

    def dump(name: str, obj: Any) -> None:
        (kdir / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")

    def dump_jsonl(name: str, rows: list[dict[str, Any]]) -> None:
        with open(kdir / name, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    dump("entities.json", {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                           "total_entities": len(entities_out), "matched_in_text": sum(1 for e in entities_out if e["mentions"] > 0),
                           "entities": entities_out})
    dump("lexicon_unmatched.json", {"count": len(unmatched), "items": unmatched})
    dump("toc_entities.json", {"count": len(toc_entity_links), "items": toc_entity_links})
    dump("claim_types.json", {"claim_types": [{"id": k, "description": v} for k, v in CLAIM_TYPES.items()],
                              "modern_evidence_status_values": ["not_reviewed", "insufficient_evidence", "limited_evidence",
                                                                 "conflicting_evidence", "supporting_evidence", "important_safety_concerns",
                                                                 "not_applicable_historical_text"]})
    dump_jsonl("mentions.jsonl", mentions_out)
    dump_jsonl("claims.jsonl", claims_out)
    dump_jsonl("hadiths.jsonl", hadiths_out)
    dump_jsonl("quran_references.jsonl", quran_out)
    dump_jsonl("recipes.jsonl", recipes_out)
    dump_jsonl("safety_notes.jsonl", safety_out)
    dump_jsonl("relations.jsonl", relations)

    # review queues
    rdir = config.path("data", "review")
    rdir.mkdir(parents=True, exist_ok=True)
    dump_jsonl("claims_low_confidence.jsonl", [c for c in claims_out if c["classification_confidence"] < 0.6])
    dump_jsonl("hadiths_pending_takhrij.jsonl", hadiths_out)
    (rdir / "recipes_candidates.json").write_text(json.dumps({"count": len(recipes_out), "items": recipes_out}, ensure_ascii=False, indent=1), encoding="utf-8")

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "passages_processed": len(passages),
        "entities_total": len(entities_out), "entities_matched_in_text": sum(1 for e in entities_out if e["mentions"] > 0),
        "entities_toc_only": sum(1 for e in entities_out if e["status"] == "toc_item_only"),
        "entities_lexicon_only": len(unmatched),
        "toc_level4_items": len(toc_entity_links),
        "mentions": len(mentions_out), "claims": len(claims_out),
        "claim_types": dict(Counter(c["claim_type"] for c in claims_out)),
        "hadiths": len(hadiths_out), "quran_references": len(quran_out),
        "quran_with_surah_ayah": sum(1 for q in quran_out if q["surah_number"] and q["ayah"]),
        "recipes": len(recipes_out), "safety_notes": len(safety_out), "relations": len(relations),
        "hadiths_verified_externally": 0, "claims_verified": 0,
    }
    dump("extraction_summary.json", summary)
    return summary
