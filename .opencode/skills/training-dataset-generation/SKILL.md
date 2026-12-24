---
name: Training Dataset Generation
description: إنشاء بيانات تدريب/تقييم مستخرجة حتمياً من الكتاب مع إسناد كامل وتقسيم بلا تسرب، دون أمثلة اصطناعية
---

# Training Dataset Generation

## متى تُستخدم
لإنتاج أزواج سؤال/جواب موثقة قابلة للاستخدام في الضبط الدقيق أو التقييم الاستخراجي.

## المدخلات
`data/knowledge/cards.json`, `entities.json`, `quran_references.jsonl`, `data/processed/structure.json`.

## الخطوات
1. `python -m pmkb training-set` → `data/exports/training/`:
   - `train.jsonl`, `val.jsonl`, `test.jsonl`, `qa_all.jsonl`, `stats.json`, `DATASET_CARD.md`.
2. التقسيم حتمي حسب الصفحة (`page % 10`: 0=test، 1=val، غير ذلك=train) لمنع تسرب المقاطع.
3. أنواع المهام: `entity_summary`, `entity_category`, `entity_pages_lookup`, `entity_usage`, `entity_dosage`, `entity_book_warning`, `quran_reference`, `section_start_page`.

## شروط إلزامية
- كل إجابة **اقتباس حرفي** من الكتاب أو استعلام مباشر من السجلات؛ لا توليد حر ولا معلومات من خارج النص.
- كل مثال يحمل: `source.book_id`, `source.page`, `source.passage_ids`, `evidence_text`, `verification_status`.
- لا أسئلة عن أحكام الحديث (غير متوفرة) ولا عن «العلاج الصحيح طبياً».
- لا أمثلة اصطناعية أو أسئلة مصوغة لزيادة الحجم فقط.
- البيانات مشتقة من الصفحات 11-598 فقط.

## فحوص الجودة
- تحقق أن `answer_ar` موجود (أو مطابق) في `text` المقطع المصدر للمهام الاقتباسية.
- توزيع المجموعات معقول؛ لا تسرب صفحات بين train/test.
- راجع `DATASET_CARD.md` قبل النشر وأرفقه مع أي استخدام.

## ملاحظة صريحة
هذه البيانات ليست نتيجة تدريب نموذج؛ تدريب أي نموذج لاحقاً خطوة منفصلة اختيارية.

## ملفات ذات صلة
`src/pmkb/training.py`, `data/exports/training/DATASET_CARD.md`
