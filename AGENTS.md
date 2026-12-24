# AGENTS.md — تعليمات العمل في مستودع Prophetic-Medicine-Knowledge-Base

هذا الملف هو المرجع الرئيسي لكل وكيل يعمل على المشروع (OpenCode يقرأ `AGENTS.md` تلقائياً).

## 1. ما هو المشروع؟
موسوعة رقمية مفتوحة المصدر تحوّل كتاب **«الطب النبوي» لابن قيم الجوزية** (نسخة PDF مصورة، 617 صفحة) إلى:
- نص خام (OCR) → نص منظّم (فصول/أقسام/مقاطع) → معرفة مختصرة (بطاقات اقتباسية).
- قاعدة SQLite مترابطة + تصديرات JSON/JSONL/CSV/Parquet + مجموعة RAG + مجموعة تدريب مستخرجة حتمياً.
- تحقق خارجي من الأسماء العلمية/الكيميائية (GBIF + iNaturalist + PubChem) + مكتبة 240 صورة توضيحية حرة الترخيص + صفحة عرض تفاعلية `site/`.
- **لا تخريج خارجي متحقق بعد**؛ تلميحات حواشي المحقق محلية فقط وغير منشورة.

المشروع قابل للتوسعة لكتب أخرى (الطب العربي، الأعشاب، الأحاديث) دون تغيير جذري في المخطط.

## 2. خريطة المجلدات
| المسار | المحتوى |
|---|---|
| `config/` | `book.json`، `pipeline/pipeline.json`، `taxonomy/{taxonomy,lexicon}.json`، `sources/sources.json` (17 مصدراً)، `images/targets.json` |
| `src/pmkb/` | الكود: `pdf_inspect, ocr, quality, structure, extract, knowledge, images, db, export, rag, training, search, validate, pipeline, cli, config, normalize` |
| `scripts/` | `build_lexicon.py`, `verify_taxonomy.py`, `enrich_images.py`, `extract_takhrij_hints.py`, `build_attribution.py`, `build_site.py`, `fill_readmes.py`, `build_embeddings.py`, `run_pipeline.py` (+ `fetch_openverse_images.py` القديم) |
| `schemas/` | مخطط SQLite (35 جدول بيانات + `meta` + FTS5) + مخططات JSON |
| `data/raw/` | `inspection.json`, `pages.json`, `ocr/pNNNN.json` (لا ترفعها إلى GitHub) |
| `data/processed/` | `structure.json`, `passages.jsonl`, `pages_text.jsonl`, `page_quality.json` (محلي) |
| `data/knowledge/` | `entities, claims, hadiths, quran_references, recipes, relations, safety_notes, cards` + `taxonomy_verification.json` + `takhrij_hints_local.jsonl` (محلي) |
| `data/database/` | `pmkb.sqlite` (محلي؛ يشمل 618 تلميح حواشٍ) |
| `data/exports/` | `public/` (النطاق العام + `pmkb_public.sqlite`)، `all/` (محلي كامل)، `rag/`، `training/` |
| `data/images/` | `external/` (240 صورة حرة)، `book/` (61 صورة/قصّة طبعة غير منشورة)، `external_manifest.json` (متتبع)، `manifest.json` (محلي) |
| `data/review/` | قوائم المراجعة والتقارير (`validation_report.json`, `coverage.json`, `ocr_reviewed.json`, ...) |
| `docs/` | architecture · data-model · extraction · citations · integration · coverage-report · taxonomy-verification · enrichment-report · release-notes-v0.2.0 |
| `site/` | صفحة العرض: `index.html`, `assets/{style.css,app.js,data.js,img,fonts}`, `data/`, `manifest.json`, `README.md` |
| `examples/` · `tests/` | أمثلة Python/Node/Android · 37 اختبار pytest |
| `.opencode/` | الوكلاء (9) والمهارات (20) |
| `tools/` | أدوات محلية غير مرفوعة لـ Git: `llama.cpp`، `models/nuqta`، `tessdata`، `venv312` |

## 3. بيئة التشغيل
- Windows، Python 3.14، Node 26، git، RTX 2050 4GB.
- OCR الأساسي: `Nuqta-Arabic-OCR 0.8B` GGUF (Q8_0 + mmproj) عبر `tools/llama.cpp/llama-server.exe` (CUDA) — انظر `tools/README.md`.
- Tesseract 5.4 وPaddleOCR (بيئة `tools/venv312`) جُرّبا كبديلين؛ جودتهما أدنى بكثير على هذا الكتاب.
- لا حاجة لخدمة سحابية مدفوعة. الشبكة تُستخدم لخدمات مجانية بلا مفاتيح: GBIF، iNaturalist، PubChem، Wikimedia/Wikipedia، Wikidata، Openverse. احترم تحديد المعدل (HTTP 429: انتظر Retry-After).

## 4. الأوامر (من جذر المشروع مع `PYTHONPATH=src` أو بعد `pip install -e .`)
```bash
python -m pmkb inspect                 # فحص PDF
python -m pmkb ocr --workers 4         # OCR كامل (قابل للاستكمال)
python -m pmkb quality-assess          # جودة OCR وقائمة المراجعة
python -m pmkb structure               # الفصول/الأقسام/المقاطع
python -m pmkb extract                 # الكيانات والادعاءات والأحاديث والآيات
python -m pmkb knowledge               # البطاقات المعرفية
python -m pmkb images                  # تحليل صور الكتاب + دمج manifest
python -m pmkb build-db                # بناء SQLite المحلية
python -m pmkb build-db --db data/exports/public/pmkb_public.sqlite --public-only
python -m pmkb export --formats json,jsonl,csv,parquet
python -m pmkb rag                     # مجموعة RAG
python -m pmkb training-set            # مجموعة التدريب
python -m pmkb validate                # فحوص القبول + تقرير التغطية
python -m pmkb search "الحبة السوداء"  # بحث عربي
python -m pmkb run-all                 # كل المراحل بعد OCR

# التحقق والإثراء والصفحة
python scripts/verify_taxonomy.py      # 98 اسماً عبر GBIF/iNaturalist/PubChem
python scripts/enrich_images.py        # 240 صورة (قابل للاستكمال؛ --only/--force)
python scripts/extract_takhrij_hints.py# 618 تلميح حواشٍ (محلي فقط)
python scripts/build_attribution.py    # ATTRIBUTION.md
python scripts/fill_readmes.py         # تعبئة توكنات README
python scripts/build_site.py           # site/assets/data.js + site/assets/img + site/manifest.json
python -m pytest -q                    # 37 اختباراً
```

## 5. قواعد الجودة غير القابلة للتفاوض
1. الدقة قبل الكمية، والمصدر قبل الصياغة.
2. ثلاث طبقات لا تُخلط: النص الخام (لا يُعدَّل) / النص المنظّم / البطاقة الاقتباسية. حقل البحث المطبع منفصل.
3. لا اختراع: لا تخريج، لا أحكام حديث، لا جرعات، لا أسماء علمية مؤكدة، لا نصوص ناقصة تُكمَّل بالتخمين.
4. فصل تام بين: الحديث المنقول / كلام ابن القيم / النقل عن الغير / التجربة / الاستنتاج / المعلومة الحديثة.
5. `modern_evidence_status = not_reviewed` افتراضاً؛ التنبيهات الحديثة `note_source=project_curation`.
6. **التحقق العلمي ≠ التعريف التاريخي:** `taxonomy_verifications` تثبت وجود الاسم اللاتيني/الكيميائي خارجياً؛ `scientific_name_status` يبقى تقدير المشروع للاسم العربي.
7. **تلميحات حواشي المحقق:** محلية فقط (`takhrij_hints` بوسم `edition_restricted`، `takhrij_hints_local.jsonl`)؛ لا تُنشر في التصدير العام/القاعدة العامة/الموقع ولا تُدمج في `hadiths.grade*`.
8. لا صور أو نصوص من الطبعة الحديثة (مقدمات، حواشي محقق، فهرس، صور مسح) في التصدير العام أو `site/` دون تحقق حقوقي.
9. كل تعديل يتبعه: `build-db` (محلي + عام) → `export` → `rag` → `training-set` → `validate` → `build_attribution.py` → `fill_readmes.py` → `build_site.py` → `pytest`.
10. لا بيانات اختبار أو أمثلة اصطناعية داخل القاعدة.
11. الصور المقبولة للتصدير العام: CC0 / Public Domain / CC BY / CC BY-SA فقط مع author + license + license_url + source_url + source_page_url + attribution_text؛ تُرفض NC/ND/GFDL-only وملفات الويكي المحلية وصور الطبعة.
12. التصدير العام (JSON/JSONL/CSV/Parquet) والقاعدة العامة يجب أن يتطابقا في الفلاتر (`export.py::FILTER_PUBLIC` مقابل `db.py::build_database(public_only=True)`).

## 6. سياسة النشر (data/release_policy.json)
- **عام:** صفحات 11–598 (نص المؤلف في الملك العام) + البطاقات والمقاطع ضمنها + الصور الحرة المرتبطة بالعناصر العامة (223) + تحقق الأسماء العلمية للعناصر العامة (88).
- **محلي فقط:** صفحات 1–10 (مقدمة/ترجمة المحقق)، 599–617 (الفهرس)، صور الطبعة، `data/exports/all/`، `data/raw/`، `data/processed/`، `data/knowledge/`، `data/database/`، `data/review/*` النصية، ملفات الكاش/الحالة، PDF الأصلي، وتلميحات حواشي المحقق.
- الحقوق غير المحسومة تبقى محلية وموسومة، ولا تُحذف من القاعدة المحلية.
- **الموقع `site/`** يُبنى من `data/exports/public/` فقط؛ لا تقرأ سكربتاته `data/knowledge` أو `data/raw` أو `takhrij_hints`.

## 7. الوكلاء والمهارات
- الوكلاء في `.opencode/agents/`: `project-architect`, `arabic-ocr-specialist`, `historical-text-researcher`, `hadith-references-researcher`, `knowledge-taxonomy-engineer`, `image-research-specialist`, `data-engineer`, `medical-safety-reviewer`, `qa-release-engineer`.
- المهارات في `.opencode/skills/<id>/SKILL.md` (20 مهارة)؛ استدعِ المهارة المناسبة قبل تنفيذ مهمة تخصصية.
- عند إضافة كتاب جديد: انسخ `config/book.json` إلى إعداد كتاب جديد أو غيّر `source_pdf.path`، ثم أعد تشغيل السلسلة؛ الكود والمعجم قابلان لإعادة الاستخدام.

## 8. الحالة الحالية والحدود (v0.2.0)
- OCR مكتمل على كل الصفحات بمحرك Nuqta؛ الصفحات الأربع الفارغة (40، 614–616) رُوجعت وقُبلت «لا نص» في `data/review/ocr_reviewed.json`؛ 51 صفحة موسومة (48 عالية) تحتاج مراجعة بشرية، منها ص 238 الباهتة.
- استخراج الكيانات والادعاءات آلي بقواعد `rule_based_v1` ويحتاج مراجعة.
- **لا يوجد أي تخريج خارجي متحقق للأحاديث**، وحقول `grade/grade_by/grade_source` تبقى فارغة. تلميحات حواشي المحقق (618؛ 236 مرتبطة بحديث؛ 315 ذات حكم للمحقق/نقله) محلية فقط وغير منشورة وليست أحكاماً معتمدة.
- **الأسماء العلمية:** 98/98 متحقق من الاسم اللاتيني/الكيميائي خارجياً (GBIF + iNaturalist + PubChem)؛ التعريف التاريخي للاسم العربي يبقى تقدير المشروع. حالات ذات تحفظ: shabram، wormwood، والمرادفات.
- **الصور:** 240 صورة حرة (225 كومنز · 12 iNaturalist · 3 Openverse)؛ 223 في النطاق العام و17 لعناصر معجمية غير واردة في المتن (محلية/all فقط)؛ `ibn_bakhtishu` بلا صورة. الصور توضيحية مرشحة وليست تحققاً تصنيفياً.
- **الصفحة:** `site/` مبنية ومختبرة (37 اختباراً، 25/25 فحص قبول).
- **الحدود:** حقوق مقدمات الطبعة (1–10) وفهرسها (599–617) وحواشي المحقق وصور المسح غير محسومة → محلية فقط.
