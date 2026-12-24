---
name: Image Licensing and Attribution
description: التحقق من تراخيص الصور وتسجيل المصدر والمؤلف والنسبة، ومنع نشر أي صورة مجهولة أو محمية
---

# Image Licensing & Attribution

## متى تُستخدم
قبل إدراج أي صورة في المستودع أو التصدير العام.

## الخطوات
1. جلب الصور من مصدر API (Openverse افتراضياً؛ Wikimedia Commons عند توفر الحصة) بـ `User-Agent` واضح:
   `python scripts/fetch_openverse_images.py --only ginger,black_seed --sleep 2.5`
   ملاحظة: Commons وOpenverse يطبقان تحديد معدل (HTTP 429)؛ استخدم مهلة بين الطلبات وتابع السجل. عند 429 المتكرر توقف وأعد المحاولة لاحقاً — لا تستبدل بصور مجهولة الترخيص.
2. السكربت يقبل فقط: Public Domain، CC0، CC BY، CC BY-SA (ويرفض NC/ND/مجهول).
3. يحفظ لكل صورة: `source_url` (الملف المصغر)، `source_page_url` (صفحة الملف)، `author`، `license`، `license_url`، `attribution_text`، `retrieved_at`، `scientific_name`، `verification_notes`.
4. `python -m pmkb images` يدمج `external_manifest.json` + صور الكتاب في `data/images/manifest.json`؛ وأي صورة `publishable` تنقصها بيانات ترخيص تُحوَّل تلقائياً إلى `needs_review`.
5. انقل بيانات الصور المنشورة إلى `ATTRIBUTION.md`.

## معايير القبول للنشر العام
- `publication_status = publishable` + ترخيص صريح + رابط مصدر + نسبة + ملف موجود.
- CC BY-SA: تذكر النسبة والترخيص ورابطه؛ العمل المشتق يلتزم بالمشاركة بالمثل حيث ينطبق.
- صور الكتاب المصورة (`book_scan_photo`, `book_scan_crop`) تبقى `needs_review` ولا تُصدَّر عاماً دون إذن حقوقي.

## ممنوع
- «الصور المتاحة على الإنترنت» بلا ترخيص، الصور مجهولة المؤلف/الترخيص، رفع PDF أو صور الطبعة الأصلية.
- نسبة صورة لنبات لم تتحقق هويته.

## فحوص الجودة
- `validate`: `images_publishable_have_license`, `image_files_exist`, `public_images_licensed`.
- مراجعة عشوائية 5 صور: هل رابط المصدر يفتح صفحة الملف؟ هل الترخيص مكتوب صحيح؟

## ملفات ذات صلة
`scripts/fetch_openverse_images.py`, `src/pmkb/images.py`, `scripts/build_attribution.py`, `ATTRIBUTION.md`, `THIRD_PARTY_NOTICES.md`
