# موسوعة الطب النبوي الرقمية · Prophetic-Medicine-Knowledge-Base

> قاعدة بيانات معرفية عربية مفتوحة المصدر لكتاب **«الطب النبوي» لابن قيم الجوزية** — من PDF مصوّر (617 صفحة) إلى SQLite وبطاقات معرفية وبيانات RAG وتدريب، بجودة OCR عربية عالية وتوثيق مصدري كامل.

| | |
|---|---|
| 📖 **الدليل الكامل (عربي)** | [README_AR.md](README_AR.md) |
| 📘 **Full guide (English)** | [README_EN.md](README_EN.md) |
| 📊 **تقرير التغطية والجودة (مولَّد آلياً)** | [docs/coverage-report.md](docs/coverage-report.md) |
| 🏗️ المعمارية · 🗃️ نموذج البيانات | [docs/architecture.md](docs/architecture.md) · [docs/data-model/README.md](docs/data-model/README.md) |
| 🔍 الاستخراج وOCR · ✍️ الإحالة والتخريج والسلامة | [docs/extraction/README.md](docs/extraction/README.md) · [docs/citations/provenance.md](docs/citations/provenance.md) |
| 🔌 التكامل (Python · Node · Android · RAG) | [docs/integration/README.md](docs/integration/README.md) |
| 🤝 المساهمة · الأمان · السلوك | [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) |
| ⚖️ التراخيص والنسب | [LICENSE-DATA](LICENSE-DATA) · [ATTRIBUTION.md](ATTRIBUTION.md) · [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) · [data/release_policy.json](data/release_policy.json) |

## أهم الأرقام
- **617 صفحة** مصوّرة → OCR محلي بـ **Nuqta-Arabic-OCR 0.8B** (100% من الصفحات).
- **20 فصلاً · 290 قسماً · 699 مقطعاً** · **237 عنصراً** ظهر في النص · **237 بطاقة معرفية** اقتباسية.
- **5485 جملة مصنفة** · **383 حديثاً منقولاً نصياً (0 تخريج خارجي متحقق)** · **136 مرجعاً قرآنياً** · **7 صور خارجية مرخصة**.
- **20 / 21** فحص جودة ناجح — التفاصيل في [docs/coverage-report.md](docs/coverage-report.md).

## تشغيل سريع
```bash
pip install -e ".[core,exports]"
python -m pmkb search "الحبة السوداء"
python examples/python/query.py black_seed
node examples/node/query.mjs honey
```

## تنبيه
مشروع بحثي تراثي/تعليمي، **ليس** استشارة طبية ولا تخريجاً شرعياً معتمداً؛ كل الاستخراج آلي ويحتاج مراجعة بشرية. راجع [docs/citations/medical-safety.md](docs/citations/medical-safety.md).
