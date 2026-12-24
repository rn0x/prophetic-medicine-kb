# AGENTS.md — تعليمات العمل في مستودع Prophetic-Medicine-Knowledge-Base

هذا الملف هو المرجع الرئيسي لكل وكيل يعمل على المشروع (OpenCode يقرأ `AGENTS.md` تلقائياً). الإصدار الحالي: **0.3.0**.

## 1. ما هو المشروع؟
موسوعة رقمية مفتوحة المصدر تحوّل كتاب **«الطب النبوي» لابن قيم الجوزية** (نسخة PDF مصورة، 617 صفحة) إلى:
- نص خام (OCR) → نص منظّم (فصول/أقسام/مقاطع من **متن المؤلف ص 11–598 فقط**) → معرفة مختصرة (عناصر، بطاقات اقتباسية، ادعاءات مصنفة، أحاديث، مراجع قرآنية، علاقات تلازم، سلامة).
- قاعدة SQLite مترابطة + تصديرات JSON/JSONL/CSV/Parquet + مجموعة RAG + مجموعة تدريب مستخرجة حتمياً.
- تحقق خارجي من الأسماء العلمية/الكيميائية (GBIF + iNaturalist + PubChem) + مكتبة 240 صورة حرة الترخيص.
- **موقع ثابت كامل** في `site/` (1,592 صفحة، SEO، روابط دائمة، بحث فوري، تحميل مباشر) مع GitHub Pages.
- **لا تخريج خارجي متحقق**؛ حواشي المحقق التحريرية **مفصولة** عن المتن ومحلية فقط، وتلميحاتها (620) محلية وغير منشورة.

## 2. خرائط المجلدات
| المسار | المحتوى |
|---|---|
| `config/` | `site.json` (base_url/repo)، `book.json`، `pipeline/pipeline.json` (يشمل `ocr.nuqta.preprocess`)، `taxonomy/{taxonomy,lexicon}.json`، `sources/sources.json`، `images/targets.json` |
| `src/pmkb/` | `pdf_inspect, ocr, quality, structure, extract, knowledge, images, db, export, rag, training, search, validate, pipeline, cli, config, normalize` |
| `scripts/` | `verify_taxonomy.py`, `enrich_images.py`, `extract_takhrij_hints.py`, `build_attribution.py`, `build_brand.py`, `build_site.py`, `site_icons.py`, `fill_readmes.py`, `build_embeddings.py`, `run_pipeline.py`, `build_lexicon.py` |
| `site_src/` | مصادر الموقع: `css/site.css`, `js/site.js`, `fonts/` (Amiri + IBM Plex Sans Arabic + Noto Naskh Arabic لأيقونات التحية — SIL OFL)، `brand/` (الشعار الأصلي `logo-mark.svg` والأصول المولّدة: `logo-mark.png`، `favicon.svg`، الأيقونات، `og-image`) |
| `site/` | **مولّد بالكامل** (لا تحرّره يدوياً): الصفحات، `assets/{css,js,img,fonts,brand}`, `downloads/`, `data/` → `data/index.html`, `manifest.json`, `sitemap.xml`, `robots.txt`, `manifest.webmanifest`, `llms.txt`, `404.html`, `CNAME` (`tibb-nabawi.i8x.net`) |
| `schemas/` | مخطط SQLite (35 جدول بيانات + `meta` + FTS5) ومخططات JSON |
| `data/raw/`, `data/processed/`, `data/knowledge/`, `data/database/`, `data/exports/all/`, `data/images/book/` | **محلية فقط** (مستبعدة من Git) |
| `data/exports/public/` | التصدير العام المتتبع (JSON/JSONL/CSV/Parquet + `pmkb_public.sqlite` + `manifest.json` + `schema.sql`) |
| `data/exports/rag/`, `data/exports/training/` | مجموعة RAG العامة (596) ومجموعة التدريب (1,389) |
| `data/images/external/` | 240 صورة حرة + `external_manifest.json` |
| `data/review/` | `coverage.json`, `validation_report.json`, `ocr_reviewed.json`, `ocr_review_text_audit.json`, `text_corrections.json`, `heading_verification.json`, `ocr_review_queue.json`, ... |
| `docs/` | `verification-report.md`, `coverage-report.md`, `taxonomy-verification.md`, `enrichment-report.md`, `data-model.md`, `integration.md`, `architecture.md`, `site.md`, `ocr-evaluation.md`, `extraction.md`, `review-guide.md`, `citations/*`, `release-notes-v0.3.0.md`, `assets/` (صور README والشارات والأيقونات) |
| `assets` README | `docs/assets/{logo,banner,architecture,features,verification,social-preview,site-preview}.png` + `badges/*.svg` + `icons/*.svg` |
| `tools/` | أدوات محلية غير مرفوعة: `llama.cpp`، `models/nuqta`، `tessdata`، `venv312` |
| `.opencode/` | 9 وكلاء و20 مهارة (V2) |

## 3. بيئة التشغيل
- Windows، Python 3.14 (المشروع يدعم >=3.10؛ CI على 3.12)، Node 26، Chrome/Edge، GPU RTX 2050.
- OCR: `Nuqta-Arabic-OCR 0.8B` GGUF (Q8_0 + mmproj f16) عبر `tools/llama.cpp/llama-server.exe` (CUDA) — انظر `tools/README.md`.
- المعالجة المسبقة عند تكرار النموذج (`DEGENERATE_RE` داخل `ocr.py`): تدرّج رمادي + موازنة تباين + أقنعة `ocr.nuqta.preprocess.mask_regions`.
- خدمات التحقق المجانية بلا مفاتيح: GBIF، iNaturalist، PubChem، Wikimedia/Wikipedia، Openverse. احترم HTTP 429.

## 4. الأوامر (من جذر المشروع مع `PYTHONPATH=src` أو بعد `pip install -e .`)
```bash
python -m pmkb inspect                 # فحص PDF
python -m pmkb ocr --workers 4         # OCR كامل (قابل للاستكمال؛ --pages 282,333,540 --force)
python -m pmkb quality-assess          # جودة OCR وقائمة المراجعة
python -m pmkb structure               # الفصول/الأقسام/المقاطع + فصل حواشي المحقق (footnotes_local.jsonl)
python -m pmkb extract                 # الكيانات والادعاءات والأحاديث والآيات والوصفات (4) والسلامة
python -m pmkb knowledge               # البطاقات (نطاق عام: مصادر عامة فقط)
python -m pmkb build-db                # SQLite المحلية
python -m pmkb build-db --db data/exports/public/pmkb_public.sqlite --public-only
python -m pmkb export --formats json,jsonl,csv,parquet   # يصدّر all + public
python -m pmkb rag                     # RAG
python -m pmkb training-set            # مجموعة التدريب (نطاق عام فقط)
python -m pmkb validate                # 27 فحص قبول + coverage-report.md
python -X utf8 scripts/audit_kb.py     # تدقيق الترابط والفوائد والصور (data/review/knowledge_audit.json)
python -m pmkb search "الحبة السوداء"
python -m pmkb run-all                 # السلسلة بعد OCR

python scripts/verify_taxonomy.py      # 98 اسماً عبر GBIF/iNaturalist/PubChem
python scripts/enrich_images.py        # 240 صورة (قابل للاستكمال؛ --only/--force)
python scripts/extract_takhrij_hints.py# 620 تلميحاً محلياً فقط
python scripts/build_attribution.py    # ATTRIBUTION.md
python scripts/build_brand.py          # الشعار + og-image + صور README + الشارات + الأيقونات (Chrome headless)
python scripts/build_site.py           # موقع ثابت كامل في site/ (من data/exports/public فقط)
python scripts/fill_readmes.py         # تعبئة رموز الإحصاءات في README.md / README_EN.md / release notes
python -m pytest -q                    # الاختبارات (53)
```

### إعادة البناء الكامل بعد أي تعديل بيانات
`structure` → `extract` → `knowledge` → `extract_takhrij_hints.py` → `build-db` (محلي) → `build-db --public-only` (قاعدة عامة) → `export` → `rag` → `training-set` → `validate` → `build_attribution.py` → `build_brand.py` → `build_site.py` → `fill_readmes.py` → `pytest -q`.
(إن لم يتغير OCR فلا حاجة لإعادة `structure`؛ وإن تغيرت الصور فقط: `build-db` ثم `export` ثم `build_site`.)

## 5. قواعد الجودة غير القابلة للتفاوض
1. الدقة قبل الكمية، والمصدر قبل الصياغة.
2. ثلاث طبقات لا تُخلط: النص الخام (لا يُعدَّل) / النص المنظّم (متن المؤلف فقط؛ الحواشي مفصولة) / البطاقة الاقتباسية. حقل البحث المطبّع منفصل.
3. لا اختراع: لا تخريج، لا أحكام حديث، لا جرعات حديثة، لا أسماء علمية مؤكدة بلا تحقق، لا نصوص ناقصة تُكمَّل بالتخمين.
4. فصل تام بين: الحديث المنقول / كلام ابن القيم / النقل عن الغير / التجربة / الاستنتاج / المعلومة الحديثة (`claim_type`).
5. `modern_evidence_status = not_reviewed` افتراضاً؛ التنبيهات الحديثة (4) `note_source = project_curation` ومنفصلة.
6. **التحقق العلمي ≠ التعريف التاريخي:** `taxonomy_verifications` تثبت الاسم اللاتيني/الكيميائي خارجياً؛ `scientific_name_status` تقدير المشروع للاسم العربي.
7. **حواشي المحقق:** تُفصل في `structure.py` إلى `data/processed/footnotes_local.jsonl` (محلي فقط)؛ لا تدخل المقاطع العامة/التصدير/القاعدة العامة/الموقع. تلميحات `takhrij_hints` محلية (`edition_restricted`) ولا تُدمج في `hadiths.grade*`.
8. **النطاق العام = ص 11–598 فقط.** إحصاءات العناصر والبطاقات والتدريب تُحسب من إشارات/مقاطع النطاق العام فقط. لا أرقام صفحات (599+) في أي إحصاء عام أو مجموعة تدريب.
9. **لا إيموجي** في الموقع أو README أو الرسوميات؛ استخدم أيقونات SVG من `scripts/site_icons.py` والشارات المولّدة. أي مصدر خارجي فيه إيموجي يُنظَّف في `clean_credit`/البيانات.
10. **لا CDN خارجي** في `site/`؛ كل الأصول محلية وتعمل من `file://`.
11. الصور المقبولة للتصدير العام: CC0 / Public Domain / CC BY / CC BY-SA فقط مع author + license + license_url + source_url + source_page_url + attribution_text؛ تُرفض NC/ND/GFDL-only وملفات الويكي المحلية وصور الطبعة.
12. التصدير العام (JSON/JSONL/CSV/Parquet) والقاعدة العامة والموقع يجب أن تتطابق: 226 عنصراً، 226 بطاقة، 636 مقطعاً، 337 حديثاً، 132 مرجعاً قرآنياً، 4,319 ادعاءً، 410 ملاحظات سلامة، 4 وصفات، 218 صورة، 85 تحقق اسم علمي، 18 فصلاً، 284 قسماً، 3,917 علاقة، 0 تلميحات.

## 6. سياسة النشر (data/release_policy.json)
- **عام:** صفحات 11–598 + البطاقات والعناصر والادعاءات والأحاديث والمراجع القرآنية والعلاقات المحسوبة منها + 218 صورة حرة مرتبطة بالعناصر العامة + تحقق 85 اسماً + RAG 596 + تدريب 1,389.
- **محلي فقط (مستبعد من Git):** صفحات 1–10 و599–617، `data/raw/`، `data/processed/` (يشمل `footnotes_local.jsonl`)، `data/knowledge/`، `data/database/`، `data/exports/all/`، `data/images/book/`، `data/images/manifest.json`، `data/images/book_candidates.json`، كاش/حالة الإثراء، `tools/`، وتلميحات الحواشي. **ملف PDF الأصلي لا يدخل شجرة Git (>100MB)؛ يُرفق كأصل إصدار (release asset) على GitHub Releases باسم `al-tibb-al-nabawi-original-scan.pdf` كمرجع للمصدر.**
- **التراخيص:** الكود MIT (`LICENSE`) · النص التراثي (متن المؤلف) ملك عام · البيانات المنظمة بإعداد المشروع CC BY 4.0 (`LICENSE-DATA`) · الصور بحسب كل ملف (`ATTRIBUTION.md`) · الخطوط SIL OFL 1.1.
- **`site/`** يُبنى من `data/exports/public/` + `data/images/external/` + `data/images/external_manifest.json` + `ATTRIBUTION.md` فقط؛ لا يقرأ `data/knowledge/` أو `data/raw/` أو `data/processed/` أو `data/database/`.

## 7. الوكلاء والمهارات
- الوكلاء في `.opencode/agents/`: `project-architect`, `arabic-ocr-specialist`, `historical-text-researcher`, `hadith-references-researcher`, `knowledge-taxonomy-engineer`, `image-research-specialist`, `data-engineer`, `medical-safety-reviewer`, `qa-release-engineer`.
- المهارات في `.opencode/skills/<id>/SKILL.md` (20 مهارة)؛ استدعِ المهارة المناسبة قبل تنفيذ مهمة تخصصية.
- عند إضافة كتاب جديد: أضف إعداداً في `config/` وعدّل `source_pdf.path`، ثم أعد تشغيل السلسلة؛ الكود والمعجم والموقع قابلون لإعادة الاستخدام.

## 8. الحالة الحالية والحدود (v0.3.0)
- **OCR:** 617 صفحة؛ 611 صفحة بنص صالح · 6 صفحات مقبولة «لا نص» (40، 238، 406، 614–616) · 3 صفحات أُعيد OCR لها (282، 333، 540) بمعالجة مسبقة · تصحيح موثق لآية ص282 على الطبقة 2 فقط.
- **الحواشي:** 382 صفحة / 101,382 حرفاً مفصولة محلياً؛ 0 في المقاطع العامة (636)؛ 620 تلميحاً محلياً (206 مرتبط بحديث، 316 بحكم) غير منشور.
- **الاستخراج:** 4,383 ادعاءً محلياً / 4,319 عاماً؛ 337 حديثاً بلا أحكام؛ 4 صيغ رقى فقط (شُدّد كاشف الوصفات)؛ كل التصنيفات `rule_based_v1` وتحتاج مراجعة بشرية خبيرة. **تدقيق الترابط:** 226 عنصراً و226 بطاقة عامة بعد تمييز الألفاظ المشتركة (`match_rules` في المعجم)؛ 3,917 علاقة تلازم؛ 138 بطاقة تحمل فوائد (390 فائدة موثقة المصدر).
- **الأسماء العلمية:** 98/98 متحقق منها خارجياً؛ 85 في النطاق العام (بعد تصحيح «الأرز» إلى الصنوبر Pinus spp.)؛ التعريف التاريخي للاسم العربي تقدير المشروع.
- **الصور:** 240 حرة (225 كومنز · 12 iNaturalist · 3 Openverse)؛ 218 على الموقع/التصدير العام و22 في الأرشيف الكامل فقط؛ `ibn_bakhtishu` بلا صورة (429)؛ استُبدلت صور غير مطابقة (الظهر، الشعر، الأنف، الزبد، الجلد، ماء الثلج، الأرز/الصنوبر، الكي).
- **المراجعة:** مراجعة آلية مساعدة موثقة (2026-12-24) وليست مراجعة بشرية خبيرة؛ راجع `docs/verification-report.md`.
- **الموقع:** 1,592 صفحة + 404، 16 ملف تحميل، بحث فوري، شبكة تفاعلية، JSON-LD/Sitemap/OG، بلا إيموجي وبلا CDN، على النطاق المخصص `tibb-nabawi.i8x.net` (`CNAME` مولّد من `base_url`)؛ لوحة «الفوائد والمنافع في الكتاب» في صفحات العناصر والبطاقات.
- **النشر:** GitHub Pages على النطاق المخصص `tibb-nabawi.i8x.net` عبر `.github/workflows/pages.yml` (يلزم سجل DNS: `CNAME tibb-nabawi → rn0x.github.io`)؛ الإصدارات عبر `.github/workflows/release.yml`؛ القناة `main` والوسم `v0.3.0`.
- **الخطوط والعرض:** حُدّثت خطوط Amiri/Plex لتشمل القوسين `(` و`)` معاً (إصلاح انعكاس الأقواس في النص العربي RTL)، وأُضيف `pmkb-honorifics.woff2` (Noto Naskh Arabic، نطاق محدود) لأيقونات التحية `﵀–﵄` و`﷿` التي لا يحويها Amiri.
