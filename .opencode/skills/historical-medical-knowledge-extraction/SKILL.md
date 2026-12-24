---
name: Historical Medical Knowledge Extraction
description: استخراج المضامين الطبية التراثية (عناصر، فوائد، طرق استعمال، مقادير، تحذيرات) كادعاءات موثقة المصدر دون خلطها بالطب الحديث
---

# Historical Medical Knowledge Extraction

## متى تُستخدم
بعد بناء المقاطع (`structure`) وقبل بناء البطاقات وقاعدة البيانات.

## المدخلات
- `data/processed/passages.jsonl`
- `config/taxonomy/{taxonomy,lexicon}.json`

## الخطوات
1. وسّع المعجم عبر `scripts/build_lexicon.py` ثم `python scripts/build_lexicon.py`.
2. `python -m pmkb extract` → ينتج:
   - `entities.json` (إحصاءات الذكر والصفحات)، `mentions.jsonl`
   - `claims.jsonl` (نوع كل جملة: `author_statement`, `quoted_other`, `transmitted_experience`, `author_inference`, `hadith`, `quran_verse`, ...)
   - `hadiths.jsonl`, `quran_references.jsonl`, `recipes.jsonl`, `safety_notes.jsonl`, `relations.jsonl`
3. `python -m pmkb knowledge` → بطاقات اقتباسية (`cards.json`): خلاصة/استعمال/مقدار/تحذير كلها جمل منقولة من المصدر مع `passage_id` ورقم الصفحة.

## كيف تُصنَّف الجملة
- وجود ﴿…﴾ → `quran_verse`؛ «…» في سياق نبوي → `hadith`؛ «…» بلا سياق → `quoted_other`.
- «قال/ذكر/حكى فلان» → `quoted_other` مع `attributed_to`؛ صيغ التجربة → `transmitted_experience`؛ صيغ الاستدلال → `author_inference`؛ غير ذلك → `author_statement`.
- كل الأنواع آلية (`rule_based_v1`) و`verification_status=machine_extracted_unreviewed`.

## معايير الإخراج
- كل ادعاء يحمل: `claim_type`, `claim_text`, `attributed_to`, `source_page`, `source_passage_id`, `modern_evidence_status=not_reviewed`, `verification_status`.
- «طريقة الاستعمال/المقدار/التحذير» في البطاقة لا تُصاغ أبداً؛ هي جمل مستخرجة حرفياً.
- التحذيرات الحديثة منفصلة في `modern_safety_notes` بمصدر `project_curation`.

## فحوص الجودة
- اختبار: نص كل ادعاء يجب أن يكون موجوداً حرفياً في مقطعه (يفحصه `validate`).
- أي «مقدار» يُستخرج يجب أن يحتوي لفظ كمية في النص (مثقال/درهم/جزء/قبضة…)، وإلا يُرفض.
- راجع `data/review/claims_low_confidence.jsonl` و`recipes_candidates.json`.

## مثال
سؤال: «ماذا ورد عن الحبة السوداء؟» → ابحث `python -m pmkb search "الحبة السوداء"` ثم افتح بطاقة العنصر ومقاطعها المصدرية؛ لا تستنتج فائدة غير موجودة في النص.

## ملفات ذات صلة
`src/pmkb/extract.py`, `src/pmkb/knowledge.py`, `docs/data-model/README.md`
