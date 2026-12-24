# نموذج البيانات (Data Model)

القاعدة: `data/database/pmkb.sqlite` (محلي، SQLite 3، FTS5). المخطط الكامل في `schemas/sqlite_schema.sql`، ونُسخ JSON Schema مختصرة في `schemas/`. النسخة العامة المرفوعة في المستودع: `data/exports/public/pmkb_public.sqlite` (النطاق العام فقط: ص 11–598) مع `data/exports/public/{json,jsonl,csv,parquet}/`. ملفات `data/processed/` و`data/knowledge/` و`data/database/` و`data/raw/` عمل محلية غير مرفوعة.

## قواعد الاستخدام السريع
- كل جدول معرفي مربوط بالصفحة/المقطع المصدر.
- `release_status` = `public` (ص 11–598) أو `edition_restricted` (مقدمات/فهرس/خارج النطاق).
- **لا تخترع قيماً لحقول فارغة**: `grade`, `grade_by`, `external_url` فارغة لأن التخريج الخارجي لم يُنفَّذ بعد.

## الجداول الرئيسية
| الجدول | الغرض | مفاتيح/ملاحظات |
|---|---|---|
| `books`, `editions` | تعريف الكتاب والنسخة المصورة وسياسة الحقوق | `book_id = al-tibb-al-nabawi` |
| `pages` | كل صفحة PDF: النوع، OCR، الجودة، النطاق | `page_number` 1..617 |
| `chapters` | فصول الفهرس المدمج (مستوى 1–2) | `chapter_id ch-001..`, `parent_chapter_id`, `heading_verified` |
| `sections` | أقسام الفهرس (مستوى 3–5) | `section_id sec-001..`, `parent_section_id`, `chapter_id` |
| `passages` | المقاطع النصية المنظّمة | `passage_id psg-00001..`, `text`, `text_search`, `order_index` |
| `categories` | التصنيف الهرمي | `category_id`, `parent_id`, `entity_types_json` |
| `entities` | العناصر الموحدة (نبات/غذاء/مرض/طريقة/...) | `entity_id`, `entity_type`, `category_id`, `scientific_name_status`, `mentions` |
| `entity_aliases` | الأسماء والأسماء البديلة | فريد لكل `alias_search` |
| `entity_mentions` | ربط العنصر بالمقطع | `entity_id`, `passage_id`, `page_number`, `alias_matched` |
| `plants`, `foods`, `beverages`, `diseases`, `remedies` | جداول فرعية حسب النوع | `entity_id` PK/FK |
| `recipes`, `recipe_ingredients` | الوصفات المرشحة وصيغ الرقية المكتوبة | `kind`: `ingredient_formula_candidate` / `prophetic_written_ruqyah_formula` |
| `claims` | الجمل المصنفة (ادعاءات/نصوص) | `claim_type`, `claim_text`, `attributed_to`, `source_page`, `source_passage_id`, `modern_evidence_status`, `verification_status`, `classification_confidence` |
| `claim_entities` | ربط الادعاء بالعناصر | PK مركب |
| `hadiths` | الأحاديث المستخرجة نصياً | `hadith_text`, `narrator`, `source_reference_raw`, `grade*` (فارغة)، `verification_status=not_verified_externally` |
| `quran_references` | الآيات المستخرجة | `verse_text`, `surah_name/number`, `ayah`, `reference_raw` |
| `citations` | الاستشهادات الصريحة في النص | `target_type` (hadith/quran) |
| `external_sources` | المصادر الخارجية الموثقة | من `config/sources/sources.json` |
| `images`, `entity_images` | الصور وربطها بالعناصر | `publication_status` (`publishable` / `needs_review`)، حقول الترخيص |
| `relations` | علاقات التزامن بين العناصر | `relation_type=co_mentioned`, `weight`, `evidence_passage_id` |
| `safety_notes` | تحذيرات الكتاب + تنبيهات المشروع | `note_source`: `book_statement` / `project_curation` |
| `quality_reviews` | قائمة المراجعة البشرية | `issue_type`, `severity`, `status` |
| `knowledge_cards`, `card_passages` | البطاقات المعرفية ومصادرها | `summary_ar` اقتباسية |
| `ocr_pages`, `ocr_quality` | سجلات OCR وتقييم الجودة | `heuristic_quality_score`, `review_priority`, `flags_json` |
| `search_docs` + `search_fts` | البحث العربي (FTS5) | `body_norm` مطبع؛ المدخل الأصلي في `body` |

## أنواع الادعاءات (`claim_type`)
| القيمة | المعنى |
|---|---|
| `hadith` | نص حديث منقول في الكتاب |
| `quran_verse` | نص آية قرآنية |
| `author_statement` | كلام ابن القيم أو تقريره (وفق السياق) |
| `author_inference` | استنتاج ظاهر للمؤلف |
| `quoted_other` | نقل عن عالم/طبيب/راوٍ آخر |
| `transmitted_experience` | تجربة أو أمر مجرّب منقول |
| `historical_description` | وصف تاريخي (يُستخدم عند وضوحه — غير مُنتج آلياً حالياً) |
| `athar_or_report` | أثر/خبر عن غير النبي ﷺ (محجوز) |
| `modern_external_evidence` | معلومة حديثة خارجية (لا ينتجها المستخرج الآلي) |

`modern_evidence_status`: `not_reviewed` (الافتراضي)، `insufficient_evidence`، `limited_evidence`، `conflicting_evidence`، `supporting_evidence`، `important_safety_concerns`، `not_applicable_historical_text`.

## حالات التحقق
- `claims.verification_status = machine_extracted_unreviewed` (كل الادعاءات).
- `hadiths.verification_status = not_verified_externally`, `takhrij_status = pending_external_verification`.
- `knowledge_cards.verification_status = extractive_unreviewed`.
- `entities.scientific_name_status ∈ {commonly_identified, genus_level, uncertain}` — ترشيحات غير متحققة خارجياً.
- `images.publication_status`: `publishable` (ترخيص حر موثق) أو `needs_review` (صور الطبعة).

## أمثلة استعلامات
```sql
-- بطاقة عنصر مع مصدرها
SELECT c.title, c.summary_ar, c.pages, p.passage_id, p.page_number
FROM knowledge_cards c
JOIN card_passages cp ON cp.card_id = c.card_id
JOIN passages p ON p.passage_id = cp.passage_id
WHERE c.entity_id = 'black_seed' AND cp.role = 'summary_source';

-- كل الأحاديث التي لم تُخرَّج بعد
SELECT hadith_id, page_number, substr(hadith_text, 1, 80) AS matn
FROM hadiths WHERE takhrij_status = 'pending_external_verification' LIMIT 10;

-- العناصر الأكثر ذكراً في الكتاب
SELECT name_ar, entity_type, mentions FROM entities ORDER BY mentions DESC LIMIT 20;

-- من العنصر إلى صوره
SELECT i.file_path, i.license, i.author, i.source_page_url
FROM entity_images ei JOIN images i ON i.image_id = ei.image_id
WHERE ei.entity_id = 'ginger' AND i.publication_status = 'publishable';
```

## مخرجات التصدير
- `data/exports/public/`: `json/`, `jsonl/`, `csv/`, `parquet/`, `manifest.json`, `schema.sql` (النطاق العام).
- `data/exports/all/`: النطاق الكامل المحلي (غير مرفوع).
- `data/exports/rag/`: `corpus_public.jsonl`, `corpus_full_local.jsonl`, `manifest.json`.
- `data/exports/training/`: `train/val/test/qa_all`, `stats.json`, `DATASET_CARD.md`.
