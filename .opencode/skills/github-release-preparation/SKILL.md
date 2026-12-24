---
name: GitHub Release Preparation
description: تجهيز المستودع للإصدار العام: تنظيف الملفات الضخمة/المحمية، التراخيص، وسوم الإصدار، وسير عمل CI
---

# GitHub Release Preparation

## متى تُستخدم
قبل أول `git push` وقبل كل إصدار (vX.Y.Z).

## قائمة التحقق قبل الدفع
1. **لا ملفات محمية/ضخمة في Git:** `.gitignore` يستبعد `*.pdf`, `tools/models/**`, `tools/llama.cpp/**`, `tools/venv*/`, `data/raw/ocr/p*.json`؟ (راجع سياسة النشر) والصفحات المقيدة. تحقق:
   ```bash
   git status --porcelain | Measure-Object   # نظيف
   git ls-files | Select-String -Pattern '\.(pdf|gguf|safetensors|npy)$|data/raw/|tools/models'
   ```
2. **سياسة النشر:** `data/release_policy.json` — النص العام: ص 11-598 (نص المؤلف في الملك العام)؛ المستبعد: ص 1-10 (مقدمة الناشر/المحقق)، ص 599-617 (الفهرس)، صور الطبعة والصور غير المرخصة.
3. **التراخيص:** `LICENSE` (MIT للكود) + `LICENSE-CODE` + `LICENSE-DATA` + `THIRD_PARTY_NOTICES.md` + `ATTRIBUTION.md` + `CITATION.cff`.
4. **الوثائق:** README الثلاثة + docs + `docs/coverage-report.md` محدثة من `validate`.
5. **الاختبارات:** `pytest` أخضر و`validate` `ok=true`؛ `data/review/validation_report.json` محدث.
6. **CI:** `.github/workflows/ci.yml` (اختبارات + validate على البيانات المضمنة) و`release.yml` (إنشاء إصدار GitHub).
7. **الإصدار:** `git tag v0.1.0 && git push origin main --tags` ثم أنشئ Release من الوسم مع ملاحظات الإصدار وقائمة الحدود.

## ما لا يُرفع
- PDF الأصلي، أوزان النماذج، بيئة افتراضية، `data/raw/ocr/*.json` الخام إن كان يحتوي مقدمات الطبعة (يُفضّل استبعاد `data/raw/` و`data/exports/all/` من Git العام)، الصور غير المرخصة، `data/exports/public` المحتوي على مقدمات.

## مخرجاتك
- تقرير جاهزية + قائمة الملفات المتعقبة في Git + ملاحظات الإصدار.
