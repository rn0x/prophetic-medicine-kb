---
name: Hadith Extraction and Takhrij
description: استخراج الأحاديث والآثار من النص، فصل المتن عن شرح المؤلف، وتوثيق التخريج الخارجي بأمانة دون اختراع أحكام
---

# Hadith Extraction & Takhrij

## متى تُستخدم
عند استخراج نص نبوي من الكتاب أو إضافة تخريج خارجي موثق.

## المدخلات
- مقاطع الكتاب (`passages.jsonl`) و`data/knowledge/hadiths.jsonl`.
- مصادر التخريج الموثقة (كتب الحديث المحققة، الموسوعات المعتمدة) — عبر البحث الخارجي الاختياري.

## الخطوات
1. `python -m pmkb extract` يستخرج الأقواس «…» في سياق نبوي إلى `hadiths.jsonl` مع: `hadith_text`, `narrator` (إن التُقط), `source_reference_raw` (مثل «رواه البخاري»), `footnote_marker`, `isnad_or_context_raw`، و`verification_status=not_verified_externally`.
2. راجع `data/review/hadiths_pending_takhrij.jsonl`.
3. لكل حديث تريد تخريجه: ابحث في مصدر معتمد، ثم املأ فقط الحقول الموثقة: `external_source_id`, `external_hadith_number`, `external_url`, `grade`, `grade_by`, `grade_source`, `verification_status=verified_external_documented`, `takhrij_status=verified`.
4. سجّل المصدر في `config/sources/sources.json` (العنوان، المؤلف، الرابط، تاريخ الاطلاع، الترخيص).
5. عند اختلاف الأحكام: اذكر الحكمين مع قائلهما ومصدرهما في `verification_notes` ولا تختَر واحداً دون دليل.

## قواعد لا تُخالَف
- لا تخترع رقماً أو راوياً أو حكماً. المجهول يبقى فارغاً مع `pending`.
- حكم ابن القيم في الكتاب («صحيح»، «ضعيف») يُسجَّل كقول المؤلف لا كحكم تخريج خارجي.
- لا تنسب شرح المؤلف إلى النبي ﷺ؛ المتن بين «» منفصل عن الشرح.
- الحديث بلا تخريج يبقى في القاعدة ولا يُحذف.

## معايير الإخراج
- كل حديث: نص + صفحة + `passage_id` + حالة تحقق.
- الجداول: `hadiths`, `citations`, `external_sources` متسقة.
- `validate` يشترط: `no_fabricated_takhrij` (الحقول فارغة ما لم يُوثَّق).

## مثال (تحديث موثق)
```json
{"hadith_id":"hdt-00012","verification_status":"verified_external_documented","external_hadith_number":"...","grade":"...","grade_by":"...","grade_source":"...","external_url":"https://...","takhrij_status":"verified"}
```

## ملفات ذات صلة
`src/pmkb/extract.py`, `src/pmkb/validate.py`, `docs/citations/takhrij-workflow.md`
