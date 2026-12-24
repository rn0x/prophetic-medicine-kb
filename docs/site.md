# الموقع الثابت (Static Showcase Site)

الموقع في `site/` هو **موقع ثابت كامل** مولّد آلياً من التصدير العام فقط عبر `scripts/build_site.py`، ويعمل من `file://` أو على أي استضافة ثابتة (GitHub Pages، Netlify، Cloudflare Pages، S3…). لا يحتاج قاعدة بيانات ولا خادم خلفي ولا أي CDN خارجي.

## ماذا يوجد في `site/`؟

| المسار | المحتوى |
|---|---|
| `index.html` | الصفحة الرئيسية: البطل، الإحصاءات، الأبواب، الأنواع، الأكثر ذكراً، الطبقات، التحميل والأمثلة |
| `entities/index.html` + `entities/<id>/index.html` | فهرس العناصر (233) وصفحة دائمة لكل عنصر: صورة بنسبها، خلاصة اقتباسية، تحقق علمي، إشارات المتن مع تظليل اللفظ، علاقات، سلامة |
| `cards/index.html` + `cards/<id>/index.html` | فهرس البطاقات (233) وصفحة لكل بطاقة مع مقاطعها المصدرية |
| `chapters/index.html` + `chapters/<id>/index.html` | الفصول (18) وأقسامها ومقاطعها |
| `hadiths/index.html` + `hadiths/<id>/index.html` | الأحاديث المستخرجة (337) بلا أحكام، مع السياق والبيانات الوصفية |
| `quran/index.html` + `quran/<id>/index.html` | المراجع القرآنية (132) مع السورة والآية |
| `passages/<id>/index.html` | صفحة دائمة لكل مقطع من متن المؤلف (636): النص، العناصر، الادعاءات (بمعرّفات مرساة)، الأحاديث، الآيات، السلامة، الوصفات |
| `safety/index.html` | ملاحظات السلامة (410) مع تصفية حسب المصدر |
| `recipes/index.html` + `recipes/<id>/index.html` | صيغ الرقى المكتوبة المرشحة (4) مع تنبيهات واضحة |
| `graph/index.html` | شبكة الترابط التفاعلية (Canvas) من علاقات التلازم |
| `search/index.html` + `assets/js/search-data.js` | بحث فوري في العناصر والبطاقات والأحاديث والآيات والمقاطع والادعاءات والوصفات |
| `data/index.html` | مركز التحميل (16 ملفاً) وأمثلة SQL / Python / Node.js / Android / RAG / CLI وجداول نموذج البيانات |
| `about/index.html` | المنهجية والحدود والتراخيص والاستشهاد |
| `attribution/index.html` | جدول نسب الصور الـ219 وتراخيصها |
| `404.html` · `sitemap.xml` · `robots.txt` · `manifest.webmanifest` · `llms.txt` | ملفات SEO والـPWA ودليل نماذج اللغة |
| `assets/css/site.css` · `assets/js/site.js` | تصميم RTL متجاوب مع وضعين نهاري/ليلي وأيقونات SVG (بلا إيموجي) |
| `assets/img/<id>.jpg` | نسخ مصغّرة (760px) من الصور الحرة المرخصة |
| `assets/fonts/` | Amiri و IBM Plex Sans Arabic (SIL OFL 1.1) — `LICENSE-NOTICE.md` |
| `assets/brand/` | الشعار (SVG/PNG)، الأيقونات، `favicon.ico`، `og-image.png` |
| `downloads/` | SQLite، وأرشيفات ZIP للتصديرات والصور والوثائق + SHA-256 |
| `manifest.json` | بيان بناء الموقع (الإحصاءات والأحجام والبصمات) |

> ملاحظة: `docs/site.md` القديم أُلغي واستُبدل بهذا الملف لتقليل تشتيت ملفات README.

## البناء

```bash
python scripts/build_brand.py    # شعار + صور README + شارات + og-image (يتطلب Chrome/Chromium)
python scripts/build_site.py     # يبني site/ بالكامل من data/exports/public فقط
```

- `scripts/build_site.py` **لا يقرأ** `data/knowledge/` ولا `data/raw/` ولا `data/database/` ولا `data/exports/all/` ولا جدول `takhrij_hints`.
- كل النصوص مثبتة في HTML (تعمل بلا JavaScript)؛ JavaScript يحسّن التجربة فقط (الوضع الليلي، القوائم، البحث، الفلاتر، الشبكة، النسخ).
- للتحقق: `python -m pytest -q` (يشمل فحوص SEO، الروابط الداخلية، JSON-LD، منع الإيموجي، منع أي تسريب محلي).

## التشغيل المحلي

```bash
python -m http.server 8000
# ثم افتح: http://localhost:8000/site/
```

أو افتح `site/index.html` مباشرة من نظام الملفات (كل الروابط الداخلية نسبية وتنتهي بـ `index.html`).

## النشر على GitHub Pages

- ملف `.github/workflows/pages.yml` يرفع `site/` تلقائياً عند الدفع إلى `main` عبر `actions/upload-pages-artifact` + `actions/deploy-pages`.
- إن أردت استضافة الموقع على نطاق آخر أو مستودع مختلف، عدّل `base_url` في `config/site.json` (أو مرّر `SITE_BASE_URL` عند البناء) ثم أعد البناء. الروابط الداخلية نسبية، و`canonical`/`sitemap`/`robots` تستخدم `base_url`.
- ملف `.nojekyll` موجود داخل `site/` حتى لا يتجاوز Jekyll أي مسار.

## SEO والروابط الدائمة

- لكل صفحة: `<title>` فريد، `meta description`، `link rel="canonical"`، Open Graph، Twitter Card، وJSON-LD (`WebSite` + `SearchAction`، `Dataset`، `DefinedTerm`، `CreativeWork`/`Quotation`/`Chapter`، `BreadcrumbList`).
- لكل معلومة رابط دائم: عنصر، بطاقة، حديث، مرجع قرآني، فصل، وصفة، مقطع؛ والادعاءات تحمل معرّفات مرساة (`#clm-...`) داخل صفحة المقطع، وملاحظات السلامة (`#sft-...`).
- `sitemap.xml` يضم جميع الصفحات (1,606 صفحة) و`robots.txt` يشير إليه، و`llms.txt` يوجز المحتوى لنماذج اللغة.
- روابط الصور في `og:image` تستخدم صور العناصر نفسها في صفحات العناصر لمعاينات اجتماعية أفضل.

## الأصول البصرية

- الشعار: علامة هندسية بسيطة تجمع حرف «الطاء» وبذرة/ورقة داخل مربع زمردي مستدير، بخط Amiri للكلمة والذهب للتفاصيل: `site_src/brand/logo-mark.svg`.
- الأيقونات: مجموعة SVG خطية متسقة (24px، سماكة 1.7) في `scripts/site_icons.py` — لا إيموجي في أي صفحة.
- الصور التوضيحية للـREADME: `docs/assets/banner.png`، `architecture.png`، `features.png`، `verification.png`، `logo.png`، `site-preview.png`، `social-preview.png`.
