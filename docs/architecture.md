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
| 2. النص المنظّم | `data/processed/pages_text.jsonl`, `passages.jsonl` | إزالة أسطر أرقام الصفحات المستقلة، بناء الفصول/المقاطع، حفظ السياق |
| 3. المعرفة المختصرة | `data/knowledge/cards.json` | اقتباسات من المصدر (extractive) مع `passage_id` ورقم الصفحة؛ لا إضافة معلومات |
| طبقة البحث | `text_search`, `search_docs.body_norm` | تطبيع بحثي فقط (همزات/تاء مربوطة/تشكيل) دون مساس بالنص المعروض |

## قرارات هندسية وافتراضات
1. **محرك OCR:** بعد اختبار Nuqta-Arabic-OCR 0.8B وTesseract 5.4 (ara best) وPaddleOCR 2.10 (ar) على صفحات حقيقية، اعتُمد Nuqta لحلاوة نصه وحفاظه على التشكيل والآيات؛ التقييم في `docs/extraction/ocr-evaluation.md`.
2. **llama.cpp + GGUF** لتشغيل Nuqta محلياً (CUDA على RTX 2050 4GB) مع 4 فتحات متوازية (`-c 32768 --parallel 4`). لا اتصال خارجي أثناء OCR.
3. **الفهرس المدمج (310 مدخلاً، 5 مستويات)** هو مصدر الفصول والأقسام؛ يُتحقق من كل عنوان بمطابقته مع نص OCR للصفحة (`heading_match_score`) وتُسجَّل العناوين غير المتحققة للمراجعة.
4. **الاستخراج الآلي قائم على قواعد شفافة** (`rule_based_v1`): معجم أسماء بديلة للكيانات، أنماط للأحاديث «…» في سياق نبوي، ﴿…﴾ للآيات، وأفعال/مقادير للوصفات، وصيغ للتحذير. كل مخرج موسوم `machine_extracted_unreviewed`.
5. **لا تخريج خارجي** ولا أحكام حديث ولا أسماء علمية مؤكدة في هذه النسخة؛ الحقول تبقى فارغة/موسومة بدل التخمين.
6. **فصل السلامة الحديثة:** `modern_evidence_status = not_reviewed` افتراضاً؛ التنبيهات الحديثة `note_source = project_curation`.
7. **الحقوق:** النص العام = صفحات 11–598؛ مقدمات الطبعة (1–10) والفهرس (599–617) وصور الطبعة تبقى محلية ومستبعدة من التصدير العام.
8. **قابلية التوسع:** كل كتاب جديد = `config/book.json` جديد (أو تغيير `source_pdf.path`) + معجم/تصنيف قابلين لإعادة الاستخدام؛ لا تغيير جوهري في المخطط.

## ملاحظة حول الملفات المرفوعة
`data/raw/` و`data/processed/` و`data/knowledge/` و`data/database/` و`data/exports/all/` عمل محلية غير مرفوعة (قد تتضمن صفحات الطبعة المحمية 1–10 و599–617). النسخ المرفوعة والمتحقق منها هي: `data/exports/public/` (JSON/JSONL/CSV/Parquet + `pmkb_public.sqlite`)، `data/exports/rag/corpus_public.jsonl`، `data/exports/training/`، `data/review/{coverage,validation_report,ocr_review_queue,heading_verification}.json`، و`data/images/external/` (7 صور).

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

## الاعتماديات
- أساسية: Python ≥3.10، `pymupdf`، `pillow`، `numpy`.
- اختيارية: `opencv-python-headless` (تحليل الصور)، `pyarrow` (Parquet)، `requests` (جلب الصور)، `pytest` (الاختبارات).
- OCR: `llama-server` + Nuqta GGUF (محلي، غير مرفوعين)؛ بديل Tesseract.
