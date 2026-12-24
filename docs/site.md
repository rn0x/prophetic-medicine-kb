# الموقع الثابت (Static Showcase Site)

الموقع في `site/` هو **موقع ثابت كامل** مولّد آلياً من التصدير العام فقط عبر `scripts/build_site.py`، ويعمل من `file://` أو على أي استضافة ثابتة (GitHub Pages، Netlify، Cloudflare Pages، S3…). لا يحتاج قاعدة بيانات ولا خادم خلفي ولا أي CDN خارجي.

## ماذا يوجد في `site/`؟

| المسار | المحتوى |
|---|---|
| `index.html` | الصفحة الرئيسية: البطل، الإحصاءات، الأبواب، الأنواع، الأكثر ذكراً، الطبقات، التحميل والأمثلة |
| `entities/index.html` + `entities/<id>/index.html` | فهرس العناصر (226) وصفحة دائمة لكل عنصر: صورة بنسبها، خلاصة اقتباسية، تحقق علمي، إشارات المتن مع تظليل اللفظ، علاقات، سلامة |
| `cards/index.html` + `cards/<id>/index.html` | فهرس البطاقات (226) وصفحة لكل بطاقة مع مقاطعها المصدرية |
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
| `attribution/index.html` | جدول نسب الصور الـ218 وتراخيصها |
| `404.html` · `CNAME` · `sitemap.xml` · `robots.txt` · `manifest.webmanifest` · `llms.txt` | ملفات SEO والـPWA ودليل نماذج اللغة ونطاق GitHub Pages المخصص (`CNAME` مولّد من `base_url`) |
| `assets/css/site.css` · `assets/js/site.js` | تصميم RTL متجاوب مع وضعين نهاري/ليلي وأيقونات SVG (بلا إيموجي) |
| `assets/img/<id>.jpg` | نسخ مصغّرة (760px) من الصور الحرة المرخصة |
| `assets/fonts/` | Amiri و IBM Plex Sans Arabic وNoto Naskh Arabic (مقتطف أيقونات التحية) — SIL OFL 1.1 — `LICENSE-NOTICE.md` |
| `assets/brand/` | الشعار (`logo-mark.svg` الأصلي + `logo-mark.png` المستخدم في الصفحات)، `favicon.svg` المضغوط، `favicon.ico`، أيقونات التطبيق، `og-image.png` |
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
- **النطاق المخصص:** `base_url` في `config/site.json` هو `https://tibb-nabawi.i8x.net`، ويولّد `build_site.py` الملف `site/CNAME` تلقائياً من المضيف. في إعدادات DNS للنطاق `i8x.net` أضف سجلاً: `CNAME` · الاسم `tibb-nabawi` · الهدف `rn0x.github.io` (وضع DNS only إن كان النطاق على Cloudflare). في GitHub: `Settings → Pages → Custom domain: tibb-nabawi.i8x.net` ثم `Enforce HTTPS` بعد إصدار الشهادة.
- إن أردت استضافة الموقع على نطاق آخر أو مستودع مختلف، عدّل `base_url` (أو مرّر `SITE_BASE_URL` عند البناء) ثم أعد البناء؛ يُحدَّث `CNAME` و`canonical` و`sitemap.xml` و`robots.txt` و`llms.txt` وJSON-LD معاً. الروابط الداخلية نسبية.
- ملف `.nojekyll` موجود داخل `site/` حتى لا يتجاوز Jekyll أي مسار.
- صفحة `data/` وصفحة `about/` تربطان النسخة المصورة الأصلية (PDF) المرفقة كأصل في GitHub Releases كمرجع للمصدر؛ وهي ليست ضمن ملفات التحميل المتتبعة في `site/downloads/`.

## SEO والروابط الدائمة

- لكل صفحة: `<title>` فريد، `meta description`، `link rel="canonical"`، Open Graph، Twitter Card، وJSON-LD (`WebSite` + `SearchAction`، `Dataset`، `DefinedTerm`، `CreativeWork`/`Quotation`/`Chapter`، `BreadcrumbList`).
- لكل معلومة رابط دائم: عنصر، بطاقة، حديث، مرجع قرآني، فصل، وصفة، مقطع؛ والادعاءات تحمل معرّفات مرساة (`#clm-...`) داخل صفحة المقطع، وملاحظات السلامة (`#sft-...`).
- `sitemap.xml` يضم جميع الصفحات (1,592 صفحة) و`robots.txt` يشير إليه، و`llms.txt` يوجز المحتوى لنماذج اللغة.
- روابط الصور في `og:image` تستخدم صور العناصر نفسها في صفحات العناصر لمعاينات اجتماعية أفضل.

## الأصول البصرية

- الشعار: قوس محراب أخضر يحتضن أوراقاً طبية خضراء وهاوناً ذهبياً وكتاباً مفتوحاً، على خلفية شفافة: `site_src/brand/logo-mark.svg` (الشعار المعتمد كما قدّمه صاحب المشروع). يولّد `scripts/build_brand.py` منه: `logo-mark.png` (المستخدم في الصفحات)، `favicon.svg` المضغوط (يضم صورة 64px بدل الـSVG الكامل)، `favicon.ico`، أيقونات التطبيق 192/512 و`apple-touch-icon` (على بلاطة كريمية بمنطقة آمنة)، `logo-lockup.png`، `og-image.png` (1200×630) و`docs/assets/social-preview.png` (1280×640 للمستودع).
- الأيقونات: مجموعة SVG خطية متسقة (24px، سماكة 1.7) في `scripts/site_icons.py` — لا إيموجي في أي صفحة.
- الخطوط: مقتطفات WOFF2 مبنية من TTFs الأصلية لـAmiri وIBM Plex Sans Arabic تشمل Arabic + Latin الأساسي **والقوسين `(` و`)` معاً** (ضروري لانعكاس bidi الصحيح في RTL)، إضافة إلى `pmkb-honorifics.woff2` (Noto Naskh Arabic، `unicode-range: U+FD40-FD45, U+FDFF`) لأيقونات التحية التي لا يحويها Amiri. التفاصيل في `site_src/fonts/LICENSE-NOTICE.md`.
- الصور التوضيحية للـREADME: `docs/assets/banner.png`، `architecture.png`، `features.png`، `verification.png`، `logo.png`، `site-preview.png`، `social-preview.png`.
