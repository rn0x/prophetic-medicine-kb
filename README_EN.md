# Prophetic-Medicine-Knowledge-Base

An open-source Arabic knowledge base built from Ibn Qayyim al-Jawziyya's **Al-Tibb al-Nabawi (Prophetic Medicine, d. 751 AH / 1350 CE)**. The source is a 617-page image-only scanned PDF; every page was processed locally with a state-of-the-art Arabic OCR model (Nuqta-Arabic-OCR 0.8B via llama.cpp), then structured, indexed, classified, and exported into a portable SQLite database, JSON/JSONL/CSV/Parquet datasets, a RAG corpus and a grounded QA dataset.

[العربية](README_AR.md) · [Documentation (Arabic)](docs/) · [Coverage report](docs/coverage-report.md) · [Contributing](CONTRIBUTING.md)

> ⚠️ **Disclaimer:** Research/educational heritage project only. It is **not** medical advice and **not** an authoritative hadith grading. All extraction is machine-generated and unreviewed by humans.

## What is inside
| Deliverable | Path | Notes |
|---|---|---|
| SQLite database | `data/database/pmkb.sqlite` (local) · exports in `data/exports/public/` | 33 tables, FTS5 Arabic search |
| Text layers | raw OCR `data/raw/ocr/` (local) → `data/processed/` → `data/knowledge/` | raw → structured → extractive cards |
| Knowledge cards | `data/exports/public/json/knowledge_cards.json` (working copy: `data/knowledge/cards.json`) | 237 cards (public: 232) |
| Entities / claims | `data/exports/public/jsonl/` (working copy: `data/knowledge/`) | 237 entities matched in text, 5485 claims, 5944 relations |
| Hadiths / Quran | `data/exports/public/jsonl/hadiths.jsonl`, `quran_references.jsonl` | 383 hadith texts (takhrij pending), 136 Quran references |
| Images | `data/images/` | 7 externally licensed illustrations + 60 book photos kept local (rights unresolved) |
| RAG corpus | `data/exports/rag/corpus_public.jsonl` | 625 public chunks with page/section/entities |
| Training QA | `data/exports/training/` | 1527 deterministic extractive items with provenance; no synthetic data |
| Agents & skills | `.opencode/agents/` (9) · `.opencode/skills/` (20) | reusable for other books |

## Real coverage numbers (generated from the database, see `docs/coverage-report.md`)
| Metric | Value |
|---|---|
| PDF pages (all image-only, no text layer) | 617 |
| Pages with OCR text | 613 |
| Pages with no extracted text (not failures: one photo plate + blank/faint pages) | 4 pages: photo plate p. 40 + blank/faint pp. 614–616 (plus faint p. 238 with ~50 chars, flagged for review) |
| Pages flagged for human review | 51 |
| Chapters / sections (from embedded TOC) | 20 / 290 |
| Passages (public) | 699 (672) |
| Entities matched in text (lexicon 259) | 237 |
| Plants · foods · diseases/symptoms · methods | 40 · 47 · 46 · 17 |
| Claims by type | author_statement 3767 · quoted_other 1243 · hadith 337 · quran_verse 111 · transmitted_experience 15 · author_inference 12 |
| Hadiths extracted / verified externally | 383 / **0** |
| Quran references (with surah & ayah) | 136 / 119 |
| Recipes & formulas (candidates) | 16 |
| Validation checks passed | 20 / 21 |

## Quick start
```bash
git clone <repo-url> && cd prophetic-medicine-kb
pip install -e ".[core,exports]"

python -m pmkb search "الحبة السوداء"     # Arabic search (spelling variants work: "الحبه السوداء")
python examples/python/query.py black_seed
node examples/node/query.mjs honey          # Node >= 22.5, built-in node:sqlite
```
Full rebuild from the scanned PDF (optional; requires local OCR tools — see `tools/README.md`):
```bash
python -m pmkb inspect
python -m pmkb ocr --workers 4
python -m pmkb run-all       # quality → structure → extract → knowledge → images → db → export → rag → training → validate
python -m pytest -q
```

## OCR decision
Tesseract 5.4 (`ara` best) and PaddleOCR 2.10 (`ar`) were tested on real pages and rejected (heavy diacritic errors / reversed line order). **Nuqta-Arabic-OCR 0.8B** (HuggingFace, Apache-2.0; reported CER 0.117 on KITAB-Bench) running locally through **llama.cpp (CUDA)** produced accurate vocalised Arabic, Quranic verses and hadith quotes. Details and examples: `docs/extraction/ocr-evaluation.md`.

## Data integrity principles
- Three independent layers: raw OCR (never mutated) → structured passages → extractive knowledge cards. Search normalization lives in separate fields.
- Every claim is a verbatim sentence from its source passage with `source_page`, `source_passage_id`, `claim_type`, `attributed_to`, `verification_status`.
- Hadiths are extracted as quoted matn only — **no grades, no external takhrij, no invented narrators**; fields stay `NULL` and `verification_status = not_verified_externally`.
- `modern_evidence_status = not_reviewed` everywhere; modern safety flags come from project curation (`note_source = project_curation`), never attributed to the author.
- Scientific names are candidate identifications flagged `commonly_identified` / `genus_level` / `uncertain`; no external taxonomic verification yet.

## Known limitations (v0.1.0)
1. No external hadith verification/takhrij has been performed; edition footnote references inside OCR text were not merged into hadith fields.
2. Rule-based claim typing, recipe candidates and co-mention relations are unreviewed and may contain errors.
3. Human review of flagged OCR pages (51) is pending.
4. Edition front matter (pp. 1–10), index (pp. 599–617), editor footnotes and the full-page book photograph (p. 40) have **unresolved rights** and are excluded from public exports. Pages 238 and 614–616 are blank/faint scans with no text.
5. External image enrichment is partial (7 images) because Openverse/Wikimedia rate-limited requests (HTTP 429) during the build; identity is a candidate illustration only.

## Licensing
- **Code:** MIT (`LICENSE-CODE`).
- **Author's text (pp. 11–598):** public domain / CC0 where applicable (`LICENSE-DATA`).
- **Edition-specific matter:** unresolved rights — local only, not published (`data/release_policy.json`).
- **External images:** per-file CC BY-SA licenses in `ATTRIBUTION.md` and the `images` table.
- **Third-party tools/models:** see `THIRD_PARTY_NOTICES.md` (Nuqta Apache-2.0, llama.cpp MIT, PyMuPDF AGPL-3.0 as external dependency).

## Citation
See `CITATION.cff`.
