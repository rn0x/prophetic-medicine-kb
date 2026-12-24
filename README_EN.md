# Prophetic-Medicine-Knowledge-Base

An open-source Arabic knowledge base built from Ibn Qayyim al-Jawziyya's **Al-Tibb al-Nabawi (Prophetic Medicine, d. 751 AH / 1350 CE)**. The source is a 617-page image-only scanned PDF; every page was processed locally with a state-of-the-art Arabic OCR model (Nuqta-Arabic-OCR 0.8B via llama.cpp), then structured, indexed, classified, verified and exported into a portable SQLite database, JSON/JSONL/CSV/Parquet datasets, a RAG corpus and a grounded QA dataset.

[العربية](README_AR.md) · [Interactive showcase](site/README.md) · [Documentation (Arabic)](docs/) · [Coverage report](docs/coverage-report.md) · [Enrichment & verification report](docs/enrichment-report.md) · [Contributing](CONTRIBUTING.md)

> ⚠️ **Disclaimer:** Research/educational heritage project only. It is **not** medical advice and **not** an authoritative hadith grading. All extraction is machine-generated and unreviewed by humans.

## What is inside (v0.2.0)
| Deliverable | Path | Notes |
|---|---|---|
| SQLite database | `data/database/pmkb.sqlite` (local) · `data/exports/public/pmkb_public.sqlite` | 35 data tables + `meta`, Arabic FTS5 search, taxonomy verification table |
| Text layers | raw OCR `data/raw/ocr/` (local) → `data/processed/` → `data/knowledge/` | raw → structured → extractive cards; public export = pages 11–598 only |
| Knowledge cards | `data/exports/public/json/knowledge_cards.json` | 237 cards (public: 232) |
| Entities / claims | `data/exports/public/jsonl/` | 237 entities matched in text (lexicon 259), 5,485 claims, 5,944 relations |
| Hadiths / Quran | `data/exports/public/jsonl/hadiths.jsonl`, `quran_references.jsonl` | 383 hadith texts (no external takhrij yet), 136 Quran references |
| Scientific-name verification | `data/exports/public/jsonl/taxonomy_verifications.jsonl` · `docs/taxonomy-verification.md` | **98 / 98** Latin/chemical names verified via GBIF + iNaturalist + PubChem (88 in the public scope) |
| Images | `data/images/external/` · `ATTRIBUTION.md` | **240 freely licensed illustrations** (225 Wikimedia Commons · 12 iNaturalist research-grade · 3 Openverse) — 223 linked to public entities; 61 edition images kept local (unpublished) |
| Edition footnote hints | `data/knowledge/takhrij_hints_local.jsonl` (local only) | 618 hints (236 linked to a hadith, 315 carrying an editor grading/quote) — **never exported**, never merged into `grade*` |
| Interactive showcase | `site/index.html` | RTL SPA: instant Arabic search (Ctrl+K), entities, cards, chapters, hadiths, Quran, claims, safety, recipes, knowledge graph, code samples, downloads — no CDN |
| RAG corpus | `data/exports/rag/corpus_public.jsonl` | 625 public chunks with page/section/entities |
| Training QA | `data/exports/training/` | 1,527 deterministic extractive items with provenance; no synthetic data |
| Agents & skills | `.opencode/agents/` (9) · `.opencode/skills/` (20) | reusable for other books |

## Real coverage numbers (generated from the database, see `docs/coverage-report.md`)
| Metric | Value |
|---|---|
| PDF pages (all image-only, no text layer) | 617 |
| Pages with OCR text | 613 |
| Pages with empty OCR (reviewed & accepted as "no text" in `data/review/ocr_reviewed.json`) | 4: p. 40 full-page photo plate + pp. 614–616 blank/faint index pages (faint p. 238 with ~50 unreliable chars stays flagged) |
| Pages flagged for human review | 51 |
| Chapters / sections (embedded TOC) | 20 / 290 |
| Passages (public) | 699 (672) |
| Entities matched in text (lexicon 259) | 237 |
| Plants · foods · diseases/symptoms · methods | 40 · 47 · 46 · 17 |
| Scientific names (matched entities) | 88: commonly_identified 71 · genus_level 15 · uncertain 2 |
| External verification of names (full lexicon) | **98 / 98**: 70 accepted · 15 genus · 3 synonym · 2 name in use (GBIF DOUBTFUL caveat) · 3 multi-candidate · 5 chemical identity |
| Claims by type | author_statement 3767 · quoted_other 1243 · hadith 337 · quran_verse 111 · transmitted_experience 15 · author_inference 12 |
| Hadiths extracted / verified externally | 383 / **0** |
| Edition footnote takhrij hints (local only, unpublished) | 618 · 236 linked to hadiths · 315 with an editor grading/quote |
| Quran references (with surah & ayah) | 136 / 119 |
| Recipes & formulas (candidates) | 16 |
| Publishable external images (public scope) | 240 (223) |
| Validation checks passed | **25 / 25** |
| pytest tests | 37 |

## Quick start
```bash
git clone <repo-url> && cd prophetic-medicine-kb
pip install -e ".[core,exports]"

python -m pmkb search "الحبة السوداء"     # Arabic search (spelling variants work: "الحبه السوداء")
python examples/python/query.py black_seed
node examples/node/query.mjs honey          # Node >= 22.5, built-in node:sqlite

# Interactive showcase (works from file:// too: open site/index.html)
python -m http.server 8000                  # http://localhost:8000/site/
```
Full rebuild from the scanned PDF (optional; requires local OCR tools — see `tools/README.md`):
```bash
python -m pmkb inspect
python -m pmkb ocr --workers 4
python -m pmkb run-all       # quality → structure → extract → knowledge → images → db → export → rag → training → validate
# enrichment & verification (v0.2.0)
python scripts/verify_taxonomy.py
python scripts/enrich_images.py
python scripts/extract_takhrij_hints.py
python scripts/build_site.py
python -m pytest -q
```

## OCR decision
Tesseract 5.4 (`ara` best) and PaddleOCR 2.10 (`ar`) were tested on real pages and rejected (heavy diacritic errors / reversed line order). **Nuqta-Arabic-OCR 0.8B** (HuggingFace, Apache-2.0; reported CER 0.117 on KITAB-Bench) running locally through **llama.cpp (CUDA)** produced accurate vocalised Arabic, Quranic verses and hadith quotes. Details: `docs/extraction/ocr-evaluation.md`.

## Data integrity principles
- Three independent layers: raw OCR (never mutated) → structured passages → extractive knowledge cards. Search normalization lives in separate fields.
- Every claim is a verbatim sentence from its source passage with `source_page`, `source_passage_id`, `claim_type`, `attributed_to`, `verification_status`.
- Hadiths are extracted as quoted matn only — **no grades, no external takhrij, no invented narrators**; fields stay `NULL` and `verification_status = not_verified_externally`. Local hints extracted from the edition's editor footnotes (618) live in a separate local-only table marked `edition_restricted` and are never published or merged into `grade*`.
- `modern_evidence_status = not_reviewed` everywhere; modern safety flags come from project curation (`note_source = project_curation`), never attributed to the author.
- **Scientific names:** the Latin/chemical name is verified externally (accepted name, rank, family, GBIF key / PubChem CID) in `taxonomy_verifications`; the historical Arabic-name identification remains a curated project estimate (`commonly_identified` / `genus_level` / `uncertain`). Verification statuses: 98/98 resolved, with caveats documented (e.g. `shabram` Euphorbia spp. identity uncertain; `costus` → Dolomiaea costus; `lentil` → Vicia lens; `almond` → Prunus amygdalus).
- **Images:** 240 licensed candidate illustrations (CC0/PD/CC BY/CC BY-SA only; NC/ND/GFDL-only and local wiki files rejected) with author, license and source page. Identity is illustrative only, not taxonomic verification. Public export and public DB are aligned (237 entities, 232 cards, 223 images, 18 chapters, 284 sections, 88 name verifications, empty public hints table).

## Known limitations (v0.2.0)
1. **No external verified takhrij / hadith grading**; `grade*` fields stay NULL. Edition-footnote hints are local-only research leads, not authoritative gradings.
2. Rule-based claim typing, recipe candidates and co-mention relations are unreviewed and may contain errors; 51 flagged OCR pages still need human review (the 4 empty pages were reviewed and accepted as no-text; faint p. 238 remains flagged).
3. Scientific-name verification proves the Latin/chemical name only — not the historical Arabic-to-species identification; some names are synonyms or carry GBIF backbone caveats.
4. Illustrations are candidate illustrations (some generic/historical); 17 images belong to lexicon-only entries not present in the text (local/all scope only); `ibn_bakhtishu` has no image yet (candidate too small + HTTP 429).
5. Edition front matter (pp. 1–10), index (pp. 599–617), editor footnotes and the full-page photograph (p. 40) have **unresolved rights** and are excluded from public exports.
6. Modern medical evidence has not been reviewed for any claim (`modern_evidence_status = not_reviewed`).

## Licensing
- **Code:** MIT (`LICENSE-CODE`); showcase page JS/CSS is MIT too.
- **Author's text (pp. 11–598) & project metadata:** public domain / CC0 where applicable (`LICENSE-DATA`).
- **Edition-specific matter & editor footnotes:** unresolved rights — local only, not published (`data/release_policy.json`).
- **External images:** per-file CC0/PD/CC BY/CC BY-SA licenses in `ATTRIBUTION.md` and the `images` table.
- **Showcase fonts:** Amiri and IBM Plex Sans Arabic, SIL OFL 1.1 (`site/assets/fonts/LICENSE-NOTICE.md`).
- **Third-party tools and verification sources:** see `THIRD_PARTY_NOTICES.md` (Nuqta Apache-2.0, llama.cpp MIT, PyMuPDF AGPL-3.0 as external dependency, GBIF/iNaturalist/PubChem/Wikimedia per their terms).

## Citation
See `CITATION.cff` (version 0.2.0).
