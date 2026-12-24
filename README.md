<p align="center">
  <img src="docs/assets/logo.png" width="430" alt="موسوعة الطب النبوي — Prophetic Medicine Knowledge Base">
</p>

<h1 align="center">موسوعة الطب النبوي</h1>

<p align="center"><strong>قاعدة معرفة رقمية عربية مفتوحة المصدر</strong> مبنية من كتاب «الطب النبوي» لابن قيم الجوزية<br>من نسخة مصوّرة (617 صفحة) إلى متن منظّم، وعناصر معرفية، وبطاقات اقتباسية، وأحاديث وآيات، وصور موثقة الترخيص، وبيانات جاهزة للبحث والتحليل والذكاء الاصطناعي.</p>

<p align="center">
  <img src="docs/assets/badges/version.svg" alt="الإصدار v0.3.0">
  <img src="docs/assets/badges/license-code.svg" alt="ترخيص الكود MIT">
  <img src="docs/assets/badges/license-data.svg" alt="ترخيص البيانات CC BY 4.0">
  <img src="docs/assets/badges/validation.svg" alt="فحوص القبول">
  <img src="docs/assets/badges/pages.svg" alt="النطاق العام">
  <img src="docs/assets/badges/ocr.svg" alt="OCR عربي محلي">
  <img src="docs/assets/badges/database.svg" alt="SQLite FTS5">
  <img src="docs/assets/badges/images.svg" alt="صور حرة الترخيص">
  <img src="docs/assets/badges/site.svg" alt="موقع ثابت بلا CDN">
  <a href="https://github.com/rn0x/prophetic-medicine-kb/releases"><img src="https://img.shields.io/github/downloads/rn0x/prophetic-medicine-kb/total?style=flat-square&amp;label=release%20downloads&amp;color=0e4a38" alt="إجمالي تنزيلات الإصدارات من GitHub Releases"></a>
  <a href="https://github.com/rn0x/prophetic-medicine-kb/releases/latest"><img src="https://img.shields.io/github/v/release/rn0x/prophetic-medicine-kb?style=flat-square&amp;label=release&amp;color=9c6f22" alt="أحدث إصدار"></a>
</p>

<p align="center">
  <a href="README_EN.md"><strong>English</strong></a> ·
  <a href="https://tibb-nabawi.i8x.net/"><strong>الموقع الثابت</strong></a> ·
  <a href="https://github.com/rn0x/prophetic-medicine-kb/releases/latest"><strong>الإصدارات والتنزيل</strong></a> ·
  <a href="docs/verification-report.md"><strong>تقرير التحقق</strong></a> ·
  <a href="docs/coverage-report.md"><strong>تقرير التغطية</strong></a>
</p>

<p align="center">
  <a href="https://tibb-nabawi.i8x.net/"><img src="docs/assets/site-preview.png" alt="لقطة من الموقع الثابت لموسوعة الطب النبوي" width="100%"></a>
</p>

---

## <img src="docs/assets/icons/book-open.svg" width="22" height="22" alt=""> ما هذا المشروع؟

مشروع بحثي تراثي/تعليمي يحوّل كتاب **«الطب النبوي» لابن قيم الجوزية** (ت 751هـ / 1350م) — من ملف PDF مصوّر من 617 صفحة بلا طبقة نصية — إلى **قاعدة معرفة عربية قابلة للبحث والتحليل والتدريب**، عبر خط معالجة محلي بالكامل:

1. **OCR عربي محلي** بمحرك `Nuqta-Arabic-OCR 0.8B` (GGUF عبر llama.cpp/CUDA) — بلا خدمات سحابية مدفوعة.
2. **بنية ومقاطع** من الفهرس المدمج (20 فصلاً · 290 قسماً) مع **فصل حواشي المحقق التحريرية** عن متن المؤلف.
3. **معرفة استخراجية** بقواعد شفافة: عناصر، بطاقات اقتباسية، ادعاءات مصنفة حسب قائلها، أحاديث، مراجع قرآنية، علاقات تلازم، ملاحظات سلامة.
4. **تحقق خارجي من الأسماء العلمية/الكيميائية** عبر GBIF + iNaturalist + PubChem (مع فصل واضح عن التعيين التاريخي للاسم العربي).
5. **240 صورة توضيحية حرة الترخيص** (Wikimedia Commons · iNaturalist · Openverse) بأسماء المؤلفين والتراخيص.
6. **تصديرات جاهزة**: SQLite مع بحث FTS5، JSON/JSONL/CSV/Parquet، مجموعة RAG، مجموعة تدريب مستخرجة حتمياً، **وموقع ثابت** كامل مع SEO وروابط دائمة لكل معلومة.
7. **تدقيق الترابط والفوائد**: تمييز الألفاظ المشتركة (ظهر/الظهر، عين/العين، صبر/الصَّبِر، نسا/نساء…) و**قسم «الفوائد والمنافع في الكتاب»** لكل عنصر (138 بطاقة، 390 فائدة موثقة المصدر) مع مراجعة الصور والتحقق المستمر عبر `scripts/audit_kb.py`.

<p align="center">
  <img src="docs/assets/architecture.png" alt="معمارية المشروع: ثلاث طبقات وخط معالجة ومخرجات" width="100%">
</p>

## <img src="docs/assets/icons/database.svg" width="22" height="22" alt=""> الأرقام الأساسية (الإصدار 0.3.0)

| المجال | الأرقام |
|---|---|
| **النطاق العام** | صفحات **11–598** · **636** مقطعاً من متن المؤلف · **18** فصلاً · **284** قسماً |
| **العناصر والبطاقات** | **226** عنصراً معرفياً · **226** بطاقة اقتباسية · **3917** علاقة تلازم |
| **المعرفة** | **4319** جملة مصنفة · **337** حديثاً منقولاً (0 تخريج خارجي · 0 أحكام) · **132** مرجعاً قرآنياً · **410** ملاحظة سلامة · **4** صيغة رقية |
| **التحقق العلمي** | **98 / 98** اسماً لاتينياً/كيميائياً متحققاً خارجياً (منها **85** في العناصر العامة) |
| **الصور** | **240** صورة حرة الترخيص · **218** مرتبطة بالعناصر العامة ومعروضة في الموقع |
| **البيانات** | **35** جدول بيانات + `meta` · **596** مقطع RAG · **1389** مثال تدريب · **382** صفحة فُصلت حواشيها محلياً |
| **الجودة** | **27 / 27** فحص قبول ناجح · **53** اختبار pytest · **1,592** صفحة موقع ثابت · **1280×640** صورة مشاركة للمستودع |

> جميع الأرقام محسوبة من التصدير العام (صفحات 11–598) بعد آخر بناء. راجع [docs/coverage-report.md](docs/coverage-report.md) و[docs/verification-report.md](docs/verification-report.md).

## <img src="docs/assets/icons/download.svg" width="22" height="22" alt=""> تنزيل البيانات

| الملف | المحتوى | الحجم |
|---|---|---|
| [pmkb_public.sqlite](data/exports/public/pmkb_public.sqlite) | قاعدة SQLite العامة: 35 جدولاً + بحث FTS5 + تحقق علمي | SQLite 3 |
| [JSONL](site/downloads/pmkb-public-jsonl.zip) · [JSON](site/downloads/pmkb-public-json.zip) | كل الجداول سطراً/مصفوفة JSON | ZIP |
| [CSV](site/downloads/pmkb-public-csv.zip) · [Parquet](site/downloads/pmkb-public-parquet.zip) | نفس الجداول لبرامج الجداول والمستودعات التحليلية | ZIP |
| [مجموعة RAG](site/downloads/pmkb-public-rag.zip) | 596 مقطعاً مع الصفحة/الفصل/الكيانات وأنواع الادعاءات | ZIP |
| [مجموعة التدريب](site/downloads/pmkb-public-training.zip) | 1389 مثالاً استخراجياً حتمياً (train/val/test + بطاقة) | ZIP |
| [الصور الحرة](site/downloads/pmkb-public-images.zip) | 240 صورة + بيانات المصادر + `ATTRIBUTION.md` | ZIP |
| [الوثائق والتراخيص](site/downloads/pmkb-public-docs.zip) | README والنسب والتراخيص والتقارير | ZIP |
| [النسخة المصورة الأصلية (PDF)](https://github.com/rn0x/prophetic-medicine-kb/releases/download/v0.3.0/al-tibb-al-nabawi-original-scan.pdf) | المصدر الأصلي الذي بُني عليه المشروع: 617 صفحة سكان بلا طبقة نصية — مرفق بالإصدار كمرجع للمصدر | PDF · 137 MB |

- كل الملفات متاحة أيضاً في صفحة التحميل [site/data/index.html](site/data/index.html) ومع أحجام وبصمات SHA-256، ومعها أمثلة **SQL · Python · Node.js · Android (Kotlin) · RAG · CLI**.
- الإصدار الحالي وأرشيفاته الكاملة على [GitHub Releases](https://github.com/rn0x/prophetic-medicine-kb/releases/latest)، وعدد تنزيلات الإصدارات يظهر حياً في شارة `release downloads` أعلى الصفحة.
- **نطاق الملفات:** النص التراثي للمؤلف (ص 11–598) فقط. لا تشمل مقدمات الطبعة (1–10)، ولا الفهرس (599–617)، ولا حواشي المحقق التحريرية، ولا صور المسح. **النسخة المصورة الأصلية (PDF)** مرفقة كأصل بإصدار GitHub Releases (كمرجع للمصدر) ولا يغطيها ترخيص CC BY 4.0 للبيانات؛ حقوق الطبعة ومقدماتها وفهرسها وحواشيها وصور مسحها لجهة الطبعة.

## <img src="docs/assets/icons/terminal.svg" width="22" height="22" alt=""> بدء سريع

```bash
git clone https://github.com/rn0x/prophetic-medicine-kb.git
cd prophetic-medicine-kb
pip install -e ".[core,exports]"

# بحث عربي مطبّع (يتجاهل التشكيل والهمزات والتاء المربوطة)
python -m pmkb search "الحبة السوداء"

# أمثلة جاهزة
python examples/python/query.py black_seed
node examples/node/query.mjs honey          # Node.js >= 22.5 (node:sqlite)

# الموقع الثابت محلياً
python -m http.server 8000                  # http://localhost:8000/site/
```

### SQL — بحث FTS5 + التحقق العلمي

```sql
-- 1) بحث عربي مطبّع عبر FTS5
SELECT kind, title, substr(body, 1, 160) AS snippet
FROM search_docs
WHERE doc_id IN (
  SELECT rowid FROM search_fts
  WHERE search_fts MATCH '"الحبه"* AND "السودا"*'
)
LIMIT 5;

-- 2) العناصر الأكثر ذكراً مع حالة التحقق الخارجي
SELECT e.name_ar, e.scientific_name, e.mentions, t.accepted_name, t.family
FROM entities e
LEFT JOIN taxonomy_verifications t USING (entity_id)
ORDER BY e.mentions DESC
LIMIT 8;
```

### Python

```python
import sqlite3

con = sqlite3.connect("data/exports/public/pmkb_public.sqlite")
con.row_factory = sqlite3.Row

rows = con.execute("""
    SELECT e.name_ar, e.scientific_name, e.mentions, t.verification_status, t.accepted_name
    FROM entities e
    LEFT JOIN taxonomy_verifications t USING (entity_id)
    ORDER BY e.mentions DESC
    LIMIT 8
""").fetchall()
for r in rows:
    print(f"{r['name_ar']} — {r['scientific_name']} -> {r['accepted_name']} ({r['verification_status']})")

card = con.execute("SELECT card_id, summary_ar FROM knowledge_cards WHERE entity_id = ?", ("black_seed",)).fetchone()
print(card["card_id"], card["summary_ar"][:160])
```

### Node.js

```js
// Node.js >= 22.5 (node:sqlite) — أو better-sqlite3
import { DatabaseSync } from "node:sqlite";

const db = new DatabaseSync("data/exports/public/pmkb_public.sqlite", { readOnly: true });
const plants = db.prepare(`
  SELECT e.name_ar, e.scientific_name, e.mentions, t.accepted_name, t.family
  FROM entities e LEFT JOIN taxonomy_verifications t USING (entity_id)
  WHERE e.entity_type = 'plant' ORDER BY e.mentions DESC LIMIT 8
`).all();
console.table(plants);
```

### Android (Kotlin) — مقتطف

```kotlin
// انسخ pmkb_public.sqlite إلى app/src/main/assets/ ثم افتحه للقراءة فقط
val dbFile = getDatabasePath("pmkb_public.sqlite")
if (!dbFile.exists()) {
    assets.open("pmkb_public.sqlite").use { input ->
        dbFile.parentFile?.mkdirs()
        dbFile.outputStream().use { output -> input.copyTo(output) }
    }
}
val db = SQLiteDatabase.openDatabase(dbFile.path, null, SQLiteDatabase.OPEN_READONLY)
db.rawQuery("SELECT name_ar, scientific_name, mentions FROM entities ORDER BY mentions DESC LIMIT 5", null).use { c ->
    while (c.moveToNext()) Log.d("PMKB", "${c.getString(0)} — ${c.getString(1)}")
}
db.close()
```

المزيد: [examples/README.md](examples/README.md) · [docs/integration.md](docs/integration.md) · [docs/data-model.md](docs/data-model.md).

## <img src="docs/assets/icons/network.svg" width="22" height="22" alt=""> الموقع الثابت والـSEO

الموقع في `site/` **ثابت بالكامل** (HTML/CSS/JS/صور/خطوط محلية — بلا CDN) ويعمل من `file://` أو أي استضافة ثابتة أو GitHub Pages:

- **روابط دائمة لكل معلومة:** صفحة لكل عنصر (226)، بطاقة (226)، حديث (337)، مرجع قرآني (132)، فصل (18)، صيغة (4)، ومقطع (636)؛ والادعاءات وملاحظات السلامة بمعرّفات مرساة دائمة.
- **SEO قوي:** `title` و`description` فريدان لكل صفحة، `canonical`، Open Graph، Twitter Card، وJSON-LD (`WebSite` + `SearchAction`، `Dataset`، `DefinedTerm`، `CreativeWork`/`Quotation`/`Chapter`، `BreadcrumbList`)، و`sitemap.xml` (كل الصفحات) و`robots.txt` و`manifest.webmanifest` و`llms.txt` و`404.html`.
- **بحث فوري عربي** يتجاهل التشكيل والهمزات والتاء المربوطة والألف المقصورة، في صفحة [search](site/search/index.html)، مع روابط قابلة للمشاركة (`?q=...&kind=...`).
- **تجربة:** وضع نهاري/ليلي، تصميم RTL متجاوب، أيقونات SVG خطية متسقة (بلا أي إيموجي)، شبكة ترابط تفاعلية على Canvas، وفلاتر فورية للفهارس.
- **بناء الموقع:** `python scripts/build_brand.py && python scripts/build_site.py` — يقرأ `data/exports/public/` فقط ولا يلمس البيانات المحلية.
- **GitHub Pages على النطاق المخصص:** `.github/workflows/pages.yml` ينشر `site/` تلقائياً على `tibb-nabawi.i8x.net`، وملف `CNAME` يُولَّد داخل `site/` من `base_url`. إعداد DNS المطلوب: سجل `CNAME` للاسم `tibb-nabawi` يشير إلى `rn0x.github.io` (وضع DNS only إن كان النطاق على Cloudflare)، ثم `Enforce HTTPS`. العنوان: <https://tibb-nabawi.i8x.net/>.
- الدليل الكامل: [docs/site.md](docs/site.md).

## <img src="docs/assets/icons/spark.svg" width="22" height="22" alt=""> المنهجية والتحقق والمراجعة

<p align="center">
  <img src="docs/assets/verification.png" alt="ملخص التحقق والمراجعة" width="100%">
</p>

- **مراجعة OCR (2026-12-24):** فُحصت السجلات كلها (617 صفحة) وعُوينت بصرياً صفحات المراجعة. أُعيد OCR للصفحات **282 و333 و540** بمعالجة مسبقة (تدرّج رمادي + موازنة تباين + قناع للوحة الزخرفية في ص282) فاستُعيد متنها الكامل. قُبلت **6 صفحات «لا نص»**: ص40 (لوحة فوتوغرافية)، ص238 و406 (شبح باهت غير مقروء — رُفض نصهما الهلوسي)، وص614–616 (بيضاء/باهتة). التصحيحات على الطبقة المنظّمة فقط: [data/review/text_corrections.json](data/review/text_corrections.json).
- **فصل حواشي المحقق:** 382 صفحة و101,382 حرفاً من الحواشي التحريرية فُصلت عن متن المؤلف وتُحفظ محلياً في `data/processed/footnotes_local.jsonl`؛ **لا** تدخل المقاطع العامة (636) ولا التصدير العام ولا الموقع. تلميحات التخريج المحلية (620) غير منشورة ولا تُدمج في حقول أحكام الأحاديث.
- **ضبط النطاق:** إحصاءات العناصر والبطاقات ومجموعة التدريب محسوبة من الصفحات 11–598 فقط؛ لا أرقام صفحات خارج النطاق، وعدادات العناصر تطابق إشاراتها العامة.
- **التحقق الخارجي من الأسماء العلمية:** 98/98 اسماً لاتينياً/كيميائياً عبر GBIF + iNaturalist + PubChem. **تنبيه:** هذا يثبت صحة الاسم اللاتيني/الكيميائي، ولا يثبت أن الاسم العربي التاريخي في الكتاب يعادل النوع نفسه (التعيين العربي تقدير المشروع).
- **الأحاديث:** 337 نصاً مستخرجاً بلا تخريج خارجي متحقق وبلا أحكام؛ حقول `grade*` فارغة عمداً.
- **الوصفات:** 4 صيغ رقى مكتوبة وردت في عناوين الأقسام فقط (شُدّد الكاشف فاستُبعدت إيجابيات كاذبة من الحواشي).
- **الصور:** 240 صورة حرة (CC0/PD/CC BY/CC BY-SA فقط) بتراخيص موثقة؛ توضيحية مرشحة لا تحققاً تصنيفياً.
- التفاصيل الكاملة: [docs/verification-report.md](docs/verification-report.md) · [docs/coverage-report.md](docs/coverage-report.md) · [docs/taxonomy-verification.md](docs/taxonomy-verification.md) · [docs/review-guide.md](docs/review-guide.md).

## <img src="docs/assets/icons/layers.svg" width="22" height="22" alt=""> ما يميز المشروع

<p align="center">
  <img src="docs/assets/features.png" alt="مزايا المشروع" width="100%">
</p>

- **ثلاث طبقات لا تُخلط:** نص خام (OCR) ← نص منظّم (متن المؤلف فقط) ← معرفة مختصرة استخراجية، مع حقل بحث مطبّع منفصل.
- **لا اختراع ولا أحكام:** لا تخريج ولا أحكام صحة/ضعف ولا جرعات حديثة؛ حالة الدليل الحديث `not_reviewed` افتراضاً؛ التنبيهات الحديثة (4) من إعداد المشروع ومنفصلة تماماً.
- **توثيق كل شيء:** كل بطاقة وادعاء وحديث وآية ومقطع مرتبط بالصفحة والمقطع المصدر؛ كل صورة بمؤلفها وترخيصها ورابط مصدرها؛ كل رقم في README مولّد من البيانات.
- **مفتوح وقابل للتوسعة:** المعجم والكيانات والتصنيفات في `config/`، والكود منظم بمراحل CLI (`python -m pmkb`)، و9 وكلاء و20 مهارة OpenCode في `.opencode/`.

## <img src="docs/assets/icons/shield.svg" width="22" height="22" alt=""> التراخيص والحقوق

| المكوّن | الترخيص | الملف |
|---|---|---|
| **الكود** (src, scripts, tests, site JS/CSS) | **MIT** — استخدام تجاري وتعديل وتوزيع مع حفظ الإشعار | [LICENSE](LICENSE) |
| **النص التراثي** لمتن المؤلف (ص 11–598) | **الملك العام (Public Domain)** — المؤلف توفي 751هـ/1350م | [LICENSE-DATA](LICENSE-DATA) |
| **البيانات المنظمة** (عناصر، بطاقات، ادعاءات، علاقات، تحقق، RAG، تدريب) | **CC BY 4.0** — استخدام تجاري وتعديل وتوزيع مع النسب | [LICENSE-DATA](LICENSE-DATA) |
| **الصور الخارجية** | **CC0 / Public Domain / CC BY / CC BY-SA** لكل ملف على حدة مع النسب | [ATTRIBUTION.md](ATTRIBUTION.md) |
| **الخطوط** (Amiri · IBM Plex Sans Arabic · Noto Naskh Arabic لأيقونات التحية) | **SIL OFL 1.1** | [LICENSE-NOTICE.md](site/assets/fonts/LICENSE-NOTICE.md) |
| **مواد الطبعة** (مقدمات 1–10، فهرس 599–617، حواشي المحقق، صور المسح) | غير محسومة الحقوق — **غير منشورة ضمن البيانات/الموقع**؛ ملف PDF الأصلي مرفق بملف الإصدار كمرجع للمصدر فقط | [data/release_policy.json](data/release_policy.json) |

**النسب المقترح للبيانات:** «موسوعة الطب النبوي — Prophetic-Medicine-KB contributors (2026)، الإصدار 0.3.0، https://github.com/rn0x/prophetic-medicine-kb، رخصة البيانات CC BY 4.0. المصدر: الطب النبوي لابن قيم الجوزية (الملك العام).»

## <img src="docs/assets/icons/alert.svg" width="22" height="22" alt=""> حدود يجب معرفتها

- المشروع **بحثي تراثي/تعليمي** وليس استشارة طبية ولا تشخيصاً ولا علاجاً ولا فتوى ولا تخريجاً شرعياً معتمداً.
- **المراجعة آلية مساعدة** (وكيل OpenCode) وليست قراءة بشرية خبيرة كاملة؛ الاستخراج والتصنيف والبطاقات والعلاقات والوصفات تحتاج مراجعة متخصصين قبل أي استخدام أكاديمي أو تجاري حرج.
- **لا يوجد تخريج خارجي متحقق لأي حديث**، وحالة الدليل الحديث `not_reviewed` لجميع الادعاءات.
- **التحقق العلمي** يخص الاسم اللاتيني/الكيميائي، لا التعيين التاريخي للاسم العربي.
- **الصور** توضيحية مرشحة وليست تحققاً تصنيفياً؛ 22 صورة إضافية في الأرشيف الكامل تخص عناصر معجمية بلا إشارة نصية مطابقة أو غير واردة في المتن.

## <img src="docs/assets/icons/file.svg" width="22" height="22" alt=""> التوثيق

| الملف | المحتوى |
|---|---|
| [README_EN.md](README_EN.md) | الدليل المختصر بالإنجليزية |
| [docs/verification-report.md](docs/verification-report.md) | تقرير التحقق والمراجعة (OCR، الحواشي، النطاق، الصور، SEO) |
| [docs/coverage-report.md](docs/coverage-report.md) | تقرير التغطية والجودة المولّد من القاعدة |
| [docs/taxonomy-verification.md](docs/taxonomy-verification.md) | تفاصيل التحقق الخارجي من 98 اسماً علمياً/كيميائياً |
| [docs/data-model.md](docs/data-model.md) | نموذج البيانات والجداول وأمثلة SQL |
| [docs/integration.md](docs/integration.md) | التكامل: Python · Node · Android · RAG · أمثلة |
| [docs/architecture.md](docs/architecture.md) | المعمارية ومراحل خط المعالجة |
| [docs/site.md](docs/site.md) | الموقع الثابت: البناء والنشر وSEO |
| [docs/citations/provenance.md](docs/citations/provenance.md) · [docs/citations/medical-safety.md](docs/citations/medical-safety.md) · [docs/citations/takhrij-workflow.md](docs/citations/takhrij-workflow.md) | الإحالة والسلامة الطبية ومنهج التخريج |
| [docs/ocr-evaluation.md](docs/ocr-evaluation.md) · [docs/extraction.md](docs/extraction.md) | تقييم محركات OCR ومراحل الاستخراج |
| [docs/review-guide.md](docs/review-guide.md) | دليل المراجعة البشرية وأولوياتها |
| [CHANGELOG.md](CHANGELOG.md) · [docs/release-notes-v0.3.0.md](docs/release-notes-v0.3.0.md) | سجل التغييرات وملاحظات الإصدار |
| [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | المساهمة والأمان والسلوك |
| [CITATION.cff](CITATION.cff) · [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | الاستشهاد وإشعارات الأطراف الثالثة |

## <img src="docs/assets/icons/quote.svg" width="22" height="22" alt=""> الاستشهاد

```bibtex
@dataset{prophetic_medicine_kb_2026,
  title   = {Prophetic-Medicine-Knowledge-Base: Open-source digital knowledge base of Ibn Qayyim al-Jawziyya's Al-Tibb al-Nabawi},
  author  = {{Prophetic-Medicine-KB contributors}},
  year    = {2026},
  version = {0.3.0},
  url     = {https://github.com/rn0x/prophetic-medicine-kb},
  license = {CC-BY-4.0}
}
```

<p align="center"><sub>موسوعة الطب النبوي · الإصدار 0.3.0 · الكود MIT · البيانات المنظمة CC BY 4.0 · النص التراثي في الملك العام · الصور بحسب كل ملف</sub></p>
