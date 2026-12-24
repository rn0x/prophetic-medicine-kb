# موسوعة الطب النبوي الرقمية · Prophetic-Medicine-Knowledge-Base

> قاعدة بيانات معرفية عربية مفتوحة المصدر لكتاب **«الطب النبوي» لابن قيم الجوزية** — من PDF مصوّر (617 صفحة) إلى SQLite وبطاقات معرفية وبيانات RAG وتدريب، بجودة OCR عربية عالية وتوثيق مصدري كامل، مع **تحقق خارجي من الأسماء العلمية** و**240 صورة حرة الترخيص** و**صفحة عرض تفاعلية**.

| | |
|---|---|
| 🖥️ **صفحة العرض التفاعلية** | [site/index.html](site/index.html) · [دليل الصفحة](site/README.md) |
| 📖 **الدليل الكامل (عربي)** | [README_AR.md](README_AR.md) |
| 📘 **Full guide (English)** | [README_EN.md](README_EN.md) |
| 📊 **تقرير التغطية والجودة (مولَّد آلياً)** | [docs/coverage-report.md](docs/coverage-report.md) |
| 🔬 **تقرير التحقق العلمي والإثراء** | [docs/taxonomy-verification.md](docs/taxonomy-verification.md) · [docs/enrichment-report.md](docs/enrichment-report.md) |
| 🏗️ المعمارية · 🗃️ نموذج البيانات | [docs/architecture.md](docs/architecture.md) · [docs/data-model/README.md](docs/data-model/README.md) |
| 🔍 الاستخراج وOCR · ✍️ الإحالة والتخريج والسلامة | [docs/extraction/README.md](docs/extraction/README.md) · [docs/citations/provenance.md](docs/citations/provenance.md) |
| 🔌 التكامل (Python · Node · Android · RAG) | [docs/integration/README.md](docs/integration/README.md) |
| 🤝 المساهمة · الأمان · السلوك | [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) |
| ⚖️ التراخيص والنسب | [LICENSE-DATA](LICENSE-DATA) · [ATTRIBUTION.md](ATTRIBUTION.md) · [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) · [data/release_policy.json](data/release_policy.json) |
| 📝 **سجل التغييرات · ملاحظات الإصدار** | [CHANGELOG.md](CHANGELOG.md) · [docs/release-notes-v0.2.0.md](docs/release-notes-v0.2.0.md) |

## أهم الأرقام (v0.2.0)
- **617 صفحة** مصوّرة → OCR محلي بـ **Nuqta-Arabic-OCR 0.8B** (100% من الصفحات؛ 613 بنص؛ 4 صفحات فارغة رُوجعت وقُبلت «لا نص»).
- **20 فصلاً · 290 قسماً · 699 مقطعاً** · **237 عنصراً** ظهر في النص (من معجم 259) · **237 بطاقة معرفية** اقتباسية.
- **5,485 جملة مصنفة** · **383 حديثاً منقولاً نصياً (0 تخريج خارجي متحقق)** · **136 مرجعاً قرآنياً** · **16 وصفة/رقية مرشحة**.
- **98 / 98 اسماً علمياً/كيميائياً متحققاً خارجياً** (GBIF + iNaturalist + PubChem؛ 88 في النطاق العام) — التحقق للاسم اللاتيني لا لتعيين الاسم العربي التاريخي.
- **240 صورة توضيحية حرة الترخيص** (225 ويكيميديا كومنز · 12 iNaturalist · 3 Openverse؛ 223 في التصدير العام) + **618 تلميحاً محلياً** من حواشي المحقق غير منشورة.
- **25 / 25** فحص قبول ناجح · **37** اختبار pytest — التفاصيل في [docs/coverage-report.md](docs/coverage-report.md).

## تشغيل سريع
```bash
pip install -e ".[core,exports]"
python -m pmkb search "الحبة السوداء"
python examples/python/query.py black_seed
node examples/node/query.mjs honey

# صفحة العرض التفاعلية
python -m http.server 8000      # http://localhost:8000/site/  (أو افتح site/index.html مباشرة)
```

## تنبيه
مشروع بحثي تراثي/تعليمي، **ليس** استشارة طبية ولا تخريجاً شرعياً معتمداً؛ كل الاستخراج آلي ويحتاج مراجعة بشرية. راجع [docs/citations/medical-safety.md](docs/citations/medical-safety.md) و[docs/release-notes-v0.2.0.md](docs/release-notes-v0.2.0.md).
