# تقرير إثراء الصور والتحقق الخارجي من الأسماء العلمية (v0.3.0)

تاريخ البناء: 2026-12-24 · كل الأرقام أدناه محسوبة من المخرجات الفعلية
(`data/knowledge/taxonomy_verification.json`، `data/images/external_manifest.json`، `data/review/coverage.json`).

## 1. التحقق الخارجي من الأسماء العلمية والكيميائية

**النتيجة: 98 / 98 اسماً متحققاً منه خارجياً (0 غير محلول).**

| حالة التحقق | العدد | المعنى |
|---|---:|---|
| `verified_accepted` | 70 | اسم نوع/جنس مقبول مطابق في GBIF ومؤكد النشاط في iNaturalist |
| `verified_genus` | 15 | جنس متحقق (الأسماء التي في المعجم على مستوى الجنس مثل `Aloe spp.` و`Rosa spp.`) |
| `verified_synonym` | 3 | الاسم مرادف في GBIF Backbone وله اسم مقبول مسجل (`Dolomiaea costus`، `Vicia lens`، `Prunus amygdalus`) |
| `verified_name_in_use` | 2 | GBIF Backbone يوسمه `DOUBTFUL` (خلل تصنيفي في الـ Backbone) بينما iNaturalist يصنفه taxon فعالاً (`Artemisia`، `Euphorbia`) |
| `verified_multi_candidate` | 3 | عدة أسماء مرشحة لكلٍ منها تحقق: الخردل (`Sinapis` / `Brassica`)، القرع (`Lagenaria siceraria` / `Cucurbita pepo`)، الضأن/المعز (`Ovis aries` / `Capra hircus`) |
| `verified_chemical_identity` | 5 | هوية كيميائية/معدنية عبر PubChem: كلوريد الصوديوم (CID 5234 · ClNa)، الذهب (23985 · Au)، الفضة (23954 · Ag)، كبريتيد الإثمد الثلاثي (16685273 · S3Sb2)، هيدروكسيد الكالسيوم (6093208 · CaH2O2) |
| **الإجمالي** | **98** | منها 85 اسماً ضمن العناصر العامة في التصدير العام (المتبقية لعناصر معجمية غير واردة في المتن) |

- **المصادر:** GBIF `species/match` + `species/search` (Backbone Taxonomy) للتحقق الأساسي، iNaturalist `taxa` كتحقق مساند (active taxon)، PubChem PUG REST للمعادن والمواد الكيميائية. لا مفاتيح API ولا خدمات مدفوعة.
- **التقرير التفصيلي لكل اسم:** [`docs/taxonomy-verification.md`](taxonomy-verification.md) (مُولَّد آلياً من `scripts/verify_taxonomy.py`).
- **حالات تستحق الانتباه:** `costus` (القسط) اسمه المقبول `Dolomiaea costus`؛ `lentil` (العدس) يعتمده GBIF/iNaturalist تحت `Vicia lens`؛ `almond` (اللوز) يعتمده GBIF تحت `Prunus amygdalus` بينما `Prunus dulcis` شائع؛ `shabram` (الشبرم) الاسم `Euphorbia spp.` متحقق لكن **تعيين الشبرم عليه غير محسوم** (`uncertain`)؛ `pumpkin` و`mustard` أسماء مركبة أصلها في المعجم «غير مؤكد/جنس» وقد تحقق كل مرشح.
- **الحد الفاصل (مهم):** التحقق يثبت أن **الاسم اللاتيني/الكيميائي** صحيح ومسجل خارجياً (accepted name، rank، family، GBIF key). **لا يثبت** أن الاسم العربي التاريخي في الكتاب («الشبرم»، «الخردل»، «القرع») يعادل ذلك النوع بعينه؛ هذا يبقى تقدير المشروع في `scientific_name_status` (`commonly_identified` 71 · `genus_level` 15 · `uncertain` 2 للعناصر العامة). للعناصر المشتقة (أطعمة/زيوت/ألبان) الاسم العلمي يخص **الكائن المصدر** لا المنتج نفسه، ووُسم ذلك في الملاحظات.

## 2. إثراء الصور

**النتيجة: 240 صورة توضيحية بترخيص حر موثق (من 241 هدفاً؛ 218 منها مرتبطة بعناصر التصدير العام).**

| المؤشر | القيمة |
|---|---:|
| أهداف الإثراء في `config/images/targets.json` | 241 (بعد استبعاد 6 مداخل فهرس تحريرية و12 عنصراً غير مناسب للصور مثل طرق علاج/مفاهيم مجردة) |
| أهداف نجحت | 240 (99.6%) |
| Wikimedia Commons (عبر صورة مقالة ويكيبيديا الرئيسية) | 225 |
| iNaturalist (ملاحظات بحثية Research Grade بتراخيص CC0/CC BY/CC BY-SA) | 12 |
| Openverse (صور v0.3.0 المُبقاة) | 3 |
| صور قابلة للنشر في القاعدة المحلية (`data/database/pmkb.sqlite`) | 240 |
| صور قابلة للنشر في التصدير العام والقاعدة العامة | 218 |
| الهدف الذي لم تُجلب له صورة | `ibn_bakhtishu` (المرشح 312×369 أصغر من الحد ثم قوبلت إعادة المحاولة بجدار 429 من خادم التنزيل) |
| صور الطبعة (ص 40 + زخارف) | 61 محلية غير منشورة (`needs_review`) |

### التراخيص (كلها مقبولة: CC0/Public Domain/CC BY/CC BY-SA — لم يُقبل NC أو ND أو GFDL-only)
| الترخيص | العدد |
|---|---:|
| Public domain | 73 |
| CC BY-SA 3.0 | 64 |
| CC BY-SA 4.0 | 37 |
| CC BY 4.0 | 19 |
| CC BY-SA 2.0 | 11 |
| CC BY 2.0 | 11 |
| CC BY 3.0 | 10 |
| CC0 / CC0 1.0 | 6 |
| إصدارات أخرى من CC BY/BY-SA (1.0، 2.5، 3.0 de/igo) | 9 |

- لكل صورة في `images` و`entity_images` و`ATTRIBUTION.md`: `author`، `license`، `license_url`، `source_url`، `source_page_url`، `attribution_text`، `retrieved_at`، وملاحظات تعريف. النسبة الكاملة في [`ATTRIBUTION.md`](../ATTRIBUTION.md) (مُولَّد آلياً).
- **ضمان الحقوق:** لا تُستخدم أي صورة من مسح الطبعة في التصدير العام؛ الصور الخارجية فقط. صور المشروع في `site/assets/img/` نسخ مصغّرة (≤760px) من الصور الحرة نفسها.

### مراجعة الجودة البصرية
- وُلِّدت **8 لوحات تباين (contact sheets)** تضم الصور الـ240 كلها ورُوجعت بصرياً؛ استُبدلت 5 اختيارات غير موفقة (الثوم، الماء، غذاء الملكات، الطحال، الثآليل) بملفات كومنز محددة عبر `commons_file` في `config/images/targets.json`، وضُبط حدّ الحجم الدنيا لصورتين (`agarwood` 394×314، `spleen` 350×389).
- بعض الصور **توضيحية عامة** بطبيعتها (مثل «لحم الإبل» بصورة جمل، أو «الشقيقة» بصورة شخص يتألم، أو رسوم تاريخية لبعض الأمراض)؛ الهوية لا تُعد تحققاً تصنيفياً. يمكن استبدال أي صورة بسهولة:
  ```bash
  python scripts/enrich_images.py --only garlic --force
  ```
- **الحدود:** 22 صورة تخص عناصر معجمية لم ترد في المتن أو بلا إشارة نصية مطابقة (مثل القرنفل والنعناع والحرمل والمرّ) وهي في القاعدة المحلية والتصدير الكامل `all/` والأرشيف الكامل `pmkb-public-images.zip` فقط دون التصدير العام؛ الصور لا تُثبت الهوية التصنيفية للنبات/الحيوان المصوّر؛ التحقق البشري النهائي للهوية لم يجرِ.

## 3. تلميحات تخريج حواشي المحقق (محلية فقط — غير منشورة)

- استُخرجت **620** حاشية/تلميحاً من نصوص حواشي الطبعة في OCR؛ منها **206** مرتبطة بحديث عبر (الصفحة + رقم الحاشية)، و**316** تحمل حكماً من المحقق أو من نقله (`صحيح` 137، `ضعيف` 126، `حسن` 33، `موضوع` 8، `حسن لغيره` 7، `صحيح لغيره` 4، `منكر` 1).
- **سياسة النشر:** هذه الحواشي عمل المحقق/الطبعة وحقوقها غير محسومة؛ لذلك:
  - تُخزَّن في `data/knowledge/takhrij_hints_local.jsonl` (مستبعد من Git) وفي جدول `takhrij_hints` بالقاعدة المحلية فقط بوسم `release_status = edition_restricted`.
  - **لا تُصدَّر علناً**: جدول `takhrij_hints` فارغ في القاعدة العامة والتصدير العام (يتحقق منه `validate` و`tests/test_enrichment.py`).
  - **لا تُدمج** في `hadiths.grade / grade_by / grade_source / external_url`؛ تبقى هذه الحقول فارغة و`verification_status = not_verified_externally`.
  - ليست تخريجاً خارجياً متحققاً ولا يجوز اعتبارها أحكاماً معتمدة؛ هي تلميحات بحثية للمراجعة البشرية وفق `docs/citations/takhrij-workflow.md`.

## 4. تحسينات أخرى في v0.3.0
- مراجعة الصفحات الأربع التي أعادت OCR نصاً فارغاً وقبولها كـ«لا نص» بملف موثق `data/review/ocr_reviewed.json` (ص 40 لوحة فوتوغرافية، ص 614–616 صفحات بيضاء/باهتة) → فحص `ocr_errors_reviewed` ينجح الآن (27/27 فحصاً). الصفحة 238 الباهتة (50 حرفاً) باقية في أولوية المراجعة.
- توحيد التصدير العام مع القاعدة العامة (`build-db --public-only`): نفس عدد الصور (218) والفصول (18) والأقسام (284) والعناصر الفرعية، بعد إضافة فلاتر `export.py` للنطاق العام (كان التصدير السابق يضم جداول فرعية لعناصر معجمية غير عامة).
- صفحة عرض تفاعلية كاملة في `site/` (انظر `site/README.md` و`docs/demo-site.md`).

## 5. إعادة التوليد
```bash
python scripts/verify_taxonomy.py                       # التحقق من الأسماء العلمية (GBIF/iNaturalist/PubChem)
python scripts/enrich_images.py --wiki-delay 1.6         # إثراء الصور (قابل للاستكمال؛ --only/--force)
python scripts/extract_takhrij_hints.py                 # تلميحات حواشي المحقق (محلية فقط)
# ثم السلسلة المعتادة:
python -m pmkb build-db && python -m pmkb build-db --db data/exports/public/pmkb_public.sqlite --public-only
python -m pmkb export --formats json,jsonl,csv,parquet && python -m pmkb rag && python -m pmkb training-set
python -m pmkb validate && python scripts/build_attribution.py && python scripts/build_site.py && python -m pytest -q
```
