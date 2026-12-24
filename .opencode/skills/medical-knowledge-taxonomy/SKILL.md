---
name: Medical Knowledge Taxonomy
description: إدارة التصنيف الهرمي المرن للطب النبوي والتراث الطبي، توسيعه دون كسر المخطط، وتصنيف العناصر والادعاءات
---

# Medical Knowledge Taxonomy

## متى تُستخدم
عند إضافة كتاب جديد أو فئات/عناصر جديدة أو مراجعة تصنيف.

## المدخلات
`config/taxonomy/taxonomy.json` (فئات هرمية + أنواع كيانات)، `config/taxonomy/lexicon.json`.

## البنية
- **أنواع الكيانات:** plant, food, beverage, oil, substance, mineral, animal_product, animal, disease, symptom, method, recipe, body_part, person, book, topic, other.
- **الفئات الجذرية:** النباتات والأعشاب، الأطعمة والأغذية، المشروبات، الزيوت والدهون، المواد الطبيعية والمعادن، الأمراض والأعراض، طرق العلاج، الوصفات، الأحاديث والآثار، القرآن والأدعية، أعضاء الجسم، الأعلام، الحيوانات، الكتب، موضوعات أخرى.
- كل فئة: `id` لاتيني صغير، `name_ar`, `name_en`, `parent_id` (أو null)، `entity_types`.

## قواعد التوسعة
1. أضف الفئة الجديدة تحت أب موجود؛ لا تغيّر معرّفات قديمة (تُستخدم في قاعدة البيانات).
2. لكل عنصر فئة واحدة `category_id` رئيسية؛ العلاقات المتعددة تُعبَّر في `relations` وليست بتكرار العنصر.
3. لا تخلط التصنيف Biomedicai الحديث بالتصنيف التراثي؛ التصنيف هنا **موضوعي وظيفي** (نبات/غذاء/مرض/طريقة) وليس تشخيصاً.
4. حديث/آية/وصفة ليست «كيانات» طبية تُصنّف كنبات؛ لها جداولها (`hadiths`, `quran_references`, `recipes`).
5. عند نقل عنصر من فئة لأخرى: حدّث `scripts/build_lexicon.py` ثم أعد التوليد والبناء.

## معايير الإخراج
- JSON صالح؛ كل `parent_id` موجود؛ لا دورات.
- كل `entity.category_id` موجود في taxonomy و`entity_type` مسموح في الفئة.

## فحوص الجودة
```bash
python -m pmkb extract && python -m pmkb build-db && python -m pmkb validate
```
- تأكد من عدم ظهور تصادم أسماء بديلة عند إعادة بناء المعجم.
- راجع توزيع العناصر حسب الفئة في `docs/coverage-report.md`.

## مثال
إضافة فئة `honey_bee_products` تحت `foods_nutrition` ثم إسناد `honey` إليها في المعجم.

## ملفات ذات صلة
`config/taxonomy/`, `src/pmkb/extract.py`, `docs/data-model/taxonomy.md`
