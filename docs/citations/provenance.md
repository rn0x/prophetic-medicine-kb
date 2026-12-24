# الإحالة والتوثيق (Provenance & Citation)

## القاعدة الذهبية
> لا معلومة في الموسوعة بلا موضع في الكتاب. وكل ما هو خارج الكتاب موسوم بذلك صراحةً.

## سلسلة الإحالة
`entity/card/claim/hadith` → `passage_id` → `page_number` (PDF) → `chapter_id`/`section_id` (عنوان الطبعة) → النص في `data/raw/ocr/pNNNN.json`.

## طبقات النسبة في `claims`
| `claim_type` | علامة في النص | `attributed_to` |
|---|---|---|
| `hadith` | «…» بعد ذكر النبي ﷺ/رسول الله | «النبي محمد ﷺ (نص منقول في الكتاب)» |
| `quran_verse` | ﴿…﴾ | — |
| `quoted_other` | «قال/ذكر/حكى فلان» أو اقتباس «…» بلا سياق نبوي | اسم المنقول عنه (آلي) |
| `transmitted_experience` | «جُرّب/مجرب/تجربة» | — |
| `author_inference` | «فدل ذلك/يدل على/فتبين» | ابن قيم الجوزية |
| `author_statement` | الافتراضي لجملة المؤلف | ابن قيم الجوزية |

`classification_confidence` و`review_flags` يوضحان درجة الثقة؛ الجمل المختلطة (اقتباس داخل كلام المؤلف) تُوسم `mixed_quotation_in_sentence`.

## الأحاديث
- يُستخرج النص بين «» فقط، مع `isnad_or_context_raw` (السياق السابق) و`narrator` إن التُقط.
- `verification_status = not_verified_externally`، `takhrij_status = pending_external_verification`، الحقول `grade/grade_by/grade_source/external_url` **فارغة**.
- **تلميحات حواشي المحقق (v0.3.0):** استُخرجت آلياً 620 حاشية/تلميحاً من حواشي الطبعة في OCR (206 مرتبطة بحديث عبر الصفحة + رقم الحاشية؛ 316 تحمل حكماً للمحقق/نقله) في `data/knowledge/takhrij_hints_local.jsonl` وجدول `takhrij_hints` **محلياً فقط** بوسم `edition_restricted`. **لا تُنشر** (فارغة في التصدير العام والقاعدة العامة) ولا تُدمج في `hadiths.grade*`، وليست تخريجاً خارجياً متحققاً. تبقى حقول الأحكام فارغة.
- إجراءات التخريج في `docs/citations/takhrij-workflow.md`.

## الآيات
- `quran_references`: `verse_text` بين ﴿﴾، `reference_raw` بين []، `surah_name`، `surah_number`، `ayah` (تُطابق مع قائمة السور الـ114).
- ما لا يحمل مرجعاً بين [] يُوسم `reference_needs_review` ولا يُخمَّن.

## الآراء العلمية والتنبيهات الحديثة
- `modern_evidence_status` افتراضه `not_reviewed` لكل الادعاءات.
- تنبيهات السلامة الحديثة في `safety_notes` بمصدر `project_curation` ولا تُنسب للمؤلف.
- أي إضافة علمية حديثة مستقبلاً تتطلب سجلاً في `external_sources` (رابط، تاريخ، ترخيص) ووسم الدليل.

## ما يجب إظهاره في أي واجهة
اسم الكتاب، المؤلف، الصفحة، عنوان القسم، نص المقطع، وحالة التحقق («نص مستخرج آلياً — غير مراجع بشرياً» عند الاقتضاء).
