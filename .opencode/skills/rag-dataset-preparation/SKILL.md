---
name: RAG Dataset Preparation
description: تجهيز مقاطع الكتاب كمجموعة RAG ببيانات وصفية كاملة، مع سلامة الاقتباسات والآيات، وتوليد متجهات محلي اختياري
---

# RAG Dataset Preparation

## متى تُستخدم
لتهيئة محتوى الكتاب لاسترجاع معزز بالتوليد (RAG) مع الحفاظ على الإسناد.

## المدخلات
`data/processed/{passages.jsonl,structure.json}` + `data/knowledge/{mentions,claims,hadiths,quran_references}.jsonl`.

## الخطوات
1. `python -m pmkb rag` → `data/exports/rag/`:
   - `corpus_full_local.jsonl`: كل المقاطع مع `chunk_id`, `book_id`, `page_number`, `chapter_title`, `section_title`, `text`, `entities`, `claim_types`, `hadith_ids`, `quran_ref_ids`, `release_status`, `source_ref`.
   - `corpus_public.jsonl`: المقاطع العامة فقط (ص 11-598).
   - `manifest.json`: إحصاءات سلامة التقسيم.
2. يدمج `merge_quote_fragments` المقاطع المتجاورة في نفس الصفحة إذا بقي اقتباس «…» أو ﴿…﴾ مفتوحاً (`merged_from`).
3. (اختياري) متجهات محلية:
   ```bash
   pip install sentence-transformers
   python scripts/build_embeddings.py --model sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
   ```
   تخرج `data/embeddings/embeddings_public.npy` + `embeddings_public_ids.jsonl`. غير مطلوبة لتشغيل القاعدة.

## قواعد
- لا تقسّم حديثاً أو آية أو وصفة بحيث ينقطع المعنى؛ راجع `open_quote_chunks_after_merge` وسجّل الباقي للمراجعة.
- كل مقطع يحمل صفحته وقسمه؛ لا تكرار حشو.
- لا تضف أي معلومة من خارج النص إلى `text`؛ أضف فقط حقولاً وصفية مستخرجة.
- للاسترجاع: أظهر دائماً `source_ref` في سياق الإجابة.

## فحوص الجودة
- كل `chunk_id` فريد؛ لا نص فارغ؛ متوسط الأحرف منطقي (≈700–1400).
- اختبار استرجاع يدوي: استعلم عن «الحبة السوداء» و«الحجامة» وتأكد أن المقاطع المسترجعة من القسم الصحيح.

## ملفات ذات صلة
`src/pmkb/rag.py`, `scripts/build_embeddings.py`, `examples/python/build_rag.py`
