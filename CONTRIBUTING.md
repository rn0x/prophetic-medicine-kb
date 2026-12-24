# Contributing — دليل المساهمة

نرحب بمساهمات الباحثين والمطورين من جميع الدول (العربية والإنجليزية).

## أنواع المساهمة
1. **تصحيح نصي:** أخطاء OCR مؤكدة في مقطع معيّن (أرفق `passage_id`، الصفحة، النص الحالي، النص المصحح، وصورة/دليل من الطبعة إن أمكن).
2. **توسيع المعجم:** عناصر أو أسماء بديلة جديدة عبر `scripts/build_lexicon.py` مع دليل من النص.
3. **التخريج:** إضافة تخريج موثق لأحاديث `data/review/hadiths_pending_takhrij.jsonl` وفق `docs/citations/takhrij-workflow.md`.
4. **التحقق العلمي/التصنيفي:** تحديث `scientific_name_status` بمصدر تصنيفي، أو `modern_evidence_status` بمصدر علمي (مراجعة/تجربة/مرجع) مع الرابط والتاريخ.
5. **الصور:** إضافة صور بترخيص حر موثق وتحديث `ATTRIBUTION.md`.
6. **الكود والاختبارات:** تحسين المراحل أو إضافة اختبارات أو دعم كتب جديدة.

## سير العمل (Pull Request)
```bash
python -m pytest -q            # اختبارات الوحدة والقبول والموقع
python -m pmkb extract && python -m pmkb knowledge && python -m pmkb build-db
python -m pmkb build-db --db data/exports/public/pmkb_public.sqlite --public-only
python -m pmkb export --formats json,jsonl,csv,parquet
python -m pmkb rag && python -m pmkb training-set
python -m pmkb validate        # يجب ok=true (27/27)
python scripts/build_attribution.py && python scripts/build_brand.py && python scripts/build_site.py
```
- فرع واحد لكل مساهمة، وصف واضح، وربط بالـ Issue.
- **لا تُرفع** PDF، أوزان نماذج، أو صور/نصوص من الطبعة المحمية (انظر `.gitignore` و`data/release_policy.json`).
- أي معلومة خارجية: وثّق المصدر (رابط، تاريخ، مؤلف) في `config/sources/sources.json` أو `external_sources`.
- لا تخترع تخريجاً أو جرعة أو اسماً علمياً؛ المجهول يبقى `pending` / `uncertain` مع ملاحظة.

## الإبلاغ عن أخطاء البيانات
افتح Issue مع القالب (خطأ نص / تخريج / تصنيف / سلامة) متضمناً `passage_id` أو `entity_id` ورقم الصفحة. لا ترفع صور صفحات محمية؛ استخدم وصفاً دقيقاً أو مقتطفاً قصيراً.

## المبادئ
- الدقة قبل الكمية، والمصدر قبل الصياغة.
- احترام حقوق المؤلفين والمحققين والناشرين.
- لغة محترمة في المراجعات، ومراعاة تنوع الآراء العلمية (اختلاف الأحكام يُسجَّل ولا يُطمس).
