# أمثلة الاستخدام (Examples)

أمثلة جاهزة للاستعلام من القاعدة العامة `data/exports/public/pmkb_public.sqlite` بلغات متعددة.

| اللغة | المجلد | الملف |
|---|---|---|
| Python | `python/` | `query.py` (استعلام العناصر والتحقق العلمي)، `build_rag.py` |
| Node.js (>= 22.5) | `node/` | `query.mjs` (node:sqlite المدمج) |
| Android (Kotlin) | `android/` | `EntityRepository.kt` |

التشغيل من جذر المستودع:

```bash
python examples/python/query.py black_seed
node examples/node/query.mjs honey
```

> الأمثلة تقرأ القاعدة العامة إن وُجدت، وإلا تعود إلى `data/exports/public/pmkb_public.sqlite`. راجع `docs/integration.md` و`docs/data-model.md`.

---

## Python

# أمثلة Python

```bash
python examples/python/query.py black_seed     # بطاقة العنصر + ادعاءاته + صوره
python examples/python/query.py honey
python examples/python/build_rag.py "الحبة السوداء"   # استرجاع كلمات مفتاحية من مجموعة RAG العامة
```
تعتمد على `data/database/pmkb.sqlite` (أو `data/exports/public/pmkb_public.sqlite`) و`data/exports/rag/corpus_public.jsonl`.

## Node.js

# Node.js Example

Requires Node.js ≥ 22.5 (uses the built-in `node:sqlite`; no npm dependencies).

```bash
node examples/node/query.mjs black_seed
```
Reads `data/database/pmkb.sqlite`, falling back to `data/exports/public/pmkb_public.sqlite`.

## Android (Kotlin)

# Android Integration Example

1. Build or copy the public database: `python -m pmkb export --public-only` → copy `data/exports/public/pmkb_public.sqlite` into `app/src/main/assets/pmkb.sqlite` (or prepare an Android-optimised `pmkb.db` via `sqlite3 pmkb_public.sqlite "VACUUM INTO 'pmkb.db'"`).
2. The knowledge base is small enough for offline use; add `aaptOptions { noCompress("sqlite", "db") }` if you prefer raw asset access.
3. See `EntityRepository.kt` for:
   - copying the DB from assets on first launch,
   - reading an entity + card summary,
   - listing author-attributed claims with page numbers,
   - Arabic-normalised FTS5 search.

Licensing: the database content follows `LICENSE-DATA` / `data/release_policy.json` (public-domain author text, edition front matter excluded, external images per-file license).
