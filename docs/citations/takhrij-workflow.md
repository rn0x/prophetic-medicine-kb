# سير عمل التخريج (Takhrij Workflow)

الحالة الحالية (v0.3.0): **لم يُخرَّج أي حديث خارجياً**؛ حقول `grade / grade_by / grade_source / external_url` في `hadiths` فارغة و`verification_status = not_verified_externally` لكل الأحاديث الـ383. المستخرج الآلي يلتقط المتن والسياق فقط.

## تلميحات محلية من حواشي المحقق (ليست تخريجاً)
استُخرجت آلياً من حواشي الطبعة في OCR في `scripts/extract_takhrij_hints.py` → `data/knowledge/takhrij_hints_local.jsonl` وجدول `takhrij_hints` بالقاعدة المحلية:
- **620** تلميحاً؛ **206** مرتبطة بحديث عبر (الصفحة + رقم الحاشية)؛ **316** تحمل حكماً للمحقق أو من نقله (صحيح 137 · ضعيف 126 · حسن 33 · موضوع 8 · حسن لغيره 7 · صحيح لغيره 4 · منكر 1).
- كل سجل: `hint_text` (نص الحاشية)، `grade_hint`، `books_json` (كتب ذكرها المحقق مثل البخاري/مسلم/أحمد)، `numbers_json` (أرقام التخريج)، `source = edition_footnote_ocr`، `release_status = edition_restricted`، `verification_status = editor_footnote_extracted_not_independently_verified`.
- **سياسة إلزامية:** عمل المحقق/الطبعة حقوقه غير محسومة؛ لذلك هذه البيانات **محلية فقط**، جدول `takhrij_hints` **فارغ في القاعدة العامة والتصدير العام** (يفحصه `validate` و`tests/test_enrichment.py`)، ولا تُنشر نصوص الحواشي ولا تُنقل أحكام المحقق إلى `hadiths.grade*`.
- الاستخدام المشروع: بداية بحثية للمراجع البشري ليعرف أين ذكر المحقق الكتاب/الرقم، ثم يتحقق بنفسه من المصدر الأصلي قبل أي توثيق وفق الخطوات أدناه.

## الخطوات لكل حديث (من `data/review/hadiths_pending_takhrij.jsonl`)
1. اقرأ `hadith_text` و`isnad_or_context_raw` و`page_number` وتأكد أن الاستخراج صحيح (ليس بتراً لجملة أو خطأ OCR).
2. ابحث عن الحديث في المصادر المعتمدة (كتب التسعة، الموسوعات الحديثية، تخريجات المحققين).
3. سجّل في `config/sources/sources.json` المصدر الخارجي الذي استخدمته (عنوان، مؤلف، رابط، تاريخ، ترخيص) واحصل على `source_id`، وأضفه إلى جدول `external_sources` (يعاد بناؤه من الملف).
4. أنشئ سجلاً تحديثياً JSONL:
```json
{
  "hadith_id": "hdt-00012",
  "external_source_id": "src-mawsuah-hadith",
  "external_hadith_number": "1234",
  "external_url": "https://...",
  "grade": "صحيح",
  "grade_by": "اسم المحدّث",
  "grade_source": "الكتاب/الموقع/الصفحة",
  "verification_status": "verified_external_documented",
  "takhrij_status": "verified",
  "verification_notes": "نص التخريج كما ورد، مع أي اختلاف رواية.",
  "reviewed_by": "اسم المراجع",
  "reviewed_at": "YYYY-MM-DD"
}
```
5. ادمجه في `data/knowledge/hadiths.jsonl` (أو عبر سكربت دمج مستقبلي) ثم: `build-db` → `export` → `validate`.
6. عند اختلاف الحكام (صحيح/ضعيف/حسن): لا تختَر واحداً؛ اذكر الأحكام وقائليها ومصادرها في `verification_notes`.

## ما لا يجوز
- ملء `grade` من الذاكرة أو من محرك بحث دون مصدر.
- نقل حكم ابن القيم («صحيح»، «ضعيف») إلى `grade` كأنه حكم تخريج خارجي.
- حذف حديث لعدم إمكان التخريج.

## مثال على شكل التلميح المحلي (بدون نشر النص في التصدير العام)
```json
{
  "hint_id": "tkh-00003",
  "hadith_id": "hdt-00273",
  "page_number": 427,
  "footnote_marker": "2",
  "grade_hint": null,
  "books_mentioned": [{"book": "صحيح البخاري", "entity_id": "sahih_bukhari", "number": "5687"}],
  "source": "edition_footnote_ocr",
  "verification_status": "editor_footnote_extracted_not_independently_verified",
  "release_status": "edition_restricted"
}
```
هذه **حقول تحريرية للطبعة** لا تُعدّ تخريجاً؛ على الباحث التحقق منها مقابل الطبعات المحققة (أو قواعد حديثية موثقة) ثم توثيقها وفق الخطوات أعلاه.

## سياسة التحقق من التلميحات
- لا تُعرض التلميحات في صفحة `site/` ولا في `data/exports/public/` ولا في `pmkb_public.sqlite`.
- لا تُستخدم `grade_hint` كحكم نهائي؛ عند اختلاف حكم المحقق مع مصادر أخرى يُسجَّل الخلاف كاملاً في `verification_notes`.
