---
name: Classical Arabic Text Extraction
description: استخراج محتوى الكتب العربية التراثية بطبقات (خام/منظّم/معرفة) مع الحفاظ على الصفحات والفصول والحواشي
---

# Classical Arabic Text Extraction

## متى تُستخدم
عند تحويل OCR/النص الخام لكتاب تراثي إلى نص منظم ومقاطع قابلة للاسترجاع.

## المدخلات
- `data/raw/ocr/pNNNN.json` (نص الصفحات).
- `data/raw/inspection.json` (الفهرس المدمج، إن وُجد).

## الخطوات
1. `python -m pmkb structure`: يبني الفصول (TOC مستوى 1-2) والأقسام (مستوى ≥3) مع `page_start/page_end` و`heading_match_score` (تحقق العنوان من OCR) ويربط كل صفحة بسياقها.
2. يزيل أسطر أرقام الصفحات المستقلة فقط، يحافظ على الفقرات، ويقسّم إلى مقاطع `psg-NNNNN` (≤1800 حرفاً، لا يقسم الفقرة إلا عند حد جملة).
3. ينتج `data/processed/{structure.json, passages.jsonl, pages_text.jsonl}` و`data/review/heading_verification.json`.
4. راجع العناوين غير المتحققة (`heading_verified=false`): قد تكون OCR شوّه العنوان أو الفهرس المدمج يشير لصفحة خاطئة.

## معايير الإخراج
- كل مقطع له: `passage_id`, `page_number`, `chapter_id`, `section_id`, `order_index`, `text`, `text_search`, `release_status`.
- النص الأصلي يبقى في `data/raw/ocr/` ولا يُستبدل أبداً بالمنظم.
- الحواشي تبقى داخل نص الصفحة كما استخرجها OCR؛ لا تُحذف ولا تُدمج في المتن قسراً.

## فحوص الجودة
- مجموع مقاطع الصفحة لا يفقد نصاً: قارن `pages_text` مع `ocr.text` بعد التنظيف.
- لا مقطع يتجاوز الحد الأقصى إلا لضرورة، ولا مقطع بلا صفحة.
- الصفحات ذات النص القصير/الفارغ مسجلة وليست مفقودة.

## مثال
```bash
python -m pmkb structure
# {"chapter_count": 20, "section_count": 290, "passage_count": ..., "passages_public": ...}
```

## ملفات ذات صلة
`src/pmkb/structure.py`, `docs/extraction/structure.md`
