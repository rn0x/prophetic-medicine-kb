---
name: Arabic Search and Indexing
description: فهرسة وبحث عربي يتحمل اختلافات الإملاء والتشكيل والهمزات مع بحث جزئي داخل الكلمة ووصول من العنصر إلى مصادره
---

# Arabic Search & Indexing

## متى تُستخدم
عند الاستعلام عن العناصر أو المقاطع أو الأحاديث، أو إضافة واجهة بحث.

## المدخلات
- جدول `search_docs` (kind, ref_id, title, body, body_norm, release_status) و`search_fts` (FTS5, unicode61).
- التطبيع من `src/pmkb/normalize.py::normalize_arabic_search`.

## الخطوات
1. `search_docs` يُملأ في `build-db` بأنواع: `entity`, `card`, `passage`, `hadith` (النص الأصلي في `body`، المطبع في `body_norm`).
2. `search_fts` فهرس FTS5 خارجي المحتوى؛ الاستعلام يُبنى ببادئات `"كلمة"*` مع AND.
3. `src/pmkb/search.py::search` يجرّب FTS ثم يكمل بـ `LIKE '%…%'` على `body_norm` للبحث داخل الكلمة (substring).
4. `get_entity(entity_id)` يعيد العنصر + الأسماء البديلة + البطاقة + الصور + المقاطع المصدرية.

## اختبارات القبول
```bash
python -m pmkb search "الحبة السوداء" --limit 5
python -m pmkb search "الحبه السوداء"      # بدون همزة/تاء مربوطة
python -m pmkb search "التلبينه"
```
- يجب أن تُطابق الصيغ الإملائية المختلفة نفس المستندات.
- يجب أن تعمل الاستعلامات الجزئية («سوداء» داخل «السوداء»).
- لا يتغير النص المعروض (`body`) بالتطبيع.

## قواعد
- لا تستخدم التطبيع على النص المخزن الأصلي؛ فقط على `*_norm` و`*_search`.
- نتائج البحث لا تُقدَّم كأحكام طبية؛ أرفق دائماً `passage_id`/`page` لعرض المصدر.

## فحوص الجودة
- `tests/test_search.py`: 8 استعلامات عربية حقيقية + اختلافات إملائية + بحث جزئي.
- `validate`: فحص `arabic_search_works`.

## ملفات ذات صلة
`src/pmkb/search.py`, `src/pmkb/export.py`, `examples/python/search.py`
