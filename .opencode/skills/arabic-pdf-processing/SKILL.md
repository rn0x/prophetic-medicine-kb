---
name: Arabic PDF Processing
description: فحص كتب PDF العربية (نصية أو مصورة) وإنتاج جرد صفحات وفهرس وبنية قابلة للمعالجة
---

# Arabic PDF Processing

## متى تُستخدم
عند إدخال كتاب PDF عربي جديد (مصوّر أو ذي طبقة نصية) قبل أي OCR أو استخراج.

## المدخلات
- ملف PDF + تعريف الكتاب في `config/book.json` (المسار، العنوان، المؤلف، الصفحات، الحقوق).
- إعدادات `config/pipeline/pipeline.json` → `pdf`.

## الخطوات
1. ضع الملف في `data/input/` أو اضبط `source_pdf.path` (أو `PMKB_PDF`).
2. `python -m pmkb inspect` → ينتج `data/raw/inspection.json` و`data/raw/pages.json`.
3. راجع: عدد الصفحات، SHA256، هل توجد طبقة نصية (`pages_text_layer`)، عدد صور كل صفحة، هل يوجد فهرس مدمج (`toc`) ومستوياته.
4. صنّف الصفحات: `text_layer` / `text_layer+images` / `sparse_text` / `image_only` / `blank`؛ الصفحات المحتاجة OCR تُعالج في المرحلة التالية.
5. سجّل الصفحات ذات الخصائص الخاصة (غلاف، فهارس، صفحات فوتوغرافية كاملة، صفحات فارغة).

## معايير الإخراج
- كل صفحة مسجلة برقمها وأبعادها ونوعها وعدد صورها.
- الفهرس المدمج (إن وجد) محفوظ كمستويات/عناوين/صفحات بداية.
- بصمة SHA256 مطابقة لملف الإدخال.

## فحوص الجودة
- `page_count` يطابق عدد صفحات الملف فعلياً.
- لا صفحة بلا `page_type`؛ الصفحات الفارغة ليست أخطاء.
- إذا كان الفهرس المدمج ناقصاً أو غائباً، وثّق ذلك (سيُستخرج الهيكل من العناوين لاحقاً).

## مثال
```bash
python -m pmkb inspect
# PDF: ... | Pages: 617 | text layer: 0 | need OCR: 617 | with images: 617
# Embedded TOC entries: 310 levels={'1': 1, '2': 19, '3': 136, '4': 124, '5': 30}
```

## ملفات ذات صلة
`src/pmkb/pdf_inspect.py`, `src/pmkb/config.py`, `docs/extraction/pdf-inspection.md`
