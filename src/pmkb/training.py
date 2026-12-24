"""Stage 18b: grounded training-ready dataset derived deterministically from extracted records.

No LLM generation, no invented answers: every answer is an extractive quote or a lookup
derived from the book records, with explicit source provenance. Synthetic examples are
never included. Splits are grouped by page to prevent leakage.
"""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import config

TYPE_LABELS = {
    "plant": "نبات", "food": "غذاء", "beverage": "مشروب", "oil": "زيت أو دهن", "substance": "مادة طبيعية",
    "mineral": "معدن أو ملح", "animal_product": "منتج حيواني", "animal": "حيوان", "disease": "مرض",
    "symptom": "عرض", "method": "طريقة علاج", "body_part": "عضو", "person": "عَلَم", "book": "كتاب",
}


def _read_jsonl(p: Path) -> list[dict[str, Any]]:
    if not p.exists():
        return []
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def split_for_page(page: int) -> str:
    m = page % 10
    if m == 0:
        return "test"
    if m == 1:
        return "val"
    return "train"


def build_training_set() -> dict[str, Any]:
    book = config.load_book()["book"]
    kdir = config.path("data", "knowledge")
    ents = {e["entity_id"]: e for e in json.loads((kdir / "entities.json").read_text(encoding="utf-8"))["entities"]}
    cards = json.loads((kdir / "cards.json").read_text(encoding="utf-8"))["cards"]
    passages = {p["passage_id"]: p for p in _read_jsonl(config.path("data", "processed", "passages.jsonl"))}
    sections = json.loads(config.path("data", "processed", "structure.json").read_text(encoding="utf-8"))["sections"]
    quran = _read_jsonl(kdir / "quran_references.jsonl")

    items: list[dict[str, Any]] = []
    n = 0

    def add(task: str, q: str, a: str, page: int, passage_ids: list[str], evidence: str, confidence: float = 1.0) -> None:
        nonlocal n
        n += 1
        items.append({
            "id": f"qa-{n:05d}", "task_type": task, "question_ar": q, "answer_ar": a,
            "answer_is_extractive": True, "evidence_text": evidence,
            "source": {"book_id": book["id"], "page": page, "passage_ids": passage_ids,
                       "passage_id": passage_ids[0] if passage_ids else None},
            "provenance": "deterministic_derivation_from_extracted_records_v1",
            "verification_status": "grounded_in_extracted_text_unreviewed",
            "confidence": confidence,
            "split": split_for_page(page),
        })

    # 1-4: entity cards (public pages only for a publishable dataset by default)
    for c in cards:
        if c.get("release_status") != "public":
            continue
        pg = min(c["pages"]) if c.get("pages") else None
        if not pg or not (11 <= pg <= 598):
            continue
        e = ents.get(c["entity_id"], {})
        # A card's card pages are already public-scope (knowledge.py); filter again defensively.
        pages = [x for x in (e.get("pages") or []) if 11 <= x <= 598] or [x for x in (c.get("pages") or []) if 11 <= x <= 598]
        if pages:
            add("entity_pages_lookup",
                f"في أي صفحات ورد ذكر {c['title']} في كتاب الطب النبوي؟",
                "ورد ذكره في الصفحات: " + "، ".join(str(x) for x in pages[:15]) + (" …" if len(pages) > 15 else "") + ".",
                pages[0], c.get("source_passage_ids", [])[:1],
                " | ".join(c.get("summary_source_passage_ids", [])[:1]), 0.95)
        add("entity_category",
            f"كيف صُنِّف {c['title']} في موسوعة الطب النبوي الرقمية؟",
            f"{c.get('category_name_ar') or c.get('category_id')} ({TYPE_LABELS.get(c.get('entity_type'), c.get('entity_type'))}).",
            pg, c.get("source_passage_ids", [])[:1], "", 0.9)
        if c.get("summary_ar"):
            add("entity_summary",
                f"ما خلاصة ما ورد في الكتاب عن {c['title']}؟",
                c["summary_ar"], pg, c.get("summary_source_passage_ids", [])[:2],
                c["summary_ar"], 0.85)
        for u in c.get("usage_methods_in_book", [])[:2]:
            add("entity_usage",
                f"ما طريقة الاستعمال التي ذُكرت في الكتاب بخصوص {c['title']}؟",
                u["text"], u["page"], [u["passage_id"]], u["text"], 0.8)
        for d in c.get("dosage_in_book", [])[:2]:
            add("entity_dosage",
                f"ما المقدار أو الكمية المذكورة في الكتاب بخصوص {c['title']}؟",
                d["text"], d["page"], [d["passage_id"]], d["text"], 0.8)
        for w in c.get("warnings_in_book", [])[:1]:
            add("entity_book_warning",
                f"ما التحذير أو الضرر الذي ذكره الكتاب بخصوص {c['title']}؟",
                w["text"], w["page"], [w["passage_id"]], w["text"], 0.75)
    # 5: Quran references extracted from public pages
    for q in quran:
        if not (11 <= q["page_number"] <= 598):
            continue
        if not (q.get("surah_name") and q.get("ayah")):
            continue
        ref = f"[{q['surah_name']}: {q['ayah']}]"
        add("quran_reference",
            f"ما نص الآية القرآنية الواردة في الصفحة {q['page_number']} من الكتاب مع الإشارة إلى السورة ورقم الآية؟",
            f"﴿{q['verse_text']}﴾ {ref}", q["page_number"], [q["passage_id"]], q["verse_text"], 0.85)
    # 6: section start pages
    for s in sections:
        if s["level"] == 3 and 11 <= s["page_start"] <= 598:
            add("section_start_page",
                f"في أي صفحة يبدأ قسم «{s['title']}» في الطبعة المصورة من كتاب الطب النبوي؟",
                f"يبدأ في الصفحة {s['page_start']} من ترقيم PDF.", s["page_start"], [], "", 0.9)

    out_dir = config.path("data", "exports", "training")
    out_dir.mkdir(parents=True, exist_ok=True)
    by_split: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for it in items:
        by_split[it["split"]].append(it)
    for split in ("train", "val", "test"):
        with open(out_dir / f"{split}.jsonl", "w", encoding="utf-8") as fh:
            for it in by_split.get(split, []):
                fh.write(json.dumps(it, ensure_ascii=False) + "\n")
    with open(out_dir / "qa_all.jsonl", "w", encoding="utf-8") as fh:
        for it in items:
            fh.write(json.dumps(it, ensure_ascii=False) + "\n")
    stats = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "total": len(items), "splits": {k: len(v) for k, v in by_split.items()},
        "task_types": {t: sum(1 for i in items if i["task_type"] == t) for t in sorted({i["task_type"] for i in items})},
        "pages_covered": len({i["source"]["page"] for i in items}),
        "note": "بيانات مستخرجة حتمياً من سجلات الكتاب (اقتباسات وبحوث صفحات)؛ ليست توليداً لغوياً ولا تتضمن أحكاماً على الأحاديث أو معلومات طبية حديثة.",
    }
    (out_dir / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    card_md = f"""# بطاقة مجموعة التدريب (Training Dataset Card)

- **المصدر:** كتاب «الطب النبوي» لابن قيم الجوزية — النص المستخرج آلياً من الطبعة المصورة.
- **طريقة الإنشاء:** اشتقاق حتمي (deterministic) من السجلات المستخرجة: بطاقات العناصر، مراجع الآيات، وأسماء الأقسام. لا يوجد توليد حر من نموذج لغوي ولا أمثلة اصطناعية.
- **الإجمالي:** {len(items)} مثالاً — train: {stats['splits'].get('train', 0)} | val: {stats['splits'].get('val', 0)} | test: {stats['splits'].get('test', 0)}.
- **التقسيم:** حسب رقم الصفحة (page % 10) لمنع تسرب المقاطع بين المجموعات.
- **الحقول:** `question_ar`, `answer_ar`, `evidence_text`, `source.book_id`, `source.page`, `source.passage_ids`, `task_type`, `confidence`, `verification_status`.
- **حدود الاستخدام:** الإجابات اقتباسات من نص الكتاب أو استعلامات صفحات؛ لا تحتوي المجموعة على تخريج أحاديث ولا أحكام طبية حديثة. أي استخدام طبي يتطلب مراجعة مختص.
- **النطاق والحقوق:** الإجمالي {len(items)} مثالاً من الصفحات 11–598 فقط. حواشي المحقق التحريرية مفصولة عن المتن ومستبعدة، ومقدمات الطبعة (1–10) والفهرس (599–617) غير مشمولة. النص التراثي في الملك العام والبيانات المنظمة بإعداد المشروع تحت CC BY 4.0.
"""
    (out_dir / "DATASET_CARD.md").write_text(card_md, encoding="utf-8")
    return stats
