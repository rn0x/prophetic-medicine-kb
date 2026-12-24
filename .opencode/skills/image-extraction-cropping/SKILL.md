---
name: Image Extraction and Cropping
description: اكتشاف الصور واللوحات والزخارف في صفحات PDF المصورة وقصّها وحفظ بياناتها الوصفية دون تشويه
---

# Image Extraction & Cropping

## متى تُستخدم
لاستخراج الصور الأصلية أو المناطق المصورة من ملف PDF (كتب مصورة/مطبوعة).

## المدخلات
- ملف PDF + إعدادات `config/pipeline/pipeline.json`.
- `src/pmkb/images.py`.

## الخطوات
1. `python -m pmkb images` (أو `--pages 38-42`) → يحلل الصفحات ويكتب:
   - `data/images/book/pNNNN_plate.jpg`: صفحة فوتوغرافية كاملة (نص OCR < 90 حرفاً + نسبة ألوان > 0.30) مقصوصة على حدود المحتوى المصور.
   - `data/images/book/pNNNN_rNN.jpg`: مناطق ملونة/زخرفية (شارات «فصل»، زخارف) كمقترحات.
   - `data/images/book_candidates.json` + تحديث `data/images/manifest.json`.
2. كل مرشح يحمل: `image_id`, `page_number`, `bbox` [x0,y0,x1,y1] بالإحداثيات الأصلية للصورة، `width`, `height`, `crop_method`, `review_status=needs_human_review`, `publication_status=needs_review`.
3. راجع العينات بصرياً (مثل ص40: لوحة أعشاب كاملة الصفحة) — لا تفترض أن كل منطقة ملونة صورة عنصر طبي.

## قواعد
- استخدم الصورة المضمنة بدقتها الأصلية (لا recompress مفرط، JPEG q≥88).
- لا تقص داخل حدود العنصر ولا تمدد الأبعاد أو تغيّر نسبها.
- صور الطبعة/اللوحات الفوتوغرافية حقوقها غير محسومة → `publication_status=needs_review` ولا تدخل التصدير العام.
- ميّز دائماً بين «صورة العنصر» و«زخرفة الطبعة»؛ لا تربط الزخارف بكيان طبي.

## معايير الإخراج
- ملف صورة فعلي + سجل manifest مكتمل + bbox.
- تقرير: عدد الصفحات المفحوصة، الصور الفوتوغرافية، المقترحات الزخرفية.

## فحوص الجودة
- فتح كل صورة والتأكد من عدم اقتطاع جزء مؤثر أو تضمين نص/إطار لا علاقة له.
- `manifest.json` صالح، وكل `file_path` موجود.

## ملفات ذات صلة
`src/pmkb/images.py`, `data/images/manifest.json`, `docs/extraction/images.md`
