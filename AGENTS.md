# AGENTS.md — تعليمات العمل في مستودع Prophetic-Medicine-Knowledge-Base

هذا الملف هو المرجع الرئيسي لكل وكيل يعمل على المشروع (OpenCode يقرأ `AGENTS.md` تلقائياً).

## 1. ما هو المشروع؟
موسوعة رقمية مفتوحة المصدر تحوّل كتاب **«الطب النبوي» لابن قيم الجوزية** (نسخة PDF مصورة، 617 صفحة) إلى:
- نص خام (OCR) → نص منظّم (فصول/أقسام/مقاطع) → معرفة مختصرة (بطاقات اقتباسية).
- قاعدة SQLite مترابطة + تصديرات JSON/JSONL/CSV/Parquet + مجموعة RAG + مجموعة تدريب مستخرجة حتمياً.
- مكتبة صور موثقة الترخيص + سجل مصادر وتخريج (الحالة الحالية: التخريج الخارجي غير منفذ).

المشروع قابل للتوسعة لكتب أخرى (الطب العربي، الأعشاب، الأحاديث) دون تغيير جذري في المخطط.

## 2. خريطة المجلدات
| المسار | المحتوى |
|---|---|
| `config/` | `book.json` (تعريف الكتاب والمدخل)، `pipeline/pipeline.json`، `taxonomy/{taxonomy,lexicon}.json`، `sources/sources.json` |
| `src/pmkb/` | الكود: `pdf_inspect, ocr, quality, structure, extract, knowledge, images, db, export, rag, training, search, validate, pipeline, cli` |
| `schemas/` | مخطط SQLite + مخططات JSON |
| `scripts/` | `build_lexicon.py`, `fetch_openverse_images.py`, `build_attribution.py`, `build_embeddings.py`, `run_pipeline.py` |
| `data/raw/` | `inspection.json`, `pages.json`, `ocr/pNNNN.json` (لا ترفعها إلى GitHub) |
| `data/processed/` | `structure.json`, `passages.jsonl`, `pages_text.jsonl`, `page_quality.json` |
| `data/knowledge/` | `entities, claims, hadiths, quran_references, recipes, relations, safety_notes, cards` |
| `data/database/` | `pmkb.sqlite` (القاعدة المحلية) |
| `data/exports/` | `all/` (محلي كامل)، `public/` (نطاق النشر العام)، `rag/`، `training/` |
| `data/images/` | `book/` (قصّ صور الطبعة — غير منشورة)، `external/` (Commons بترخيص حر)، `manifest.json` |
| `data/review/` | قوائم المراجعة البشرية والتقارير (`validation_report.json`, `coverage.json`, ...) |
| `docs/` | التوثيق العربي: المعمارية، نموذج البيانات، الاستخراج، الإحالة، التكامل، تقرير التغطية |
| `examples/` | أمثلة Python / Node.js / Android Kotlin |
| `tests/` | اختبارات pytest |
| `.opencode/` | الوكلاء (9) والمهارات (20) |
| `tools/` | أدوات محلية غير مرفوعة لـ Git: `llama.cpp`، `models/nuqta`، `tessdata`، `venv312` |

## 3. بيئة التشغيل
- Windows، Python 3.14 (المشروع)، Node 26، git، RTX 2050 4GB.
- OCR الأساسي: `Nuqta-Arabic-OCR 0.8B` GGUF (Q8_0 + mmproj) عبر `tools/llama.cpp/llama-server.exe` (CUDA) — انظر `tools/README.md`.
- Tesseract 5.4 وPaddleOCR (بيئة `tools/venv312`) جُرّبا كبديلين؛ جودتهما أدنى بكثير على هذا الكتاب.
- لا توجد حاجة لخدمة سحابية أو API مدفوع.

## 4. الأوامر (من جذر المشروع مع `PYTHONPATH=src` أو بعد `pip install -e .`)
```bash
python -m pmkb inspect                 # فحص PDF
python -m pmkb ocr --workers 4         # OCR كامل (قابل للاستكمال)
python -m pmkb quality-assess          # جودة OCR وقائمة المراجعة
python -m pmkb structure               # الفصول/الأقسام/المقاطع
python -m pmkb extract                 # الكيانات والادعاءات والأحاديث والآيات
python -m pmkb knowledge               # البطاقات المعرفية
python -m pmkb images                  # تحليل صور الكتاب
python -m pmkb build-db                # بناء SQLite
python -m pmkb export --formats json,jsonl,csv,parquet
python -m pmkb rag                     # مجموعة RAG
python -m pmkb training-set            # مجموعة التدريب
python -m pmkb validate                # فحوص القبول + تقرير التغطية
python -m pmkb search "الحبة السوداء"  # بحث عربي
python -m pmkb run-all                 # كل المراحل بعد OCR
```

## 5. قواعد الجودة غير القابلة للتفاوض
1. الدقة قبل الكمية، والمصدر قبل الصياغة.
2. ثلاث طبقات لا تُخلط: النص الخام (لا يُعدَّل) / النص المنظّم / البطاقة الاقتباسية. حقل البحث المطبع منفصل.
3. لا اختراع: لا تخريج، لا أحكام حديث، لا جرعات، لا أسماء علمية مؤكدة، لا نصوص ناقصة تُكمَّل بالتخمين.
4. فصل تام بين: الحديث المنقول / كلام ابن القيم / النقل عن الغير / التجربة / الاستنتاج / المعلومة الحديثة.
5. `modern_evidence_status = not_reviewed` افتراضاً؛ التنبيهات الحديثة `note_source=project_curation`.
6. لا صور أو نصوص من الطبعة الحديثة (مقدمات، حواشي محقق، صور) في التصدير العام دون تحقق حقوقي.
7. كل تعديل يتبعه: `build-db` → `export` → `rag` → `training-set` → `validate` → تحديث الوثائق.
8. لا بيانات اختبار أو أمثلة اصطناعية داخل القاعدة.

## 6. سياسة النشر (data/release_policy.json)
- **عام:** صفحات 11–598 (نص المؤلف في الملك العام) + البطاقات والمقاطع ضمنها + صور Openverse/Commons الحرة فقط.
- **محلي فقط:** صفحات 1–10 (مقدمة/ترجمة المحقق)، 599–617 (الفهرس)، صور الطبعة (`needs_review`)، `data/exports/all/`، `data/raw/`، PDF الأصلي.
- الحقوق غير المحسومة تبقى محلية وموسومة، ولا تُحذف من القاعدة المحلية.

## 7. الوكلاء والمهارات
- الوكلاء في `.opencode/agents/`: `project-architect`, `arabic-ocr-specialist`, `historical-text-researcher`, `hadith-references-researcher`, `knowledge-taxonomy-engineer`, `image-research-specialist`, `data-engineer`, `medical-safety-reviewer`, `qa-release-engineer`.
- المهارات في `.opencode/skills/<id>/SKILL.md` (20 مهارة)؛ استدعِ المهارة المناسبة قبل تنفيذ مهمة تخصصية.
- عند إضافة كتاب جديد: انسخ `config/book.json` إلى إعداد كتاب جديد أو غيّر `source_pdf.path`، ثم أعد تشغيل السلسلة؛ الكود والمعجم قابلان لإعادة الاستخدام.

## 8. الحالة الحالية والحدود
- OCR مكتمل على كل الصفحات بمحرك Nuqta؛ المراجعة البشرية للصفحات الموسومة لم تكتمل.
- استخراج الكيانات والادعاءات آلي بقواعد `rule_based_v1` ويحتاج مراجعة.
- **لا يوجد أي تخريج خارجي متحقق للأحاديث**، وحقول `grade/grade_by/grade_source` تبقى فارغة.
- الأسماء العلمية ترشيحات غير متحققة خارجياً.
- الصور: صور الطبعة غير منشورة؛ 7 صور خارجية موثقة الترخيص (Openverse/Commons) لكن هويتها النباتية غير محققة تصنيفياً.
