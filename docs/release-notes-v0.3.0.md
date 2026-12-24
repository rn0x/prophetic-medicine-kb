![موسوعة الطب النبوي — قاعدة معرفة رقمية مفتوحة المصدر](https://tibb-nabawi.i8x.net/assets/brand/og-image.png)

**موسوعة الطب النبوي** — قاعدة معرفة عربية مفتوحة المصدر مبنية من كتاب «الطب النبوي» لابن قيم الجوزية: من نسخة مصوّرة من 617 صفحة إلى متن منظّم وبيانات ومعرفة جاهزة للبحث والتحليل والذكاء الاصطناعي.

**الموقع:** https://tibb-nabawi.i8x.net/ · **المستودع:** https://github.com/rn0x/prophetic-medicine-kb

## أبرز ما في هذا الإصدار
- **موقع ثابت كامل (1,592 صفحة + 404):** صفحة دائمة لكل عنصر وبطاقة وحديث ومرجع قرآني وفصل ووصفة ومقطع، بحث فوري عربي، وضع ليلي/نهاري، وبلا CDN.
- **النطاق العام (ص 11–598):** 226 عنصراً · 226 بطاقة · 636 مقطعاً · 337 حديثاً · 132 مرجعاً قرآنياً · 4,319 ادعاءً · 410 ملاحظات سلامة · 4 صيغ رقى · 218 صورة حرة · 85 تحقق اسم علمي · 18 فصلاً و284 قسماً.
- **بيانات جاهزة:** SQLite مع بحث FTS5 (35 جدولاً)، JSON/JSONL/CSV/Parquet، مجموعة RAG (596 مقطعاً)، ومجموعة تدريب (1,389 مثالاً).
- **ضبط وتحقق:** فصل 382 صفحة من حواشي المحقق (غير منشورة)، إعادة OCR لـ3 صفحات، وضبط العدادات ومجموعة التدريب على النطاق العام فقط.
- **إصلاحات العرض:** شعار جديد، خطوط محلية كاملة، وعرض صحيح للأقواس وأيقونات التحية في النص العربي.
- **تدقيق الترابط والفوائد:** تمييز الألفاظ المشتركة (ظهر/الظهر، عين/العين، صبر/الصَّبِر، نسا/نساء، أذن/إذن، كلى/كلي)، تصحيح تعيين «الأرز» إلى الصنوبر، مراجعة الصور، وإضافة قسم «الفوائد والمنافع في الكتاب» مع المصادر (390 فائدة موثقة في 138 بطاقة).

## محتويات الإصدار
| الملف | المحتوى | الحجم |
|---|---|---|
| [al-tibb-al-nabawi-original-scan.pdf](https://github.com/rn0x/prophetic-medicine-kb/releases/download/v0.3.0/al-tibb-al-nabawi-original-scan.pdf) | النسخة المصورة الأصلية (617 صفحة، بلا طبقة نصية) — مرجع للمصدر | 137 MB |
| [pmkb_public.sqlite](https://github.com/rn0x/prophetic-medicine-kb/releases/download/v0.3.0/pmkb_public.sqlite) | قاعدة SQLite العامة + بحث FTS5 | 15.3 MB |
| [JSON](https://github.com/rn0x/prophetic-medicine-kb/releases/download/v0.3.0/pmkb-public-json.zip) · [JSONL](https://github.com/rn0x/prophetic-medicine-kb/releases/download/v0.3.0/pmkb-public-jsonl.zip) · [CSV](https://github.com/rn0x/prophetic-medicine-kb/releases/download/v0.3.0/pmkb-public-csv.zip) · [Parquet](https://github.com/rn0x/prophetic-medicine-kb/releases/download/v0.3.0/pmkb-public-parquet.zip) | التصديرات المنظمة كاملة | 2 MB لكل ملف |
| [pmkb-public-rag.zip](https://github.com/rn0x/prophetic-medicine-kb/releases/download/v0.3.0/pmkb-public-rag.zip) | مجموعة RAG (596 مقطعاً) | 338 KB |
| [pmkb-public-training.zip](https://github.com/rn0x/prophetic-medicine-kb/releases/download/v0.3.0/pmkb-public-training.zip) | مجموعة التدريب (1,389 مثالاً) | 256 KB |
| [pmkb-public-images.zip](https://github.com/rn0x/prophetic-medicine-kb/releases/download/v0.3.0/pmkb-public-images.zip) | 240 صورة حرة + بيانات النسب والتراخيص | 32.6 MB |
| [pmkb-public-docs.zip](https://github.com/rn0x/prophetic-medicine-kb/releases/download/v0.3.0/pmkb-public-docs.zip) | الوثائق والتراخيص والنسب والتقارير | 52 KB |

## التراخيص والحدود
- الكود **MIT** · البيانات المنظمة **CC BY 4.0** · النص التراثي **ملك عام** · الصور بحسب كل ملف · PDF الأصلي مرجع للمصدر لا يغطيه ترخيص CC BY 4.0.
- **لا يوجد تخريج خارجي متحقق ولا أحكام حديثية** في هذا الإصدار (حقول `grade*` فارغة عمداً)، والمراجعة آلية مساعدة تحتاج مراجعة متخصصين.
- المشروع بحثي/تعليمي وليس استشارة طبية، والتحقق العلمي يثبت الاسم اللاتيني/الكيميائي لا التعيين التاريخي للاسم العربي.
