---
name: SQLite Database Engineering
description: بناء قاعدة SQLite مترابطة للطب النبوي مع مفاتيح أجنبية وفهارس وتصدير متعدد الصيغ وفحوص سلامة
---

# SQLite Database Engineering

## متى تُستخدم
لبناء `data/database/pmkb.sqlite` أو تعديل المخطط أو التصدير.

## المدخلات
- المخطط: `schemas/sqlite_schema.sql`.
- البيانات: `data/processed/*`, `data/knowledge/*`, `data/images/manifest.json`, `config/sources/sources.json`.

## الخطوات
1. أمر البناء: `python -m pmkb build-db --db data/database/pmkb.sqlite` (يحذف القاعدة القديمة ويعيد البناء من الصفر).
2. تحقق: `PRAGMA integrity_check; PRAGMA foreign_key_check;` ثم `python -m pmkb validate`.
3. التصدير: `python -m pmkb export --formats json,jsonl,csv,parquet` → `data/exports/all/` (كامل محلياً) ثم `python -m pmkb export --public-only` → `data/exports/public/`.
4. حدّث `docs/data-model/README.md` عند أي تغيير في الأعمدة.

## الجداول الأساسية
`books, editions, pages, chapters, sections, passages, categories, entities, entity_aliases, entity_mentions, plants, foods, beverages, diseases, remedies, recipes, recipe_ingredients, claims, claim_entities, hadiths, quran_references, citations, external_sources, images, entity_images, relations, safety_notes, quality_reviews, knowledge_cards, card_passages, ocr_pages, ocr_quality, search_docs` (+ FTS5 `search_fts`).

## قواعد التصميم
- SQLite مصدر الحقيقة المحلي، والتصدير (JSON/JSONL/CSV/Parquet) يجعل البيانات مستقلة عن أي لغة/إطار.
- كل جدول معرفي مرتبط بالصفحة/المقطع المصدر؛ لا حقول «تقديرية» بلا مصدر.
- النطاق العام (`public`) يستبعد صفحات 1-10، 599-617، والصور غير المرخصة، عبر `release_status` لا بحذف السجلات من القاعدة المحلية.
- لا تُدرج بيانات اختبار أو أسئلة وأجوبة داخل القاعدة.

## فحوص الجودة
- لا انتهاكات مفاتيح أجنبية، لا سجلات يتيمة (انظر `validate.py`).
- لا تكرار في `passages(text,page)`, `entities.name_ar`, `entity_aliases.alias_search`.
- اختبار استيراد: `tests/test_database.py` + أمثلة `examples/`.

## مثال استعلام
```sql
SELECT e.name_ar, c.claim_text, c.source_page
FROM entities e
JOIN claim_entities ce ON ce.entity_id = e.entity_id
JOIN claims c ON c.claim_id = ce.claim_id
WHERE e.entity_id = 'black_seed' AND c.claim_type = 'author_statement'
LIMIT 5;
```

## ملفات ذات صلة
`src/pmkb/db.py`, `src/pmkb/export.py`, `docs/data-model/README.md`, `docs/integration/`
