# Schemas

- `sqlite_schema.sql` — مخطط قاعدة SQLite الكامل (المصدر التنفيذي لـ `build-db`؛ **35 جدول بيانات + `meta`**، يشمل `taxonomy_verifications` و`takhrij_hints` المحلي).
- مخططات JSON للكيانات الرئيسية (توثيقية، تصف المخرجات في `data/knowledge/` و`data/exports/`):
  - `passage.schema.json` — المقطع النصي.
  - `entity.schema.json` — العنصر الموحد.
  - `knowledge-card.schema.json` — البطاقة المعرفية الاقتباسية.
  - `claim.schema.json` — الادعاء/الجملة المصنفة.
  - `hadith.schema.json` — الحديث المستخرج (مع شرط عدم وجود حكم عند `not_verified_externally`).
  - `image.schema.json` — بيانات الصورة وترخيصها.
  - `taxonomy_verification.schema.json` — صف التحقق الخارجي من الاسم العلمي/الكيميائي (GBIF + iNaturalist + PubChem) ويفرّق بينه وبين `scientific_name_status`.
- `takhrij_hints` ليس له مخطط عام: صفوفه محلية فقط (`release_status=edition_restricted`) وجدوله فارغ في القاعدة العامة.

## RAG chunk
`data/exports/rag/corpus_public.jsonl` — كل سطر:
```json
{"chunk_id":"psg-00042","book_id":"al-tibb-al-nabawi","page_number":56,"chapter_title":"...","section_title":"...","text":"...","char_count":774,"entities":["honey"],"claim_types":["quran_verse","author_statement"],"hadith_ids":["hdt-00001"],"quran_ref_ids":["qrn-00001"],"has_tashkeel":true,"release_status":"public","source_ref":"الطب النبوي لابن القيم — ص 56 — ..."}
```

## Training item
`data/exports/training/qa_all.jsonl` — كل سطر:
```json
{"id":"qa-00001","task_type":"entity_summary","question_ar":"...","answer_ar":"...","answer_is_extractive":true,"evidence_text":"...","source":{"book_id":"al-tibb-al-nabawi","page":427,"passage_ids":["psg-01234"],"passage_id":"psg-01234"},"provenance":"deterministic_derivation_from_extracted_records_v1","verification_status":"grounded_in_extracted_text_unreviewed","confidence":0.85,"split":"train"}
```
