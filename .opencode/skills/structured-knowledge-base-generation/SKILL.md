---
name: Structured Knowledge Base Generation
description: توليد بطاقات معرفية اقتباسية وملفات JSON/JSONL منظمة من المخرجات المستخرجة دون إضافة معلومات من خارج المصدر
---

# Structured Knowledge Base Generation

## متى تُستخدم
بعد `extract` لإنتاج بطاقات العناصر وملفات المعرفة الجاهزة للاستيراد.

## المدخلات
`data/knowledge/{entities,mentions,claims,hadiths,quran_references,recipes,safety_notes,relations}.jsonl`.

## الخطوات
1. `python -m pmkb knowledge` → `data/knowledge/cards.json` و`cards.jsonl` و`cards_summary.json`.
2. راجع حقول كل بطاقة: `summary_ar`, `what_the_book_says`, `usage_methods_in_book`, `dosage_in_book`, `warnings_in_book`, `modern_safety_notes`, `source_passage_ids`, `card_confidence`, `review_flags`.
3. تابع المخرجات في `build-db` (جداول `knowledge_cards`, `card_passages`).

## قواعد البطاقة
- **الخلاصة اقتباس** من جمل المصدر التي تذكر العنصر (مرتبة بحسب صلتها بقسم العنصر)؛ لا صياغة إنشائية ولا تعريفات عامة.
- **طريقة الاستعمال/المقدار/التحذير**: جمل منقولة حرفياً مع `passage_id` ورقم الصفحة.
- **التنبيهات الحديثة** (`modern_safety_notes`) منفصلة بمصدر `project_curation` و`modern_evidence_status=not_reviewed`.
- العناصر التي لم تُذكر في النص لا تحصل على بطاقة (تبقى في `lexicon_unmatched.json`).
- `card_confidence` إرشادية (عدد الذكر + وجود قسم خاص + تعدد المقاطع) وليست حكماً على الصحة.

## معايير الإخراج
- لكل بطاقة: `card_id`, `entity_id`, `title`, `category`, `aliases`, `summary_ar`, `source_passage_ids`, `card_confidence`, `verification_status=extractive_unreviewed`, `release_status`.
- JSON صالح UTF-8؛ لا حقول فارغة تُخفي نقص البيانات (null مسموح).

## فحوص الجودة
- `validate`: كل بطاقة لها مصدر (card_passages)، ولا بطاقة بلا كيان.
- عيّنة 20 بطاقة: هل الخلاصة جملة فعلية من الكتاب؟ هل المقدار موجود في النص؟
- البطاقات ذات `few_mentions` أو `no_dedicated_section` تُعرض للمراجعة البشرية.

## مثال
بطاقة «الحبة السوداء»: summary من جملة في قسمها، usage من جملة «يؤخذ…»، dosage فقط إذا ورد وزن/عدد، warnings من جمل التحذير، مع أرقام الصفحات.

## ملفات ذات صلة
`src/pmkb/knowledge.py`, `schemas/`, `docs/data-model/README.md`
