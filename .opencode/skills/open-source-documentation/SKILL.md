---
name: Open Source Documentation
description: كتابة وإدامة التوثيق العربي/الإنجليزي للمشروع: المعمارية، نموذج البيانات، الاستخراج، الإحالة، التكامل، والتراخيص
---

# Open Source Documentation

## متى تُستخدم
عند إضافة ميزة أو تغيير مخطط/أوامر أو قبل إصدار.

## الملفات الملزمة
- `README.md` (مدخل عربي مختصر + روابط) و`README_AR.md` و`README_EN.md`: التثبيت، التشغيل، أمثلة، بنية المستودع، الحدود والتراخيص.
- `docs/architecture.md`: المراحل، تدفق البيانات، الطبقات الثلاث، قرارات التصميم والافتراضات.
- `docs/data-model/README.md`: الجداول، العلاقات، أمثلة SQL، حالة التحقق.
- `docs/extraction/`: الفحص، OCR والتقييم، البنية، الصور.
- `docs/citations/`: الإحالة، التخريج، السلامة الطبية.
- `docs/integration/`: Python / Node / Android / REST اختياري.
- `docs/coverage-report.md`: مُوَلَّد آلياً — لا تحرره يدوياً.
- `ATTRIBUTION.md`, `THIRD_PARTY_NOTICES.md`, `CITATION.cff`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `LICENSE*`.

## قواعد
1. كل رقم في التوثيق يُنسخ من `data/review/coverage.json` أو مخرج CLI فعلي — لا تقديرات.
2. كل أمر موثق يجب أن يُختبر من مجلد نظيف (راجع `docs/integration/quickstart.md`).
3. اذكر بوضوح ما لم يكتمل: التخريج الخارجي، المراجعة البشرية، الهوية النباتية.
4. حافظ على الترخيص المزدوج: الكود MIT (`LICENSE-CODE`) والبيانات بحسب `LICENSE-DATA` و`data/release_policy.json`.
5. الوثائق الإنجليزية مختصرة وتشير للملفات العربية عند التفصيل.

## مخرجاتك
- تحديث الملفات المتأثرة + قائمة تحقق أن الروابط النسبية تعمل.

## ملفات ذات صلة
`docs/`, `README*.md`, `scripts/build_coverage_docs.py` (توليد التقارير)
