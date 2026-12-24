# موسوعة الطب النبوي الرقمية — Prophetic-Medicine-Knowledge-Base

قاعدة بيانات معرفية عربية مفتوحة المصدر لكتاب **«الطب النبوي» لابن قيم الجوزية** (ت 751هـ/1350م)، مبنية من نسخة PDF مصوّرة (617 صفحة، بلا طبقة نصية) عبر OCR عربي محلي فائق الجودة، ومصنّفة ومترابطة وقابلة للبحث والتصدير والاستخدام في التطبيقات والمواقع وأنظمة RAG والتدريب.

[English](README_EN.md) · [التوثيق](docs/) · [تقرير التغطية](docs/coverage-report.md) · [المساهمة](CONTRIBUTING.md) · [التراخيص](#-التراخيص-والنشر)

> ⚠️ **تنبيه:** المشروع للبحث التراثي والتعليم وتقنية البيانات. ليس مصدراً للتشخيص أو العلاج، ولا يُعد تخريجاً شرعياً معتمداً للأحاديث. الاستخراج آلي ويحتاج مراجعة بشرية.

---

## ✨ ماذا يوجد هنا؟

| المخرج | المسار | الوصف |
|---|---|---|
| 🗄️ قاعدة SQLite | `data/database/pmkb.sqlite` (محلي) · `data/exports/public/` | 33 جدولاً مترابطاً مع بحث FTS5 عربي |
| 📄 النص المستخرج كاملاً | `data/exports/all/` (محلي) · `data/exports/public/` (عام: ص 11–598) | 3 طبقات: خام → منظّم → بطاقات اقتباسية |
| 🧠 البطاقات المعرفية | `data/exports/public/json/knowledge_cards.json` (نسخة العمل المحلية: `data/knowledge/cards.json`) | 237 بطاقة اقتباسية مربوطة بالمقاطع (عامة: 232) |
| 🧩 الكيانات والادعاءات | `data/exports/public/jsonl/` (نسخة العمل: `data/knowledge/`) | 237 عنصراً ظهر في النص، 5485 جملة مصنفة، 5944 علاقة |
| 🕌 الأحاديث والآيات | `data/exports/public/jsonl/hadiths.jsonl` · `quran_references.jsonl` | 383 حديثاً منقولاً نصياً (بدون تخريج خارجي) و136 مرجعاً قرآنياً (منها 119 بسورة وآية) |
| 🖼️ الصور | `data/images/` | 7 صورة خارجية بترخيص حر موثق + لوحات الطبعة محلياً (غير منشورة) |
| 🔎 RAG | `data/exports/rag/` | 625 مقطعاً عاماً جاهزاً للاسترجاع |
| 🎓 التدريب | `data/exports/training/` | 1527 مثالاً مستخرجاً حتمياً بإسناد كامل (بدون بيانات اصطناعية) |
| 🤖 وكلاء ومهارات | `.opencode/agents/` · `.opencode/skills/` | 9 وكلاء و20 مهارة قابلة لإعادة الاستخدام مع كتب أخرى |

## 📊 الأرقام الفعلية (من `docs/coverage-report.md` المولَّد آلياً)

| المؤشر | القيمة |
|---|---|
| صفحات PDF | 617 (كلها صور، بلا طبقة نصية) |
| صفحات استُخرج نصها بـ OCR | 613 |
| صفحات بلا نص مستخرج (ليست فشلاً: لوحة فوتوغرافية + صفحات بيضاء/باهتة) | 1 لوحة فوتوغرافية (ص 40) ضمنها؛ والبقية صفحات بيضاء/باهتة (238، 614–616) |
| صفحات تحتاج مراجعة بشرية (أولوية عالية/متوسطة) | 51 |
| الفصول / الأقسام | 20 / 290 |
| المقاطع (عامة) | 699 (عامة: 672) |
| العناصر الظاهرة في النص | 237 من 259 في المعجم |
| نباتات · أغذية · أمراض/أعراض · طرق علاج | 40 · 47 · 46 · 17 |
| أسماء علمية مرشحة | 88 (موسومة بدرجة تحقق) |
| الادعاءات المصنفة | 5485 (author_statement 3767 · quoted_other 1243 · hadith 337 · quran_verse 111 · transmitted_experience 15 · author_inference 12) |
| الأحاديث المستخرجة / المتحقق منها خارجياً | 383 / **0** |
| المراجع القرآنية | 136 |
| الوصفات والتركيبات المرشحة | 16 |
| البطاقات المعرفية | 237 |
| الصور القابلة للنشر | 7 |
| فحوص الجودة | 20 / 21 ناجحة |

> جميع الأرقام محسوبة من قاعدة البيانات بعد التنفيذ الفعلي؛ لا تقديرات.

## 🚀 البدء السريع

### استخدام البيانات الجاهزة (بدون PDF أو OCR)
```bash
git clone <repo-url> && cd prophetic-medicine-kb
pip install -e ".[core,exports]"

# 1) بحث عربي مباشر
python -m pmkb search "الحبة السوداء"
python -m pmkb search "الحبه السوداء"     # همزة/تاء مربوطة غير مؤثرة
python -m pmkb search "الحجامة" --kind passage

# 2) أمثلة التكامل
python examples/python/query.py black_seed
node examples/node/query.mjs honey
```
> إن لم تكن `data/database/pmkb.sqlite` موجودة (غير مرفوعة)، استخدم `data/database/pmkb.sqlite` المحلي المبني بـ `python -m pmkb build-db`، أو تصديرات JSON/JSONL في `data/exports/public/`.

### إعادة البناء الكامل من PDF
```bash
# 1) ضع الملف: ../الطب النبوي لابن القيم الجوزية - مصور.pdf  أو  data/input/  أو PMKB_PDF
# 2) جهّز أدوات OCR المحلية (مرة واحدة، غير مرفوعة): راجع tools/README.md
python -m pmkb inspect
python -m pmkb ocr --workers 4          # Nuqta-Arabic-OCR 0.8B عبر llama.cpp/CUDA، قابل للاستكمال
python -m pmkb run-all                  # quality → structure → extract → knowledge → images → db → export → rag → training → validate
python -m pytest -q
```

### أوامر CLI
| الأمر | الوظيفة |
|---|---|
| `inspect` | فحص PDF: الصفحات، الفهرس المدمج، الصور |
| `ocr [--pages 13,56 --force --workers 4]` | تشغيل/إعادة تشغيل OCR |
| `quality-assess` | تقييم جودة OCR وبناء قائمة المراجعة |
| `structure` | بناء الفصول والأقسام والمقاطع |
| `extract` | استخراج الكيانات والادعاءات والأحاديث والآيات والوصفات |
| `images` | تحليل صور الكتاب (لوحات فوتوغرافية + مقترحات قصّ) |
| `knowledge` | إنشاء البطاقات المعرفية |
| `build-db [--db PATH]` | بناء قاعدة SQLite |
| `export [--formats json,jsonl,csv,parquet] [--public-only]` | التصدير |
| `rag` / `training-set` | مجموعة RAG / مجموعة التدريب |
| `validate` / `report` | فحوص القبول + تقرير التغطية |
| `search "..." [--kind]` | بحث عربي |
| `run-all` | تشغيل كل المراحل بعد OCR |

## 🏗️ المعمارية باختصار
```text
PDF مصوّر ─inspect→ 617 صفحة + فهرس 310 مدخلاً
   └─ocr (Nuqta-Arabic-OCR 0.8B, 100% محلي)→ data/raw/ocr/pNNNN.json        [الطبقة 1: الخام]
          └─quality-assess→ قائمة مراجعة بشرية
          └─structure→ 20 فصلاً · 290 قسماً · 699 مقطعاً              [الطبقة 2: المنظّم]
                 └─extract→ كيانات · ادعاءات مصنفة · أحاديث · آيات · وصفات · تحذيرات
                        └─knowledge→ 237 بطاقة اقتباسية مربوطة بالمقاطع [الطبقة 3: المعرفة]
                               └─images→ manifest (7 صور حرة + لوحات الطبعة محلياً)
                               └─build-db→ SQLite + FTS5 → export → RAG → training → validate
```

- **قرار OCR:** جُرّبت Tesseract 5.4 (ara best) وPaddleOCR 2.10 (ar) فأخفقتا على النص المشكول؛ اعتُمد **Nuqta-Arabic-OCR 0.8B** (HuggingFace، Apache-2.0، CER 0.117 على KITAB-Bench) عبر **llama.cpp** على RTX 2050. التفاصيل في `docs/extraction/ocr-evaluation.md`.
- **الأمانة المصدرية:** كل ادعاء نصه حرفي من مقطعه المصدر مع `source_page` و`source_passage_id`؛ لا إضافة معلومات من خارج الكتاب.
- **فصل تام:** الحديث المنقول ≠ كلام ابن القيم ≠ النقل عن الغير ≠ التجربة ≠ الاستنتاج ≠ المعلومة الحديثة. حالة الدليل الحديث `not_reviewed` افتراضاً، والتنبيهات الحديثة من إعداد المشروع بمصدر `project_curation`.
- **لا اختراع:** لا أحكام حديث، ولا جرعات، ولا أسماء علمية «مؤكدة» — الحقول غير المتحققة فارغة أو موسومة.
- **قابلية التوسعة:** أضف كتاباً جديداً عبر `config/book.json` ومعجم/تصنيف قابلين لإعادة الاستخدام.

## 🔎 البحث العربي
- فهرس FTS5 على نص مطبع (`body_norm`) منفصل عن النص المعروض (`body`).
- توحيد: أ/إ/آ/ٱ→ا، ى/ئ→ي، ؤ→و، ة→ه، إزالة التشكيل والتطويل، أرقام هندية→لاتينية.
- بحث بالبادئات من FTS + بحث جزئي داخل الكلمة عبر `LIKE` على النص المطبع.
- أمثلة: `"الحبة السوداء"` ≡ `"الحبه السودا"` ≡ `"الحبةالسوداء"`؛ `"زنجبيل"` ≡ `"الزنجبيل"`؛ `"التلبيه"` (جزئي).

## 🔌 التكامل
- **Python:** `sqlite3` مباشرة أو `from pmkb.search import search, get_entity` — مثال `examples/python/query.py`.
- **Node.js:** `node:sqlite` بلا تبعيات — مثال `examples/node/query.mjs`.
- **Android/Kotlin:** `examples/android/EntityRepository.kt` + `README.md`.
- **RAG:** `data/exports/rag/corpus_public.jsonl` + متجهات محلية اختيارية (`scripts/build_embeddings.py`).
- **REST API:** غير مطلوب؛ البيانات مستقلة وقابلة للتغليف بأي إطار.
- تفاصيل: `docs/integration/README.md`.

## 📁 بنية المستودع
```text
prophetic-medicine-kb/
├── .opencode/            وكلاء (9) + مهارات (20) + إعداد OpenCode
├── .github/              workflows (CI, Release) + قوالب Issues
├── AGENTS.md             تعليمات الوكلاء الرئيسية
├── config/               book.json · pipeline/ · taxonomy/ (هرمي + معجم 253 عنصراً) · sources/
├── data/
│   ├── processed/        (محلي) structure.json · passages.jsonl · pages_text.jsonl · page_quality.json
│   ├── knowledge/        (محلي) entities · claims · hadiths · quran_references · recipes · relations · safety_notes · cards
│   ├── exports/          public/ (JSON/JSONL/CSV/Parquet + pmkb_public.sqlite) · all/ (محلي) · rag/ · training/
│   ├── database/         pmkb.sqlite (محلي)
│   ├── images/           external/ (7 صور حرة) · book/ (لوحات الطبقة محلياً — غير منشورة) · manifest.json
│   ├── review/           قوائم المراجعة والتقارير (validation_report, coverage, ocr_review_queue…)
│   └── release_policy.json
├── docs/                 architecture · data-model · extraction · citations · integration · coverage-report
├── examples/             python · node · android
├── schemas/              sqlite_schema.sql + JSON Schemas
├── scripts/              build_lexicon · fetch_openverse_images · build_attribution · build_embeddings · run_pipeline
├── src/pmkb/             الكود (15 وحدة)
├── tests/                pytest (وحدة + قبول على البيانات)
├── tools/README.md       تعليمات الأدوات المحلية (llama.cpp + Nuqta + Tesseract/Paddle)
├── README.md · README_AR.md · README_EN.md · CHANGELOG.md
└── LICENSE · LICENSE-CODE · LICENSE-DATA · ATTRIBUTION.md · THIRD_PARTY_NOTICES.md · CITATION.cff · CONTRIBUTING · SECURITY · CODE_OF_CONDUCT
```

## 🖼️ الصور
- **صور الكتاب:** صفحة 40 لوحة فوتوغرافية كاملة (أعشاب/بهارات) ضمن فاصل «القسم الأول» — اكتُشفت وقُصّت محلياً (`data/images/book/`)، لكن حقوقها للطبعة → `publication_status=needs_review` وغير منشورة. الصفحات 238 و614–616 بيضاء/باهتة (آثار مسح ضوئي) فلم يُستخرج منها نص.
- **صور خارجية:** 7 صور توضيحية (الحبة السوداء، الحلبة، السنا، السواك، الحناء، الزنجبيل، الثوم) بترخيص CC BY-SA من Openverse/Wikimedia مع نسبة كاملة في `ATTRIBUTION.md`. الهوية النباتية «ترشيح توضيحي» لم يتحقق منه مختص تصنيف. تحديد المعدل (429) منع إثراء المزيد أثناء البناء — مسجّل في `data/images/external_manifest.json`.

## ⚠️ الحدود الصريحة (v0.1.0)
1. **لا تخريج خارجي متحقق لأي حديث** (`grade/grade_by/grade_source/external_url` فارغة؛ `verification_status=not_verified_externally`). تخريج المحقق المطبوع يظهر داخل OCR الحواشي فقط ولم يُدمج.
2. **الاستخراج الآلي `rule_based_v1` غير مراجع بشرياً**: تصنيف الادعاءات والوصفات المرشحة والعلاقات قد يحتوي أخطاء؛ استخدم قوائم المراجعة في `data/review/`.
3. **الأسماء العلمية ترشيحات** (`commonly_identified` / `genus_level` / `uncertain`) لم تُتحقق من قواعد تصنيف خارجية.
4. **الهوامش التحريرية للطبعة** (أرقام تخريج المحقق) تظهر ضمن النص المستخرج للصفحات 11–598 وقد تحتاج تنقية قبل أي نشر تجاري.
5. **المراجعة البشرية لصفحات OCR الموسومة** (51 صفحة) لم تكتمل.
6. **الادعاءات الطبية الحديثة:** لم تُراجع أي ادعاءات مقابل الأدلة المعاصرة (`modern_evidence_status=not_reviewed`).

## ⚖️ التراخيص والنشر
| العنصر | الترخيص / الحالة |
|---|---|
| الكود (`src/`, `scripts/`, `tests/`, `examples/`) | **MIT** (`LICENSE-CODE`) |
| متن الكتاب المستخرج (ص 11–598) | **الملك العام / CC0** حيث ينطبق (`LICENSE-DATA`) |
| مقدمة الطبعة (ص 1–10) وفهرسها (599–617) وحواشيها وصورها | **حقوق غير محسومة — محلي فقط، غير منشور** |
| الصور الخارجية | تراخيص فردية (CC BY-SA) موثقة في `ATTRIBUTION.md` وجدول `images` |
| أدوات/Nuqta/llama.cpp | راجع `THIRD_PARTY_NOTICES.md` (PyMuPDF AGPL-3.0 كاعتمادية خارجية) |

- سياسة النشر التفصيلية: `data/release_policy.json`. التصدير العام (`data/exports/public/`) يستبعد تلقائياً كل ما هو خارج نطاق النشر.
- **لا ترفع** PDF الأصلي أو أوزان النماذج أو `data/raw/` أو `data/exports/all/` إلى GitHub (مستبعدة في `.gitignore`).

## 🙏 شكر وتقدير
- **Nuqta-Arabic-OCR 0.8B** (Salah AlHaismawi et al., Apache-2.0) و**KITAB-Bench** (MBZUAI ORYX) و**llama.cpp** (ggml-org, MIT) و**PyMuPDF** (Artifex) و**Openverse / Wikimedia Commons** ومساهمي الصور.
- المؤلف ابن قيم الجوزية (ت 751هـ) والمحقق/الناشر لم يُعرَّف اسمهما في بيانات PDF.

## 📚 الاستشهاد
استخدم `CITATION.cff` أو:
> Prophetic-Medicine-KB contributors (2026). *Prophetic-Medicine-Knowledge-Base (v0.1.0): extracted text, knowledge cards, SQLite database and RAG/training datasets from Al-Tibb al-Nabawi*. Open-source dataset.
