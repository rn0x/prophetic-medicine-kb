# التكامل والاستخدام (Integration)

## 0) تشغيل سريع من الصفر
```bash
git clone <repo> && cd prophetic-medicine-kb
pip install -e ".[core,exports]"
python -m pmkb validate        # على البيانات المضمنة/المبنية
# لإعادة البناء الكامل من PDF (يتطلب tools/README.md):
python -m pmkb inspect && python -m pmkb ocr --workers 4 && python -m pmkb run-all
# صفحة عرض جاهزة (RTL، بلا CDN) من التصدير العام:
python -m http.server 8000     # http://localhost:8000/site/  (أو افتح site/index.html)
```
> ملاحظة: `data/exports/public/` (ومنها `pmkb_public.sqlite`)، `data/exports/rag/`، `data/exports/training/`، `site/`، و`data/images/external/` مخرجات جاهزة للاستخدام دون الحاجة إلى PDF أو OCR. أما `data/knowledge/` و`data/processed/` و`data/database/` فعمل محلي (غير متعقب) لإعادة توليد التصدير العام.

## 1) SQLite مباشرة
```sql
SELECT entity_id, name_ar, mentions FROM entities ORDER BY mentions DESC LIMIT 10;
SELECT passage_id, page_number, substr(text,1,120) FROM passages WHERE passage_id='psg-00001';

-- التحقق الخارجي من الاسم العلمي (GBIF / iNaturalist / PubChem)
SELECT e.name_ar, e.scientific_name_status, t.verification_status, t.accepted_name, t.family
FROM entities e JOIN taxonomy_verifications t USING (entity_id)
WHERE e.scientific_name IS NOT NULL ORDER BY e.mentions DESC LIMIT 10;

-- بحث عربي مطبّع عبر FTS5
SELECT kind, title, substr(body, 1, 140) AS snippet
FROM search_docs
WHERE doc_id IN (SELECT rowid FROM search_fts WHERE search_fts MATCH '"الحبه"* AND "السودا"*')
LIMIT 5;
```
> ملاحظة v0.2.0: جدول `takhrij_hints` (تلميحات حواشي المحقق) **محلي فقط** وفارغ في `data/exports/public/pmkb_public.sqlite`؛ لا تعتمد عليه في التطبيقات العامة.

## 2) Python
```python
import sqlite3
con = sqlite3.connect("data/database/pmkb.sqlite"); con.row_factory = sqlite3.Row
row = con.execute("SELECT * FROM knowledge_cards WHERE entity_id='black_seed'").fetchone()
print(row["title"], row["summary_ar"])
pages = [r["page_number"] for r in con.execute(
    "SELECT DISTINCT page_number FROM entity_mentions WHERE entity_id='black_seed' ORDER BY 1")]
print(pages)
```
مثال كامل: `examples/python/query.py` — ويشمل البحث عبر `pmkb.search` واسترجاع RAG بسيط عبر `examples/python/build_rag.py`.

## 3) JavaScript / Node.js (Node ≥ 22.5، بدون تبعيات)
```js
import { DatabaseSync } from "node:sqlite";
const db = new DatabaseSync("data/database/pmkb.sqlite");
const rows = db.prepare(
  "SELECT title, summary_ar, pages FROM knowledge_cards WHERE entity_id = ?"
).all("black_seed");
console.log(rows);
```
مثال كامل: `examples/node/query.mjs`.

## 4) Android (Kotlin)
انسخ قاعدة البيانات العامة إلى `app/src/main/assets/pmkb.sqlite` واستخدم `SQLiteDatabase.openDatabase(File(context.getDatabasePath("pmkb.sqlite").path), null, OPEN_READONLY)` بعد نسخها من الأصول عند أول تشغيل (أو استخدم Room مع ملف مُهيأ `android_asset`). أمثلة الاستعلام في `examples/android/EntityRepository.kt`.

## 5) بيانات JSON/JSONL دون SQLite
- `data/exports/public/json/entities.json` + `cards.json`, `claims.jsonl`, `passages.jsonl`, `hadiths.jsonl`.
- لفهرسة سريعة في المتصفح/ES: حمّل JSONL سطراً سطراً أو استخدم `json/*.json`.
- التصدير الكامل المحلي: `data/exports/all/` (يشمل صفحات الطبعة المحمية — لا يُنشر).

## 6) RAG
- `data/exports/rag/corpus_public.jsonl` — كل سطر مقطع مع `chunk_id`, `page_number`, `section_title`, `entities`, `source_ref`.
- متجهات اختيارية محلية: `pip install sentence-transformers && python scripts/build_embeddings.py`.
- أمثلة استرجاع كلمات مفتاحية: `examples/python/build_rag.py`.

## 7) REST API اختياري (غير مطلوب)
طبقة مستقلة مقترحة: FastAPI/Express فوق SQLite. لا تعتمد البيانات عليها. نقاط مقترحة:
`GET /entities/{id}`, `GET /search?q=...`, `GET /cards?category=...`, `GET /passages/{id}`.

## 8) الذكاء الاصطناعي والتدريب
- `data/exports/training/` — أزواج سؤال/جواب اقتباسية مع مصدر (`DATASET_CARD.md`).
- المشروع لا يدّعي تدريب نموذج لغوي؛ التدريب خطوة لاحقة اختيارية.

## 9) صفحة العرض التفاعلية (`site/`)
- `site/index.html` + `site/assets/{style.css,app.js,data.js}` — تطبيق صفحة واحدة عربي RTL بلا أي CDN، يعمل من `file://` أو أي خادم ساكن.
- يعرض: 231 عنصراً (صور + تحقق علمي + مقاطع + علاقات + سلامة)، 226 بطاقة، الفصول، 383 حديثاً، 133 مرجعاً قرآنياً، 5,404 ادعاءات، 436 ملاحظة سلامة، 16 وصفة/رقية، شبكة معرفة Canvas، أمثلة SQL/Python/Node/CLI، وروابط تنزيل.
- اختصارات: `Ctrl+K` للبحث الشامل، `Esc` للإغلاق، `#entity=black_seed` لرابط مباشر، `?theme=light|dark` لفرض الوضع.
- أعد توليده بعد أي تغيير في البيانات: `python -m pmkb build-db ... && export ... && python scripts/build_site.py`. التفاصيل في `site/README.md`.

## 10) أمثلة إضافية
- Android: `examples/android/README.md`
- Node: `examples/node/README.md`
- Python: `examples/python/README.md`
- صفحة العرض: `site/README.md`
