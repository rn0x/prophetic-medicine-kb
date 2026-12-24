# دليل المراجعة البشرية (Human Review Guide)

الاستخراج آلي بالكامل؛ هذه الملفات هي طوابير المراجعة. أي تصحيح يُسجَّل ثم تُعاد المراحل المتأثرة (`extract`/`knowledge`/`build-db`/`export`/`validate`).

## 1. جودة OCR
- الملفات: `data/review/ocr_review_queue.json` (مرتب بالأولوية)، `data/processed/page_quality.json`، و`data/review/ocr_reviewed.json` (قرارات المراجعة الموثقة).
- لكل صفحة: `flags`, `heuristic_quality_score`, `review_priority`.
- **تمت مراجعة الصفحات التي أعادت نصاً فارغاً وقبولها كـ«لا نص»** في `data/review/ocr_reviewed.json`: ص 40 (لوحة فوتوغرافية كاملة) وص 614–616 (صفحات بيضاء/باهتة في المسح). فحص `ocr_errors_reviewed` ينجح الآن. الصفحة 238 الباهتة (50 حرفاً غير موثوق) **لم تُقبل** وباقية في أولوية المراجعة العالية.
- الإجراء: افتح الصفحة في PDF وقارنها بنص `data/raw/ocr/pNNNN.json`.
  - صفحة فوتوغرافية (نص≈0 + ألوان) → ليست خطأً؛ وسم `photo_plate` (يكتشفها `images`).
  - صفحة فاصلة/عنوان قصير → طبيعي.
  - خطأ حقيقي → أعد التشغيل `python -m pmkb ocr --pages N --force`، وإن تكرر سجّل الملاحظة في `data/review/ocr_notes.json` وأضف قراراً في `ocr_reviewed.json` عند الحاجة.
- الصفحات الـ51 الموسومة (48 عالية + 3 متوسطة) لا تزال تحتاج مراجعة بشرية للتحقق من النص؛ المراجعة الآلية للقرارات أعلاه لا تغني عنها.

## 2. العناوين
- `data/review/heading_verification.json`: العناوين التي لم تتطابق مع OCR صفحة بدايتها (`heading_match_score < 0.62`).
- غالباً سببها أن نص الصفحة لا يتضمن العنوان حرفياً أو أن الفهرس يشير لصفحة تالية. صحّح `page_start` في مرحلة `structure` (عبر تعديل الفهرس/الإعداد) لا في النص.

## 3. الادعاءات منخفضة الثقة
- `data/review/claims_low_confidence.jsonl`: جمل `quoted_other`/`author_statement` بثقة < 0.6 أو موسومة `attribution_unclear`.
- راجع نسبة الجملة: هل هي حديث؟ قول عالم؟ تجربة؟ ثم صحّح `claim_type`/`attributed_to`. **لا تُحوّل كلام المؤلف إلى حديث** إلا بنص صريح.

## 4. الأحاديث
- `data/review/hadiths_pending_takhrij.jsonl`: كل الأحاديث المستخرجة.
- **تلميحات حواشي المحقق (محلية فقط):** `data/knowledge/takhrij_hints_local.jsonl` وجدول `takhrij_hints` في القاعدة المحلية (618 تلميحاً، 236 مرتبطة بحديث عبر الصفحة + رقم الحاشية، 315 تحمل حكماً للمحقق/نقله). هذه **ليست** أحكاماً معتمدة ولا تُنشر؛ تستخدم كبداية للمراجعة فقط. لا تُنسخ إلى `hadiths.grade*` دون تحقق خارجي مستقل وتوثيق وفق `docs/citations/takhrij-workflow.md`.
- تحقق أولاً من صحة الاستخراج (هل النص بين «» هو المتن فعلاً؟)، ثم اتبع `docs/citations/takhrij-workflow.md`.

## 5. الوصفات المرشحة
- `data/review/recipes_candidates.json`: إما صيغ رقية مكتوبة من عناوين «كتاب لـ…» أو جمل بمقدار + فعل تحضير.
- راجع: هل النص وصفة فعلية؟ هل المقادير صحيحة؟ لا تُضف مقداراً غير موجود.

## 6. العناصر الملتبسة والأسماء العلمية
- `data/knowledge/lexicon_unmatched.json`: عناصر في المعجم بلا ذكر مطابق (قد يكون خطأ OCR أو اسماً نادراً).
- البطاقات ذات `review_flags`: `few_mentions`, `no_dedicated_section`, `scientific_identification_not_final` تحتاج تدقيقاً بشرياً.
- **تحقق الاسم العلمي:** `data/knowledge/taxonomy_verification.json` + `docs/taxonomy-verification.md` (98 اسماً؛ 0 غير محلول). راجع خصوصاً الحالات ذات التحفظ: `shabram` (Euphorbia spp. · تعريف الشبرم غير محسوم)، `wormwood` (Artemisia · GBIF DOUBTFUL)، `mustard`/`pumpkin`/`sheep` (مرشحان لكل منها)، والأسماء المرادفة (`costus` → Dolomiaea costus، `lentil` → Vicia lens، `almond` → Prunus amygdalus). تصحيح أي تعيين عربي يبقى في `scientific_name_status` بالمعجم، والتحقق الخارجي يُعاد تشغيله بـ `python scripts/verify_taxonomy.py --force` عند تغيير الأسماء.

## 7. الصور
- `data/images/manifest.json`: صور `needs_review` (صور/زخارف الطبعة) لا تُنشر. الصور الخارجية `publishable` (240 صورة: 225 ويكيميديا كومنز · 12 iNaturalist · 3 Openverse) رُوجعت بصرياً عبر لوحات تباين واستُبدلت 5 اختيارات غير موفقة؛ تبقى الهوية «صورة توضيحية مرشحة» وليست تحققاً تصنيفياً.
- **قائمة مراجعة مقترحة:** راجع الصور ذات الطابع العام أو التاريخي (أمراض، أعضاء، أعلام، مخطوطات) إن أردت دقة أعلى؛ استبدل أي صورة عبر تعديل `commons_file`/`wiki_en` في `config/images/targets.json` ثم:
  ```bash
  python scripts/enrich_images.py --only <entity_id> --force
  ```
- أي إضافة صورة تتطلب `source_url`, `author`, `license`, `license_url`, `source_page_url`, `attribution_text` وترخيصاً من {CC0، Public Domain، CC BY، CC BY-SA} فقط.
- الهدف `ibn_bakhtishu` بلا صورة حالياً (المرشح صغير الحجم ثم واجه 429)؛ يمكن إعادة المحاولة لاحقاً.

## 8. بعد المراجعة
```bash
python -m pmkb extract && python -m pmkb knowledge && python -m pmkb build-db
python -m pmkb build-db --db data/exports/public/pmkb_public.sqlite --public-only
python -m pmkb export --formats json,jsonl,csv,parquet
python -m pmkb rag && python -m pmkb training-set && python -m pmkb validate
python scripts/build_attribution.py && python scripts/fill_readmes.py && python scripts/build_site.py
python -m pytest -q
```
