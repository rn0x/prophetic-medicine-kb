# المعمارية (Architecture)

## النظرة العامة
```text
PDF مصوّر ──inspect──▶ pages + TOC مدمج ──ocr(Nuqta)──▶ data/raw/ocr/pNNNN.json  [الطبقة 1: الخام]
                                                   │
                                            quality-assess ──▶ page_quality.json + review queue
                                                   ▼
structure ──▶ chapters / sections / passages (data/processed)  [الطبقة 2: المنظّم]
                                                   ▼
extract ──▶ entities, mentions, claims, hadiths, quran_refs, recipes, safety_notes, relations
                                                   ▼
knowledge ──▶ cards (اقتباسية)  [الطبقة 3: المعرفة المختصرة]
                                                   ▼
images ──▶ manifest ──▶ build-db (SQLite) ──▶ export (JSON/JSONL/CSV/Parquet) ──▶ rag / training-set ──▶ validate
```

## الطبقات الثلاث
| الطبقة | الملف | القاعدة |
|---|---|---|
| 1. النص الأصلي | `data/raw/ocr/pNNNN.json` → `text` | لا يُعدَّل؛ تنظيف خفيف فقط لمحارف التحكم/التطويل |
| 2. النص المنظّم | `data/processed/pages_text.jsonl`, `passages.jsonl`, `footnotes_local.jsonl` | إزالة أسطر أرقام الصفحات والعناوين الجارية؛ **فصل حواشي المحقق التحريرية** (382 صفحة) وحفظها محلياً؛ بناء الفصول/المقاطع من متن المؤلف فقط |
| 3. المعرفة المختصرة | `data/knowledge/cards.json` | اقتباسات من المصدر (extractive) مع `passage_id` ورقم الصفحة؛ لا إضافة معلومات |
| طبقة البحث | `text_search`, `search_docs.body_norm` | تطبيع بحثي فقط (همزات/تاء مربوطة/تشكيل) دون مساس بالنص المعروض |

## قرارات هندسية وافتراضات
1. **محرك OCR:** بعد اختبار Nuqta-Arabic-OCR 0.8B وTesseract 5.4 (ara best) وPaddleOCR 2.10 (ar) على صفحات حقيقية، اعتُمد Nuqta لحلاوة نصه وحفاظه على التشكيل والآيات؛ التقييم في `docs/ocr-evaluation.md`.
2. **llama.cpp + GGUF** لتشغيل Nuqta محلياً (CUDA على RTX 2050 4GB) مع 4 فتحات متوازية (`-c 32768 --parallel 4`). لا اتصال خارجي أثناء OCR.
3. **الفهرس المدمج (310 مدخلاً، 5 مستويات)** هو مصدر الفصول والأقسام؛ يُتحقق من كل عنوان بمطابقته مع نص OCR للصفحة (`heading_match_score`) وتُسجَّل العناوين غير المتحققة للمراجعة.
4. **الاستخراج الآلي قائم على قواعد شفافة** (`rule_based_v1`): معجم أسماء بديلة للكيانات، أنماط للأحاديث «…» في سياق نبوي، ﴿…﴾ للآيات، وأفعال/مقادير للوصفات، وصيغ للتحذير. كل مخرج موسوم `machine_extracted_unreviewed`.
5. **التحقق الخارجي للأسماء العلمية (v0.3.0):** كل اسم لاتيني/كيميائي في المعجم (98) يُفحص عبر GBIF Backbone + iNaturalist (تصنيف) وPubChem (كيمياء) في `scripts/verify_taxonomy.py` ويُخزَّن في جدول `taxonomy_verifications`. يثبت ذلك صحة الاسم المقبول والرتبة والعائلة؛ ولا يثبت أن الاسم العربي التاريخي يعادل النوع (درجة التعريف تبقى في `scientific_name_status`).
6. **إثراء الصور (v0.3.0):** `scripts/enrich_images.py` يجلب صوراً توضيحية من ويكيميديا كومنز (عبر صورة مقالة ويكيبيديا) وملاحظات iNaturalist البحثية بتراخيص CC0/PD/CC BY/CC BY-SA فقط (240 صورة، 218 مرتبطة بالعناصر العامة)، مع رفض NC/ND/GFDL وملفات الويكي المحلية؛ الهدف لكل عنصر في `config/images/targets.json`. تُنظَّف أسماء المؤلفين من الإيموجي.
7. **تلميحات حواشي المحقق:** `scripts/extract_takhrij_hints.py` يستخرج 620 تلميحاً (206 مرتبطة بحديث؛ 316 تحمل حكماً) في `data/knowledge/takhrij_hints_local.jsonl` وجدول `takhrij_hints` **محلياً فقط** بوسم `edition_restricted`؛ لا تُنشر ولا تُدمج في `hadiths.grade*`. لا يزال **لا يوجد تخريج خارجي متحقق** ولا أحكام حديث في الحقول العامة. الحواشي التحريرية نفسها مفصولة عن المقاطع العامة.
8. **الموقع الثابت (v0.3.0):** `scripts/build_brand.py` يولّد الشعار والأصول البصرية والشارات؛ `scripts/build_site.py` يبني موقعاً ثابتاً كاملاً في `site/` (1,592 صفحة + 404، SEO، JSON-LD، sitemap، بحث فوري، شبكة ترابط، تحميلات) من `data/exports/public/` و`data/images/external/` فقط (دون قراءة `data/knowledge` أو `data/raw`). المصادر اليدوية في `site_src/{css,js,fonts,brand}`.
9. **فصل السلامة الحديثة:** `modern_evidence_status = not_reviewed` افتراضاً؛ التنبيهات الحديثة `note_source = project_curation`.
10. **الحقوق:** النص العام = صفحات 11–598؛ مقدمات الطبعة (1–10) والفهرس (599–617) وصور الطبعة تبقى محلية ومستبعدة من التصدير العام. التصدير العام (JSON/JSONL/CSV/Parquet) والقاعدة العامة (`pmkb_public.sqlite`) يطبقان نفس الفلاتر (عناصر `status != lexicon_only`، صفحات 11–598، صور مرتبطة بالعناصر العامة فقط).
11. **قابلية التوسع:** كل كتاب جديد = `config/book.json` جديد (أو تغيير `source_pdf.path`) + معجم/تصنيف قابلين لإعادة الاستخدام؛ لا تغيير جوهري في المخطط.

## ملاحظة حول الملفات المرفوعة
`data/raw/` و`data/processed/` و`data/knowledge/` و`data/database/` و`data/exports/all/` عمل محلية غير مرفوعة (قد تتضمن صفحات الطبعة المحمية 1–10 و599–617 وحواشي المحقق). النسخ المرفوعة والمتحقق منها هي: `data/exports/public/` (JSON/JSONL/CSV/Parquet + `pmkb_public.sqlite`)، `data/exports/rag/corpus_public.jsonl`، `data/exports/training/`، `data/review/{coverage,validation_report,ocr_review_queue,heading_verification,ocr_reviewed,ocr_review_text_audit,text_corrections}.json`، `data/images/external/` (240 صورة حرة) و`external_manifest.json`، و`site/` (الموقع الثابت الكامل)، و`docs/{verification-report,coverage-report,taxonomy-verification,enrichment-report,data-model,integration,architecture,site,extraction,ocr-evaluation,review-guide}.md`، و`docs/assets/`.

## مراحل التشغيل
| المرحلة | الأمر | المخرج الرئيسي |
|---|---|---|
| 1 | `python -m pmkb inspect` | `data/raw/inspection.json` |
| 2 | `python -m pmkb ocr --workers 4` | `data/raw/ocr/pNNNN.json` |
| 5 | `python -m pmkb quality-assess` | `data/processed/page_quality.json` |
| 6-7 | `python -m pmkb structure` | `data/processed/{structure.json,passages.jsonl}` |
| 8-11 | `python -m pmkb extract` | `data/knowledge/*.jsonl` |
| 12-13 | `python -m pmkb images` | `data/images/manifest.json` |
| 14 | `python -m pmkb knowledge` | `data/knowledge/cards.json` |
| 16 | `python -m pmkb build-db` | `data/database/pmkb.sqlite` |
| 17 | `python -m pmkb export` | `data/exports/all`, `data/exports/public` |
| 18 | `python -m pmkb rag` / `training-set` | `data/exports/rag`, `data/exports/training` |
| 19 | `python -m pmkb validate` | `docs/coverage-report.md`, `data/review/*` |
| 20 | `python scripts/verify_taxonomy.py` / `extract_takhrij_hints.py` | `data/knowledge/taxonomy_verification.json`, `docs/taxonomy-verification.md` / `takhrij_hints_local.jsonl` (محلي) |
| 21 | `python scripts/enrich_images.py` (قابل للاستكمال) | `data/images/external/*.jpg`, `external_manifest.json` |
| 22 | `python scripts/build_attribution.py` / `build_brand.py` / `build_site.py` / `fill_readmes.py` | `ATTRIBUTION.md`، `docs/assets/`، `site/`، READMEs |
| — | `python -m pytest -q` | اختبارات الوحدة والقبول (تشمل التحقق العلمي والصور ونطاق البيانات والموقع الثابت) |

## الاعتماديات
- أساسية: Python ≥3.10، `pymupdf`، `pillow`، `numpy`.
- اختيارية: `opencv-python-headless` (تحليل الصور)، `pyarrow` (Parquet)، `requests` (جلب الصور والتحقق الخارجي)، `pytest` (الاختبارات).
- المصادر المفتوحة للتحقق والإثراء (بلا مفاتيح): GBIF API · iNaturalist API · PubChem PUG REST · Wikimedia Commons/Wikipedia REST · Wikidata · Openverse (اختياري). التفاصيل في `THIRD_PARTY_NOTICES.md`.
- OCR: `llama-server` + Nuqta GGUF (محلي، غير مرفوعين)؛ بديل Tesseract.
