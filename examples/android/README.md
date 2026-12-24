# Android Integration Example

1. Build or copy the public database: `python -m pmkb export --public-only` → copy `data/exports/public/pmkb_public.sqlite` into `app/src/main/assets/pmkb.sqlite` (or prepare an Android-optimised `pmkb.db` via `sqlite3 pmkb_public.sqlite "VACUUM INTO 'pmkb.db'"`).
2. The knowledge base is small enough for offline use; add `aaptOptions { noCompress("sqlite", "db") }` if you prefer raw asset access.
3. See `EntityRepository.kt` for:
   - copying the DB from assets on first launch,
   - reading an entity + card summary,
   - listing author-attributed claims with page numbers,
   - Arabic-normalised FTS5 search.

Licensing: the database content follows `LICENSE-DATA` / `data/release_policy.json` (public-domain author text, edition front matter excluded, external images per-file license).
