---
name: Botanical Image Identification
description: ضبط هوية النباتات التاريخية وربط الصور بالعناصر بدرجات ثقة، دون اعتبار الأسماء الشعبية مطابقة تلقائية لاسم علمي
---

# Botanical Image Identification

## متى تُستخدم
عند ربط صورة (من الكتاب أو من Commons) بعنصر نباتي/غذائي، أو اقتراح اسم علمي له.

## المبادئ
1. الاسم الوارد في الكتاب (مثل «الشونيز»، «القسط»، «الورس») قد يختلف إقليمياً وعصوراً؛ لا تطابق تلقائياً.
2. لكل عنصر نباتي تُسجَّل: `scientific_name`, `scientific_name_status` بأحد القيم:
   - `commonly_identified` (تعيين شائع واسع القبول)،
   - `genus_level` (الجنس فقط مؤكد)،
   - `uncertain` (احتمالات متعددة — لا تعتمد صورة نوع منها).
3. الصورة الخارجية تُوسم `identification_status = candidate_illustration_not_taxonomically_verified` حتى مراجعة مختص تصنيف.
4. أمثلة حساسة: الزيتون≠زيت الزيتون؛ السواك=الأراك؛ الورس=Flemingia grahamiana؛ الوسمة قد تكون Indigofera tinctoria أو Isatis tinctoria؛ اليقطين يشمل القرع؛ الأرز قد يعني الحب أو شجر الصنوبر؛ القسط أنواع؛ الصبر قد يعني الصبار أو الصبر بمعنى الاحتمال.
5. عند غياب صورة مطابقة مؤكدة: اترك العنصر بلا صورة؛ لا تضع صورة نوع قريب.

## الخطوات
1. ابحث في `config/taxonomy/lexicon.json` عن حالة الاسم العلمي للعنصر.
2. للتحقق الخارجي: استخدم قواعد تصنيف موثوقة (POWO / World Flora Online / GBIF) وسجّل الرابط وتاريخ الاطلاع.
3. حدّث الحالة في `scripts/build_lexicon.py` ثم أعد `python scripts/build_lexicon.py` و`extract` و`knowledge` و`build-db`.
4. عند اعتماد صورة: تأكد أن `entity_id` الصحيح مرتبط بها في manifest.

## فحوص الجودة
- لا توجد حالة `scientific_name_status` فارغة مع وجود اسم علمي.
- راجع `review_flags` في البطاقات: `scientific_identification_not_final`.

## ملفات ذات صلة
`scripts/build_lexicon.py`, `scripts/fetch_wikimedia_images.py`, `data/knowledge/cards.json`
