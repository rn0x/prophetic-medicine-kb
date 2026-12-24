---
name: Source Citation and Provenance
description: نظام الإحالة والتوثيق لكل معلومة في المشروع: الصفحة، المقطع، نوع النسبة، وحالة التحقق
---

# Source Citation & Provenance

## المبدأ
كل معلومة في القاعدة يجب أن تُعرض مع مصدرها؛ كل حساب أو صياغة خارج النص يجب أن يكون موسوماً بذلك.

## الأعمدة الإلزامية للإحالة
| الكيان | الإحالة الدنيا |
|---|---|
| `passages` | `passage_id`, `page_number`, `chapter_id`, `section_id` |
| `entities`/`mentions` | `passage_id`, `page_number` |
| `claims` | `source_document`, `source_page`, `source_passage_id`, `claim_type`, `attributed_to`, `verification_status` |
| `hadiths` | `hadith_text`, `page_number`, `passage_id`, `verification_status`, `takhrij_status` |
| `quran_references` | `verse_text`, `reference_raw`, `surah_name/number`, `ayah`, `verification_status` |
| `knowledge_cards` | `summary_source_passage_ids` + `card_passages` + `pages` |
| `images` | `source_url`, `source_page_url`, `author`, `license`, `license_url`, `attribution_text` |

## طبقات نسبة النص
1. **نبوِي:** النص بين «…» في سياق نبوي → `hadith` مع `verification_status=not_verified_externally` (حتى يُخرَّج).
2. **قرآني:** ﴿…﴾ [سورة: آية] → `quran_verse` + `quran_references`.
3. **نقل عن الغير:** «قال فلان…» → `quoted_other` مع `attributed_to`.
4. **كلام المؤلف:** `author_statement` (أو `author_inference` عند صيغ الاستدلال).
5. **تجربة منقولة:** `transmitted_experience`.
6. **خارجي حديث:** لا يُنسب للمؤلف أبداً؛ يُخزَّن في `safety_notes` بمصدر `project_curation` أو في `external_sources`/`modern_evidence_status`.

## قواعد العمل
- لا تستشهد بمحرك بحث كمصدر نهائي؛ اذهب للمصدر الأصلي.
- سجّل تاريخ الاطلاع والرابط لكل مصدر خارجي في `config/sources/sources.json` أو `external_sources`.
- إذا لم يُتحقق من شيء: `verification_status` يوضح ذلك ولا يُترك الحقل مضللاً.

## فحوص الجودة
- `validate`: `claims_have_source`, `claims_verbatim_in_passage`, `cards_without_sources=0`, `no_fabricated_takhrij`.
- عند عرض مقطع في أي واجهة أظهر: الكتاب، الصفحة، القسم، `passage_id`.

## ملفات ذات صلة
`src/pmkb/extract.py`, `src/pmkb/db.py`, `docs/citations/provenance.md`
