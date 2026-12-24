# دليل المراجعة البشرية (Human Review Guide)

الاستخراج آلي بالكامل؛ هذه الملفات هي طوابير المراجعة. أي تصحيح يُسجَّل ثم تُعاد المراحل المتأثرة (`extract`/`knowledge`/`build-db`/`export`/`validate`).

## 1. جودة OCR
- الملفات: `data/review/ocr_review_queue.json` (مرتب بالأولوية)، `data/processed/page_quality.json`.
- لكل صفحة: `flags`, `heuristic_quality_score`, `review_priority`.
- الإجراء: افتح الصفحة في PDF وقارنها بنص `data/raw/ocr/pNNNN.json`.
  - صفحة فوتوغرافية (نص≈0 + ألوان) → ليست خطأً؛ وسم `photo_plate` (يكتشفها `images`).
  - صفحة فاصلة/عنوان قصير → طبيعي.
  - خطأ حقيقي → أعد التشغيل `python -m pmkb ocr --pages N --force`، وإن تكرر سجّل الملاحظة في `data/review/ocr_notes.json`.

## 2. العناوين
- `data/review/heading_verification.json`: العناوين التي لم تتطابق مع OCR صفحة بدايتها (`heading_match_score < 0.62`).
- غالباً سببها أن نص الصفحة لا يتضمن العنوان حرفياً أو أن الفهرس يشير لصفحة تالية. صحّح `page_start` في مرحلة `structure` (عبر تعديل الفهرس/الإعداد) لا في النص.

## 3. الادعاءات منخفضة الثقة
- `data/review/claims_low_confidence.jsonl`: جمل `quoted_other`/`author_statement` بثقة < 0.6 أو موسومة `attribution_unclear`.
- راجع نسبة الجملة: هل هي حديث؟ قول عالم؟ تجربة؟ ثم صحّح `claim_type`/`attributed_to`. **لا تُحوّل كلام المؤلف إلى حديث** إلا بنص صريح.

## 4. الأحاديث
- `data/review/hadiths_pending_takhrij.jsonl`: كل الأحاديث المستخرجة.
- تحقق أولاً من صحة الاستخراج (هل النص بين «» هو المتن فعلاً؟)، ثم اتبع `docs/citations/takhrij-workflow.md`.

## 5. الوصفات المرشحة
- `data/review/recipes_candidates.json`: إما صيغ رقية مكتوبة من عناوين «كتاب لـ…» أو جمل بمقدار + فعل تحضير.
- راجع: هل النص وصفة فعلية؟ هل المقادير صحيحة؟ لا تُضف مقداراً غير موجود.

## 6. العناصر الملتبسة
- `data/knowledge/lexicon_unmatched.json`: عناصر في المعجم بلا ذكر مطابق (قد يكون خطأ OCR أو اسماً نادراً).
- البطاقات ذات `review_flags`: `few_mentions`, `no_dedicated_section`, `scientific_identification_not_final` تحتاج تدقيقاً بشرياً.

## 7. الصور
- `data/images/manifest.json`: صور `needs_review` (صور/زخارف الطبعة) لا تُنشر. الصور الخارجية `publishable`: تحقق من ملاءمة الصورة للعنصر قبل اعتمادها «معتمدة الهوية».
- أي إضافة صورة تتطلب `source_url`, `author`, `license`, `license_url`, `attribution_text`.

## 8. بعد المراجعة
```bash
python -m pmkb extract && python -m pmkb knowledge && python -m pmkb build-db
python -m pmkb export --formats json,jsonl,csv,parquet
python -m pmkb rag && python -m pmkb training-set && python -m pmkb validate
python scripts/build_attribution.py && python scripts/fill_readmes.py
```
