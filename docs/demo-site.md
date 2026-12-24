# الموقع التفاعلي (Demo Site) — v0.3.0

أُعيد بناء الموقع في v0.3.0 ليصبح **موقعاً ثابتاً كاملاً** بدلاً من صفحة واحدة:

- **الدليل الكامل:** [docs/site.md](site.md)
- **البناء:** `python scripts/build_brand.py && python scripts/build_site.py`
- **المخرجات:** `site/` (1,606 صفحة + 404 · 219 صورة · 16 ملف تحميل · `sitemap.xml` · `robots.txt` · `manifest.webmanifest` · `llms.txt`).
- **النطاق:** يُبنى من `data/exports/public/` و`data/images/external/` و`ATTRIBUTION.md` فقط؛ لا يقرأ البيانات المحلية (الحواشي المفصولة، `data/raw`، `data/knowledge`، `data/database`).
- **التشغيل المحلي:** `python -m http.server 8000` ثم `http://localhost:8000/site/` (أو افتح `site/index.html` مباشرة).
- **النشر:** GitHub Pages عبر `.github/workflows/pages.yml` → <https://rn0x.github.io/prophetic-medicine-kb/>.

أبرز ميزات الموقع الجديد: صفحات دائمة لكل عنصر/بطاقة/حديث/مرجع قرآني/فصل/وصفة/مقطع، بحث فوري عربي، JSON-LD وOpen Graph وcanonical لكل صفحة، شبكة ترابط تفاعلية، وضع نهاري/ليلي، أيقونات SVG احترافية بلا إيموجي، وصفحة تحميل وأمثلة بلغات متعددة.
