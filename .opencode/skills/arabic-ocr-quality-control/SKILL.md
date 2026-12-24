---
name: Arabic OCR Quality Control
description: تشغيل OCR عربي محلي (Nuqta) وتقييم جودته آلياً وبناء قائمة مراجعة بشرية بأولويات
---

# Arabic OCR Quality Control

## متى تُستخدم
بعد `inspect` لكل صفحة تحتاج OCR، وعند إعادة معالجة صفحات محددة.

## المدخلات
- `data/raw/inspection.json`، إعدادات OCR في `config/pipeline/pipeline.json`.
- محرك مفضل: `nuqta` (Nuqta-Arabic-OCR 0.8B GGUF عبر `llama-server`)، بديل: `tesseract`، وللـ PDF النصي: `text`.

## الخطوات
1. تأكد من وجود `tools/llama.cpp/llama-server.exe` وملفات `tools/models/nuqta/*.gguf` (لا تُرفع للمستودع).
2. `python -m pmkb ocr --workers 4` (أو `--pages 13,56,491` أو `--force`).
3. راقب `data/raw/ocr/_summary.json` و`_run_log.jsonl`؛ كل صفحة تُحفظ في `pNNNN.json` (قابل للاستكمال).
4. `python -m pmkb quality-assess` → `data/processed/page_quality.json` + `data/review/ocr_review_queue.json`.
5. راجع الصفحات ذات `review_priority=high`: أعد تشغيلها `--force`، أو سجّل سبب الاستثناء (صفحة فوتوغرافية، صفحة فاصلة، صفحة فارغة).

## معايير الإخراج
- لكل صفحة سجل OCR يحتوي `engine`, `model`, `text`, `text_chars`, `arabic_words`, `elapsed_s`, `error` إن وجد.
- لا صفحة بلا سجل؛ الصفحات الفاشلة تظهر صريحة في التقرير.

## فحوص الجودة
- لا تعتمد على «نجاح التشغيل»: افحص طول النص مقابل الصفحات المجاورة، نسبة العربية، التكرار، وإغلاق ﴿﴾ و«».
- الصفحات الفوتوغرافية كاملة الصفحة (نص≈0 + مساحة ألوان كبيرة) تُصنّف `photo_plate` وليست فشلاً.
- النص المشكول يجب أن يبقى مشكولاً؛ لا تقارن الجودة بعدد الأحرف وحده.

## مثال
```bash
python -m pmkb ocr --pages 13,56 --workers 2 --force
python -m pmkb quality-assess
```

## ملفات ذات صلة
`src/pmkb/ocr.py`, `src/pmkb/quality.py`, `docs/extraction/ocr-evaluation.md`, `tools/README.md`
