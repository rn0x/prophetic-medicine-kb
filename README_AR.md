# موسوعة الطب النبوي الرقمية — Prophetic-Medicine-Knowledge-Base

قاعدة بيانات معرفية عربية مفتوحة المصدر لكتاب **«الطب النبوي» لابن قيم الجوزية** (ت 751هـ/1350م)، مبنية من نسخة PDF مصوّرة (617 صفحة، بلا طبقة نصية) عبر OCR عربي محلي فائق الجودة، ومصنّفة ومترابطة وقابلة للبحث والتصدير والاستخدام في التطبيقات والمواقع وأنظمة RAG والتدريب — مع **تحقق خارجي من الأسماء العلمية** و**240 صورة توضيحية حرة الترخيص** و**صفحة عرض تفاعلية**.

[English](README_EN.md) · [صفحة العرض التفاعلية](site/README.md) · [التوثيق](docs/) · [تقرير التغطية](docs/coverage-report.md) · [تقرير الإثراء والتحقق](docs/enrichment-report.md) · [المساهمة](CONTRIBUTING.md)

> ⚠️ **تنبيه:** المشروع للبحث التراثي والتعليم وتقنية البيانات. ليس مصدراً للتشخيص أو العلاج، ولا يُعد تخريجاً شرعياً معتمداً للأحاديث. الاستخراج آلي ويحتاج مراجعة بشرية.

---

## ✨ ماذا يوجد هنا؟

| المخرج | المسار | الوصف |
|---|---|---|
| 🗄️ قاعدة SQLite | `data/database/pmkb.sqlite` (محلي) · `data/exports/public/pmkb_public.sqlite` | 35 جدول بيانات + `meta`، بحث FTS5 عربي، تحقق الأسماء العلمية |
| 📄 النص المستخرج كاملاً | `data/exports/all/` (محلي) · `data/exports/public/` (عام: ص 11–598) | 3 طبقات: خام → منظّم → بطاقات اقتباسية |
| 🧠 البطاقات المعرفية | `data/exports/public/json/knowledge_cards.json` | 237 بطاقة اقتباسية مربوطة بالمقاطع (عامة: 232) |
| 🧩 الكيانات والادعاءات | `data/exports/public/jsonl/` | 237 عنصراً ظهر في النص (من معجم 259)، 5,485 جملة مصنفة، 5,944 علاقة |
| 🕌 الأحاديث والآيات | `data/exports/public/jsonl/hadiths.jsonl` · `quran_references.jsonl` | 383 حديثاً منقولاً نصياً (بدون تخريج خارجي متحقق) و136 مرجعاً قرآنياً (منها 119 بسورة وآية) |
| 🔬 التحقق العلمي | `data/exports/public/jsonl/taxonomy_verifications.jsonl` · `docs/taxonomy-verification.md` | 98 / 98 اسماً لاتينياً/كيميائياً متحققاً خارجياً (GBIF + iNaturalist + PubChem؛ 88 ضمن العناصر العامة) |
| 🖼️ الصور | `data/images/external/` · `data/exports/public/jsonl/images.jsonl` · `ATTRIBUTION.md` | **240 صورة توضيحية** حرة الترخيص (225 ويكيميديا كومنز · 12 iNaturalist · 3 Openverse) — 223 منها في التصدير العام؛ + 61 صورة/قصّة من الطبعة محلية غير منشورة |
| 🗒️ تلميحات حواشي المحقق | `data/knowledge/takhrij_hints_local.jsonl` (محلي فقط) | 618 تلميحاً (236 مرتبطة بحديث، 315 فيها حكم للمحقق/نقله) — **لا تُنشر** ولا تُدمج في `grade*` |
| 🖥️ صفحة عرض تفاعلية | `site/index.html` | بحث عربي فوري، عناصر، بطاقات، فصول، أحاديث، قرآن، ادعاءات، سلامة، وصفات، شبكة معرفة، أمثلة استخدام — بلا CDN |
| 🔎 RAG | `data/exports/rag/` | 625 مقطعاً عاماً جاهزاً للاسترجاع |
| 🎓 التدريب | `data/exports/training/` | 1,527 مثالاً مستخرجاً حتمياً بإسناد كامل (بدون بيانات اصطناعية) |
| 🤖 وكلاء ومهارات | `.opencode/agents/` · `.opencode/skills/` | 9 وكلاء و20 مهارة قابلة لإعادة الاستخدام مع كتب أخرى |

## 📊 الأرقام الفعلية (من `docs/coverage-report.md` المولَّد آلياً)

| المؤشر | القيمة |
|---|---|
| صفحات PDF | 617 (كلها صور، بلا طبقة نصية) |
| صفحات استُخرج نصها بـ OCR | 613 |
| صفحات أعادت نصاً فارغاً (رُوجعت وقُبلت «لا نص» في `ocr_reviewed.json`) | 4: ص 40 لوحة فوتوغرافية كاملة + ص 614–616 بيضاء/باهتة |
| صفحات تحتاج مراجعة بشرية (عالية/متوسطة) | 51 (عالية: 48) — تشمل ص 238 الباهتة |
| الفصول / الأقسام | 20 / 290 (286 عنواناً متحققاً من 310) |
| المقاطع (عامة) | 699 (672) |
| العناصر الظاهرة في النص | 237 من 259 في المعجم |
| نباتات · أغذية · أمراض/أعراض · طرق علاج | 40 · 47 · 46 · 17 |
| أسماء علمية (العناصر الظاهرة) | 88: commonly_identified 71 · genus_level 15 · uncertain 2 |
| التحقق الخارجي للأسماء العلمية (كل المعجم) | **98 / 98**: 70 مقبول · 15 جنس · 3 مرادف · 2 مستخدم مع تحفظ GBIF · 3 متعدد المرشحين · 5 هوية كيميائية |
| الادعاءات المصنفة | 5,485 (author_statement 3767 · quoted_other 1243 · hadith 337 · quran_verse 111 · transmitted_experience 15 · author_inference 12) |
| الأحاديث المستخرجة / المتحقق منها خارجياً | 383 / **0** |
| تلميحات حواشي المحقق (محلية، غير منشورة) | 618 تلميحاً · 236 مرتبطة بحديث · 315 ذات حكم للمحقق/نقله |
| المراجع القرآنية | 136 (119 بسورة وآية) |
| الوصفات والتركيبات المرشحة | 16 |
| البطاقات المعرفية | 237 (عامة: 232) |
| الصور القابلة للنشر | 240 (225 ويكيميديا كومنز · 12 iNaturalist · 3 Openverse) — عامة: 223 |
| فحوص القبول | **25 / 25 ناجحة** (`python -m pmkb validate`) |
| اختبارات pytest | 37 اختباراً |

> جميع الأرقام محسوبة من قاعدة البيانات بعد التنفيذ الفعلي؛ لا تقديرات. الفرق بين القاعدة المحلية والتصدير العام موثق (ص 11–598، والعناصر غير المعجمية فقط).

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

# 3) صفحة العرض التفاعلية (بدون خادم أيضاً: افتح site/index.html)
python -m http.server 8000    # http://localhost:8000/site/
```

### إعادة البناء الكامل من PDF
```bash
# 1) ضع الملف: ../الطب النبوي لابن القيم الجوزية - مصور.pdf  أو  data/input/  أو PMKB_PDF
# 2) جهّز أدوات OCR المحلية (مرة واحدة، غير مرفوعة): راجع tools/README.md
python -m pmkb inspect
python -m pmkb ocr --workers 4          # Nuqta-Arabic-OCR 0.8B عبر llama.cpp/CUDA، قابل للاستكمال
python -m pmkb run-all                  # quality → structure → extract → knowledge → images → db → export → rag → training → validate

# 3) الإثراء والتحقق (v0.2.0)
python scripts/verify_taxonomy.py       # GBIF + iNaturalist + PubChem
python scripts/enrich_images.py         # ويكيميديا كومنز + iNaturalist (+ Openverse إن توفر)
python scripts/extract_takhrij_hints.py # حواشي المحقق — محلية فقط
python scripts/build_site.py            # صفحة العرض من التصدير العام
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
| `images` | تحليل صور الكتاب (لوحات فوتوغرافية + مقترحات قصّ) ودمج الصور الخارجية |
| `knowledge` | إنشاء البطاقات المعرفية |
| `build-db [--db PATH] [--public-only]` | بناء قاعدة SQLite |
| `export [--formats json,jsonl,csv,parquet] [--public-only]` | التصدير (all + public افتراضياً) |
| `rag` / `training-set` | مجموعة RAG / مجموعة التدريب |
| `validate` / `report` | فحوص القبول + تقرير التغطية |
| `search "..." [--kind]` | بحث عربي |
| `run-all` | تشغيل كل المراحل بعد OCR |

## 🏗️ المعمارية باختصار
```text
PDF مصوّر ─inspect→ 617 صفحة + فهرس 310 مدخلاً
   └─ocr (Nuqta-Arabic-OCR 0.8B, 100% محلي)→ data/raw/ocr/pNNNN.json        [الطبقة 1: الخام]
          └─quality-assess→ قائمة مراجعة بشرية (+ ocr_reviewed.json للصفحات الفارغة)
          └─structure→ 20 فصلاً · 290 قسماً · 699 مقطعاً              [الطبقة 2: المنظّم]
                 └─extract→ كيانات · ادعاءات مصنفة · أحاديث · آيات · وصفات · تحذيرات
                        └─knowledge→ 237 بطاقة اقتباسية مربوطة بالمقاطع [الطبقة 3: المعرفة]
                               └─images (+ enrich_images) → 240 صورة حرة + 61 محلية
                               └─verify_taxonomy → 98/98 تحقق خارجي (taxonomy_verifications)
                               └─extract_takhrij_hints → 618 تلميحاً محلياً (غير منشور)
                               └─build-db → SQLite + FTS5 → export → RAG → training → validate
                               └─build_site → site/ (231 عنصراً · 226 بطاقة · شبكة معرفة · بحث)
```

- **قرار OCR:** جُرّبت Tesseract 5.4 (ara best) وPaddleOCR 2.10 (ar) فأخفقتا على النص المشكول؛ اعتُمد **Nuqta-Arabic-OCR 0.8B** (HuggingFace، Apache-2.0، CER 0.117 على KITAB-Bench) عبر **llama.cpp** على RTX 2050. التفاصيل في `docs/extraction/ocr-evaluation.md`.
- **الأمانة المصدرية:** كل ادعاء نصه حرفي من مقطعه المصدر مع `source_page` و`source_passage_id`؛ لا إضافة معلومات من خارج الكتاب.
- **فصل تام:** الحديث المنقول ≠ كلام ابن القيم ≠ النقل عن الغير ≠ التجربة ≠ الاستنتاج ≠ المعلومة الحديثة. حالة الدليل الحديث `not_reviewed` افتراضاً، والتنبيهات الحديثة من إعداد المشروع بمصدر `project_curation`.
- **التحقق العلمي vs التعريف التاريخي:** `taxonomy_verifications` تثبت صحة الاسم اللاتيني/الكيميائي خارجياً؛ `entities.scientific_name_status` يبقى تقدير المشروع لتعيين الاسم العربي التاريخي على النوع. التفصيل في `docs/enrichment-report.md`.
- **لا اختراع:** لا أحكام حديث، ولا جرعات، ولا أسماء علمية «مؤكدة» بلا تحقق.
- **قابلية التوسعة:** أضف كتاباً جديداً عبر `config/book.json` ومعجم/تصنيف قابلين لإعادة الاستخدام.

## 🔎 البحث العربي
- فهرس FTS5 على نص مطبع (`body_norm`) منفصل عن النص المعروض (`body`).
- توحيد: أ/إ/آ/ٱ→ا، ى/ئ→ي، ؤ→و، ة→ه، إزالة التشكيل والتطويل، أرقام هندية→لاتينية.
- بحث بالبادئات من FTS + بحث جزئي داخل الكلمة عبر `LIKE` على النص المطبع.
- أمثلة: `"الحبة السوداء"` ≡ `"الحبه السودا"` ≡ `"الحبةالسوداء"`؛ `"زنجبيل"` ≡ `"الزنجبيل"`؛ `"التلبيه"` (جزئي).
- صفحة العرض تضيف بحثاً فورياً في كل البيانات (`Ctrl+K`) بنفس التطبيع.

## 🔌 التكامل
- **Python:** `sqlite3` مباشرة أو `from pmkb.search import search, get_entity` — مثال `examples/python/query.py`.
- **Node.js:** `node:sqlite` بلا تبعيات — مثال `examples/node/query.mjs`، و`better-sqlite3` في أمثلة صفحة العرض.
- **Android/Kotlin:** `examples/android/EntityRepository.kt` + `README.md`.
- **RAG:** `data/exports/rag/corpus_public.jsonl` + متجهات محلية اختيارية (`scripts/build_embeddings.py`).
- **صفحة جاهزة:** `site/` — يمكن نشرها على GitHub Pages من جذر المستودع (انظر `site/README.md`).
- تفاصيل: `docs/integration/README.md`.

## 📁 بنية المستودع
```text
prophetic-medicine-kb/
├── .opencode/            وكلاء (9) + مهارات (20) + إعداد OpenCode
├── .github/              workflows (CI, Release) + قوالب Issues
├── AGENTS.md             تعليمات الوكلاء الرئيسية
├── config/               book.json · pipeline/ · taxonomy/ (هرمي + معجم 253 عنصراً) · sources/ (17 مصدراً) · images/targets.json
├── data/
│   ├── processed/        (محلي) structure.json · passages.jsonl · pages_text.jsonl · page_quality.json
│   ├── knowledge/        (محلي) entities · claims · hadiths · quran_references · recipes · relations · safety_notes · cards · taxonomy_verification.json · takhrij_hints_local.jsonl
│   ├── exports/          public/ (JSON/JSONL/CSV/Parquet + pmkb_public.sqlite) · all/ (محلي) · rag/ · training/
│   ├── database/         pmkb.sqlite (محلي)
│   ├── images/           external/ (240 صورة حرة) · book/ (لوحات الطبعة محلياً — غير منشورة) · external_manifest.json · manifest.json (محلي)
│   ├── review/           قوائم المراجعة والتقارير (validation_report, coverage, ocr_review_queue, ocr_reviewed…)
│   └── release_policy.json
├── docs/                 architecture · data-model · extraction · citations · integration · coverage-report · taxonomy-verification · enrichment-report · release-notes-v0.2.0
├── examples/             python · node · android
├── schemas/              sqlite_schema.sql + JSON Schemas
├── scripts/              build_lexicon · verify_taxonomy · enrich_images · extract_takhrij_hints · build_attribution · build_site · build_embeddings · fill_readmes · run_pipeline (+ fetch_openverse_images القديم)
├── site/                 index.html · assets/{style.css,app.js,data.js,img,fonts} · data/ · README.md · manifest.json
├── src/pmkb/             الكود (15 وحدة)
├── tests/                pytest (37 اختباراً: وحدة + قبول على البيانات + التحقق + الموقع)
├── tools/README.md       تعليمات الأدوات المحلية (llama.cpp + Nuqta + Tesseract/Paddle)
├── README.md · README_AR.md · README_EN.md · CHANGELOG.md
└── LICENSE · LICENSE-CODE · LICENSE-DATA · ATTRIBUTION.md · THIRD_PARTY_NOTICES.md · CITATION.cff · CONTRIBUTING · SECURITY · CODE_OF_CONDUCT
```

## 🖼️ الصور والتحقق العلمي (v0.2.0)
- **صور الكتاب:** صفحة 40 لوحة فوتوغرافية كاملة (أعشاب/بهارات) ضمن فاصل «القسم الأول» — قُصّت محلياً (`data/images/book/`)، لكن حقوقها للطبعة → `publication_status=needs_review` وغير منشورة. الصفحات 238 و614–616 باهتة/بيضاء (238 أعادت 50 حرفاً غير موثوق وباقية للمراجعة؛ 614–616 قُبلت «لا نص»).
- **الصور الخارجية (240):** ويكيميديا كومنز 225 (عبر صورة مقالة ويكيبيديا الرئيسية + التحقق من ترخيص الملف في كومنز) · iNaturalist 12 (ملاحظات بحثية Research Grade بتراخيص CC0/CC BY/CC BY-SA) · Openverse 3 (مُبقاة من v0.1.0). رُفضت تراخيص NC/ND/GFDL وملفات الويكي المحلية. كل صورة لها مؤلف وترخيص ورابط مصدر في `ATTRIBUTION.md` وجدول `images`؛ الهوية «صورة توضيحية مرشحة» وليست تحققاً تصنيفياً. 223 صورة مرتبطة بعناصر التصدير العام و17 لعناصر معجمية غير واردة في المتن (محلية/all فقط). الهدف `ibn_bakhtishu` بلا صورة (مرشح صغير + 429).
- **التحقق العلمي (98/98):** GBIF Backbone (93 اسماً تصنيفياً) + iNaturalist (تحقق مساند) + PubChem (5 مواد كيميائية/معدنية). التقرير التفصيلي: `docs/taxonomy-verification.md`؛ السرد والحدود: `docs/enrichment-report.md`.

## ⚠️ الحدود الصريحة (v0.2.0)
1. **لا تخريج خارجي متحقق لأي حديث** (`grade/grade_by/grade_source/external_url` فارغة؛ `verification_status=not_verified_externally`). استُخرجت تلميحات حواشي المحقق محلياً فقط (618؛ 236 مرتبطة بحديث؛ 315 بحكم للمحقق/نقله) ولا تُنشر ولا تُعد أحكاماً معتمدة ولا تُدمج في `grade*`.
2. **الاستخراج الآلي `rule_based_v1` غير مراجع بشرياً بالكامل**: تصنيف الادعاءات والوصفات المرشحة والعلاقات قد يحتوي أخطاء؛ استخدم قوائم المراجعة في `data/review/`.
3. **التحقق العلمي يثبت الاسم اللاتيني/الكيميائي فقط**: لا يثبت أن الاسم العربي التاريخي في الكتاب يعادل النوع نفسه؛ التعريف التاريخي يبقى تقدير المشروع (`commonly_identified` / `genus_level` / `uncertain`). حالات ذات تحفظ: `shabram` (Euphorbia spp.)، `wormwood` (GBIF DOUBTFUL)، الأسماء المرادفة (`costus` → Dolomiaea costus، `lentil` → Vicia lens، `almond` → Prunus amygdalus).
4. **الصور توضيحية مرشحة**: ليست تحققاً تصنيفياً؛ بعضها عام/تاريخي (أمراض، أعلام، مخطوطات)؛ 17 صورة لعناصر معجمية غير واردة في المتن (غير عامة).
5. **الهوامش التحريرية للطبعة** (أرقام تخريج المحقق) تظهر ضمن النص المستخرج للصفحات 11–598 وقد تحتاج تنقية قبل أي نشر تجاري.
6. **المراجعة البشرية لصفحات OCR الموسومة** (51 صفحة) لم تكتمل، والمراجعة البشرية للصفحات الأربع الفارغة اقتصرت على قبولها «لا نص».
7. **الادعاءات الطبية الحديثة:** لم تُراجع أي ادعاءات مقابل الأدلة المعاصرة (`modern_evidence_status=not_reviewed`).

## ⚖️ التراخيص والنشر
| العنصر | الترخيص / الحالة |
|---|---|
| الكود (`src/`, `scripts/`, `tests/`, `examples/`, `site/` HTML/CSS/JS) | **MIT** (`LICENSE-CODE`) |
| متن الكتاب المستخرج (ص 11–598) وبيانات المشروع | **الملك العام / CC0** حيث ينطبق (`LICENSE-DATA`) |
| مقدمة الطبعة (ص 1–10) وفهرسها (599–617) وحواشيها وصورها | **حقوق غير محسومة — محلي فقط، غير منشور** |
| الصور الخارجية (240) | تراخيص فردية: CC0 / Public Domain / CC BY / CC BY-SA فقط — موثقة في `ATTRIBUTION.md` وجدول `images` |
| خطوط صفحة العرض (Amiri · IBM Plex Sans Arabic) | SIL OFL 1.1 — `site/assets/fonts/LICENSE-NOTICE.md` |
| أدوات/Nuqta/llama.cpp/PyMuPDF | راجع `THIRD_PARTY_NOTICES.md` (PyMuPDF AGPL-3.0 كاعتمادية خارجية) |
| مصادر التحقق (GBIF · iNaturalist · PubChem) | بيانات موثقة الإسناد وفق تراخيصها؛ انظر `THIRD_PARTY_NOTICES.md` |

- سياسة النشر التفصيلية: `data/release_policy.json`. التصدير العام (`data/exports/public/`) والقاعدة العامة يطبقان نفس الفلاتر ويستبعدان تلقائياً كل ما هو خارج نطاق النشر (بما فيه تلميحات حواشي المحقق).
- **لا ترفع** PDF الأصلي أو أوزان النماذج أو `data/raw/` أو `data/knowledge/` أو `data/exports/all/` أو `data/database/` إلى GitHub (مستبعدة في `.gitignore`).

## 🙏 شكر وتقدير
- **Nuqta-Arabic-OCR 0.8B** (Salah AlHaismawi et al., Apache-2.0) و**KITAB-Bench** (MBZUAI ORYX) و**llama.cpp** (ggml-org, MIT) و**PyMuPDF** (Artifex).
- **GBIF** (Backbone Taxonomy, CC BY 4.0)، **iNaturalist** (API والملاحظات البحثية والصور)، **PubChem / NLM**، **Wikimedia Commons** و**Wikipedia** و**Wikidata**، **Openverse**.
- خطوط **Amiri** (Khaled Hosny) و**IBM Plex Sans Arabic** (IBM) — SIL OFL 1.1.
- المؤلف ابن قيم الجوزية (ت 751هـ) والمحقق/الناشر لم يُعرَّف اسمهما في بيانات PDF.

## 📚 الاستشهاد
استخدم `CITATION.cff` أو:
> Prophetic-Medicine-KB contributors (2026). *Prophetic-Medicine-Knowledge-Base (v0.2.0): extracted text, knowledge cards, SQLite database, verified scientific names, licensed illustrations, and RAG/training datasets from Al-Tibb al-Nabawi*. Open-source dataset.
