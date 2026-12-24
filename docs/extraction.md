# استخراج النص والبنية (Extraction Notes)

## 1. فحص PDF — `data/raw/inspection.json`
- 617 صفحة، كلها صور JPEG (بلا طبقة نصية) → 617 صفحة تحتاج OCR.
- الفهرس المدمج: 310 مدخلاً (مستوى 1: 1، مستوى 2: 19 «فصل»، مستوى 3: 136، مستوى 4: 124، مستوى 5: 30).
- الملف الثاني المكتشف في مجلد العمل (`كتاب مختصر الطب النبوي.pdf`، 82 صفحة، له طبقة نصية لكن برموز مشوهة) **كتاب مختلف** (مختصر من زاد المعاد) ولم يُدمج مع الكتاب الأساسي؛ مسجل في `config/book.json → second_source`.

## 2. OCR — `src/pmkb/ocr.py`
- لكل صفحة: استخراج الصورة المضمنة بدقتها الأصلية، تحجيم إلى ~2.4 ميغابكسل (حجم إدخال Nuqta الموصى به).
- الخادم المحلي: `llama-server -m nuqta-ocr-0.8b-Q8_0.gguf --mmproj nuqta-ocr-0.8b-mmproj-f16.gguf -c 32768 --parallel 4 --image-max-tokens 4096 --temp 0`.
- إخراج كل صفحة: `data/raw/ocr/pNNNN.json` = {page_number, engine, model, text, text_chars, arabic_words, arabic_ratio, elapsed_s, error, attempts, created_at}.
- الاستكمال: الصفحات المكتملة تُتجاوز تلقائياً؛ `--force` لإعادة المعالجة؛ `--pages` لنطاق محدد.

## 3. جودة OCR — `src/pmkb/quality.py`
لا يُصدر Nuqta ثقة كلمة؛ لذلك تُحسب مؤشرات افتراضية لكل صفحة:
- `text_chars`, `arabic_ratio`, `neighbor_median_chars` (وسيط الصفحات المجاورة)، `repeated_ngram_max`, `repeated_line_max`.
- أعلام: `short_text`, `short_vs_neighbors`, `long_vs_neighbors`, `low_arabic_ratio`, `repeated_ngrams`, `repeated_lines`, `ocr_error`.
- `heuristic_quality_score` (0–1) للإرشاد فقط، و`review_priority` (high/medium/none) لقائمة المراجعة `data/review/ocr_review_queue.json`.
- الصفحات الفوتوغرافية (نص≈0 + ألوان) تُعامل كـ `photo_plate` في تحليل الصور وليست فشلاً.

## 4. البنية — `src/pmkb/structure.py`
- الفصول = مدخلات الفهرس مستوى 1–2 (20 صفاً؛ 18 فصلاً في النطاق العام)؛ الأقسام = مستوى ≥3 (290 قسماً؛ 284 في النطاق العام).
- `heading_match_score`: نسبة كلمات العنوان الموجودة في نص OCR لصفحة البداية (مع تشابه تقريبي)؛ العتبة 0.62؛ غير المتحقق يُسجَّل في `data/review/heading_verification.json`.
- لكل صفحة: `chapter_id`, `section_id` (آخر عنوان بدأ عند صفحة ≤ الصفحة)، رقم الصفحة المطبوع إن ظهر كسطر مستقل.
- المقاطع: **فصل حواشي المحقق** أولاً (`split_edition_footnotes`: أول علامة `(n)` يتبعها ذيل غير مشكول/بداية حاشية، أو انتقال واضح من متن مشكول إلى ذيل غير مشكول) → الحواشي تُحفظ محلياً في `data/processed/footnotes_local.jsonl`، والمتن فقط يُقسَّم إلى مقاطع (636 مقطعاً عاماً). إزالة العناوين الجارية («الطب النبوي») وأرقام الصفحات الطرفية. `release_status=public` للصفحات 11–598 فقط.
- **تصحيحات موثقة (الطبقة 2 فقط):** `data/review/text_corrections.json` (مثلاً تصحيح آية ص282 بعد إعادة OCR)؛ النص الخام في `data/raw/ocr` لا يُعدّل.

## 5. الاستخراج — `src/pmkb/extract.py`
- مطابقة معجمية مطبعة (253 عنصراً + عناصر TOC الإضافية) مع سوابق «و/ف/ب/ل/ك + ال» وترتيب الأطول أولاً.
- آيات: نمط `﴿…﴾ [سورة: رقم]` مع خريطة أسماء السور الـ114.
- أحاديث: `«…»` في سياق يحتوي «رسول الله/النبي/ﷺ/عن النبي» خلال 260 حرفاً قبلها؛ يُستخرج الراوي إن وُجد بنمط «عن … قال/قالت».
- ادعاءات: تقسيم الجمل وتصنيفها بقواعد معلنة (`CLAIM_TYPES`).
- وصفات: صيغ «كتاب لـ…» (رقى مكتوبة) أو جمل تجمع **وحدة قياس/وزن صريحة + فعل تحضير** (مرشحات). تشديد v0.3.0 استبعد الأرقام العامة في النثر والحواشي → 4 صيغ رقى مكتوبة فقط.
- تحذيرات: جمل فيها ألفاظ ضرر/تحذير من نص الكتاب (`book_statement`).

## 6. التحقق العلمي وإثراء الصور والتلميحات المحلية (v0.3.0)
- **`scripts/verify_taxonomy.py`** → `data/knowledge/taxonomy_verification.json` + `docs/taxonomy-verification.md`: لكل اسم علمي (98) نستدعي GBIF `species/match` (مع `kingdom`/`rank` من صيغة الاسم)، وإذا أعاد `HIGHERRANK` أو حالة `SYNONYM/DOUBTFUL` نبحث في GBIF Backbone ونقارن مع iNaturalist `taxa` (taxon فعال)؛ وللمعادن/المواد (5) نستدعي PubChem PUG REST. يُخزَّن الاسم المقبول والرتبة والعائلة وGBIF key وiNat id وPubChem CID والصيغة الجزيئية والملاحظات في جدول `taxonomy_verifications`.
- **`scripts/enrich_images.py`** → `data/images/external/*.jpg` + `external_manifest.json`: لكل هدف في `config/images/targets.json` (241) نفضّل صورة مقالة ويكيبيديا الرئيسية (إنجليزية ثم عربية) عبر Wikipedia REST، ثم نتحقق من ترخيص ملف كومنز (`imageinfo` + extmetadata: CC0/PD/CC BY/CC BY-SA فقط، رفض NC/ND/GFDL وملفات الويكي المحلية). للأنواع يُستخدم أيضاً iNaturalist (ملاحظات بحثية بتراخيص مقبولة). الصور تُصغَّر إلى 900px وتُحفظ مع المؤلف والترخيص ورابط المصدر. لا تُستخدم أي صورة من الطبعة.
- **`scripts/extract_takhrij_hints.py`** → `data/knowledge/takhrij_hints_local.jsonl`: يلتقط أنماط الحواشي في OCR `(رقم) + (حكم? + أخرجه/رواه/انظر/ذكره...)` مع الكتب والأرقام المذكورة، ويربطها بالحديث عبر (الصفحة + `footnote_marker`). **محلية فقط** (`edition_restricted`؛ 620 تلميحاً، 206 مرتبطة بحديث، 316 بحكم)؛ لا تُصدَّر ولا تُدمج في `hadiths.grade*`.
- **`scripts/build_brand.py` + `scripts/build_site.py`** → `site/`: موقع ثابت كامل (1,606 صفحة + 404) من `data/exports/public/` فقط: صفحة دائمة لكل عنصر/بطاقة/حديث/مرجع/فصل/وصفة/مقطع، SEO/JSON-LD/sitemap، بحث فوري، شبكة ترابط، وأرشيفات تحميل. المصادر اليدوية في `site_src/`.
- التفاصيل والنتائج والحدود: `docs/enrichment-report.md` و`docs/taxonomy-verification.md` و`docs/site.md`.

## 7. حدود يجب معرفتها
- التصنيف آلي وقابل للخطأ في الجمل الطويلة المختلطة (اقتباس داخل جملة كلام للمؤلف)؛ لذلك `review_flags` و`classification_confidence` موجودان.
- أسماء عامة (العين، القلب، المر، الورد) قد تُلتقط في سياقات مجازية؛ `entity_mentions` لا تدّعي الحسم.
- **الحواشي التحريرية للطبعة مفصولة الآن عن المتن** ومحفوظة محلياً فقط (`data/processed/footnotes_local.jsonl`)؛ لا تدخل المقاطع العامة ولا التصدير العام. تلميحات التخريج (620) محلية فقط ولا تُنشر. راجع `docs/verification-report.md`.
- التحقق العلمي يثبت الاسم اللاتيني/الكيميائي وحالته التصنيفية/الكيميائية؛ لا يثبت أن الاسم العربي التاريخي يدل على النوع.
- الصور الإلكترونية توضيحية مرشحة وليست تحققاً تصنيفياً؛ راجع `docs/enrichment-report.md`.
