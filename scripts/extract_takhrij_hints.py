#!/usr/bin/env python3
"""Extract the edition editor's footnote takhrij as LOCAL-ONLY structured hints.

The OCR text of each page ends with the edition's footnotes, e.g.:
    (٢) ضعيف - أخرجه ابن ماجه (١٨٤٧)، والطبراني في «المعجم الكبير» (١١/ ٥٠/ ١١٠٠٩) ... 366
These footnotes contain the editor's takhrij and grading (often quoting al-Albani and others).
They are the editorial work of the modern edition, whose rights are unresolved, so the extracted
text is stored ONLY in local files/tables (`release_status = edition_restricted`) and is NEVER
exported to the public dataset. It is NOT independent verification: the public `hadiths.grade*`
columns stay NULL and `verification_status` of hadiths is unchanged.

Outputs:
  data/knowledge/takhrij_hints_local.jsonl   (one line per footnote hint; local only)
  data/knowledge/takhrij_hints_summary.json  (local only)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OCR_DIR = ROOT / "data" / "raw" / "ocr"
KDIR = ROOT / "data" / "knowledge"

AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

# A footnote begins with (marker) + a grading word, citation verb, or cross-reference.
STARTERS = (
    "صحيح لغيره|صحيح|حسن لغيره|حسن|ضعيف جداً|ضعيف جدًا|ضعيف|موضوع|منكر|متروك|شاذ|"
    "أخرجه|أخرجه|أخرج|رواه|روى|ذكره|انظر|عزاه|عزا|أورده|أشار|ولم أقف|لم أقف|"
    "الحديث|في «|نحوه|مثله|أصله|تقدم|كذا|أيضاً|أيضا|قال|الترمذي|أبو داود|أبي داود|"
    "النسائي|ابن ماجه|أحمد|مالك|البخاري|مسلم|الدارمي|البيهقي|الطبراني|الحاكم|ابن حبان"
)
FOOTNOTE_RE = re.compile(r"\(\s*([0-9٠-٩]{1,3})\s*\)\s*(?=(?:" + STARTERS + r"))")
GRADE_RE = re.compile(
    r"^\s*(صحيح لغيره|صحيح|حسن لغيره|حسن|ضعيف جداً|ضعيف جدًا|ضعيف|موضوع|منكر|متروك|شاذ)\b")

# Book name patterns -> canonical book + entity id in the lexicon
BOOKS: list[tuple[str, re.Pattern[str], str | None]] = [
    ("صحيح البخاري", re.compile(r"البخاري"), "sahih_bukhari"),
    ("صحيح مسلم", re.compile(r"(?<!غير )مسلم(?!\s+بن)"), "sahih_muslim"),
    ("سنن أبي داود", re.compile(r"أبو داود|أبي داود|أبوداود"), "sunen_abi_dawud"),
    ("جامع الترمذي", re.compile(r"الترمذي"), "sunan_tirmidhi"),
    ("سنن النسائي", re.compile(r"النسائي"), "sunan_nasai"),
    ("سنن ابن ماجه", re.compile(r"ابن ماجه|ابن ماجه|ابن ماجة"), "sunan_ibn_majah"),
    ("مسند أحمد", re.compile(r"أحمد|أمام أحمد|الإمام أحمد"), "musnad_ahmad"),
    ("موطأ مالك", re.compile(r"مالك"), "muwatta"),
    ("سنن الدارمي", re.compile(r"الدارمي"), None),
    ("السنن الكبرى للبيهقي", re.compile(r"البيهقي"), None),
    ("المعجم للطبراني", re.compile(r"الطبراني"), None),
    ("المستدرك للحاكم", re.compile(r"الحاكم"), None),
    ("صحيح ابن حبان", re.compile(r"ابن حبان"), None),
    ("مصنف عبد الرزاق", re.compile(r"عبد الرزاق"), None),
    ("مصنف ابن أبي شيبة", re.compile(r"ابن أبي شيبة"), None),
    ("مسند أبي يعلى", re.compile(r"أبو يعلى|أبي يعلى"), None),
    ("سنن الدارقطني", re.compile(r"الدارقطني"), None),
    ("تاريخ بغداد للخطيب", re.compile(r"الخطيب"), None),
    ("مسند الشهاب للقضاعي", re.compile(r"القضاعي"), None),
    ("مسند الفردوس للديلمي", re.compile(r"الديلمي"), None),
    ("مسند البزار", re.compile(r"البزار"), None),
    ("سنن سعيد بن منصور", re.compile(r"سعيد بن منصور"), None),
]
NUM_AFTER_RE = re.compile(r"[\(（]\s*([0-9٠-٩]+(?:\s*[/،,]\s*[0-9٠-٩]+)*)\s*[\)）]")
FOOTER_RE = re.compile(r"(?:\s+(?:الطب النبوي|حرف\s+\S+))?\s*[0-9٠-٩]{1,3}\s*\.?\s*[﵀]?\s*$")


def norm_digits(s: str) -> str:
    return s.translate(AR_DIGITS)


def parse_books(body: str) -> list[dict[str, Any]]:
    found: list[tuple[int, str, str | None]] = []
    for canon, rx, eid in BOOKS:
        for m in rx.finditer(body):
            found.append((m.start(), canon, eid))
    found.sort(key=lambda x: x[0])
    # de-duplicate near-identical positions/name (e.g. "أحمد" and "الإمام أحمد")
    merged: list[tuple[int, str, str | None]] = []
    seen_names: dict[str, int] = {}
    for pos, canon, eid in found:
        if canon in seen_names and abs(pos - seen_names[canon]) < 30:
            continue
        seen_names.setdefault(canon, pos)
        merged.append((pos, canon, eid))
    out: list[dict[str, Any]] = []
    used: set[str] = set()
    for pos, canon, eid in merged:
        if canon in used:
            continue
        used.add(canon)
        window = body[pos:pos + 40]
        nm = NUM_AFTER_RE.search(window)
        number = norm_digits(nm.group(1)).strip() if nm else None
        out.append({"book": canon, "entity_id": eid, "number": number})
    return out


def parse_page(text: str, page: int) -> list[dict[str, Any]]:
    text = text.strip()
    if not text:
        return []
    matches = list(FOOTNOTE_RE.finditer(text))
    hints: list[dict[str, Any]] = []
    for idx, m in enumerate(matches):
        marker = norm_digits(m.group(1))
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        body = text[m.end():end].strip()
        # remove the next marker if it leaked at the end (it should not, since end is at its start)
        body = re.sub(r"\s*\(\s*[0-9٠-٩]{1,3}\s*\)\s*$", "", body).strip()
        # strip page footer (page number + running header), e.g. "حرف الحاء 427", "٣٩١", "197"
        body2 = FOOTER_RE.sub("", body).strip()
        if len(body2) >= 12:
            body = body2
        if len(body) < 8:
            continue
        grade = None
        gm = GRADE_RE.match(body)
        if gm:
            grade = gm.group(1)
        books = parse_books(body)
        numbers: list[str] = []
        for nm in NUM_AFTER_RE.finditer(body):
            for part in re.split(r"[/،,]", norm_digits(nm.group(1))):
                part = part.strip()
                if part and part not in numbers and len(part) <= 6:
                    numbers.append(part)
        hints.append({
            "page_number": page,
            "footnote_marker": marker,
            "hint_text": body,
            "grade_hint": grade,
            "books_mentioned": books,
            "numbers_mentioned": numbers[:12],
            "char_len": len(body),
        })
    return hints


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--show", type=int, default=0, help="print N sample hints")
    args = ap.parse_args()

    hadiths = [json.loads(l) for l in open(KDIR / "hadiths.jsonl", encoding="utf-8") if l.strip()]
    had_by_page: dict[int, list[dict[str, Any]]] = {}
    for h in hadiths:
        had_by_page.setdefault(h["page_number"], []).append(h)

    all_hints: list[dict[str, Any]] = []
    for p in range(1, 618):
        f = OCR_DIR / f"p{p:04d}.json"
        if not f.exists():
            continue
        rec = json.loads(f.read_text(encoding="utf-8"))
        text = rec.get("text") or ""
        if not text:
            continue
        page_hints = parse_page(text, p)
        for h in page_hints:
            marker = h["footnote_marker"]
            cands = [x for x in had_by_page.get(p, []) if norm_digits(str(x.get("footnote_marker") or "")).strip() == marker]
            had = cands[0] if len(cands) == 1 else None
            h2 = dict(h)
            h2["hadith_id"] = had["hadith_id"] if had else None
            h2["hadith_match"] = "page+footnote_marker" if had else ("ambiguous_marker" if len(cands) > 1 else "unmatched_marker")
            h2["source"] = "edition_footnote_ocr"
            h2["verification_status"] = "editor_footnote_extracted_not_independently_verified"
            h2["release_status"] = "edition_restricted"
            h2["note"] = ("تخريج/حكم المحقق أو من نقل عنه في حاشية الطبعة، مستخرج آلياً من OCR؛ لم يُتحقق منه مستقلاً ولا يجوز نشره ضمن البيانات العامة أو اعتباره حكماً معتمداً.")
            h2["confidence"] = 0.8 if h2["hadith_match"] == "page+footnote_marker" else 0.55
            all_hints.append(h2)

    for i, h in enumerate(all_hints, 1):
        h["hint_id"] = f"tkh-{i:05d}"

    matched = [h for h in all_hints if h["hadith_id"]]
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "OCR text of the edition's footnotes (data/raw/ocr) — LOCAL ONLY, edition rights unresolved",
        "hints_total": len(all_hints),
        "pages_with_hints": len({h["page_number"] for h in all_hints}),
        "linked_to_hadith": len(matched),
        "hadiths_with_linked_hint": len({h["hadith_id"] for h in matched}),
        "hadiths_total": len(hadiths),
        "unmatched_hints": len(all_hints) - len(matched),
        "with_grade_hint": sum(1 for h in all_hints if h.get("grade_hint")),
        "grade_hint_counts": dict(Counter(h["grade_hint"] for h in all_hints if h.get("grade_hint")).most_common()),
        "books_mentioned_counts": dict(Counter(b["book"] for h in all_hints for b in h["books_mentioned"]).most_common(15)),
        "policy_note": "هذه البيانات محلية فقط (release_status=edition_restricted) ولا تُصدَّر إلى data/exports/public أو القاعدة العامة؛ حقول grade في جدول hadiths تبقى فارغة ولا تُعد هذه الحواشي تخريجاً خارجياً متحققاً.",
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if args.show:
        for h in all_hints[: args.show]:
            print(f"[{h['hint_id']}] p{h['page_number']} ({h['footnote_marker']}) hadith={h['hadith_id']} grade={h['grade_hint']} books={[(b['book'], b['number']) for b in h['books_mentioned']]}")
            print("   ", h["hint_text"][:240])
    if not args.dry_run:
        with open(KDIR / "takhrij_hints_local.jsonl", "w", encoding="utf-8") as fh:
            for h in all_hints:
                fh.write(json.dumps(h, ensure_ascii=False) + "\n")
        (KDIR / "takhrij_hints_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
