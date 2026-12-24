<p align="center">
  <img src="docs/assets/logo.png" width="430" alt="Prophetic Medicine Knowledge Base">
</p>

<h1 align="center">Prophetic Medicine Knowledge Base</h1>

<p align="center"><strong>An open-source Arabic knowledge base</strong> built from Ibn Qayyim al-Jawziyya's <em>Al-Tibb al-Nabawi</em> (Prophetic Medicine, d. 751 AH / 1350 CE)<br>from a 617-page image-only scan to structured author text, knowledge cards, hadith quotations, Quran references, licensed illustrations, and AI-ready datasets.</p>

<p align="center">
  <img src="docs/assets/badges/version.svg" alt="Version v0.3.0">
  <img src="docs/assets/badges/license-code.svg" alt="Code license MIT">
  <img src="docs/assets/badges/license-data.svg" alt="Data license CC BY 4.0">
  <img src="docs/assets/badges/validation.svg" alt="Validation checks">
  <img src="docs/assets/badges/pages.svg" alt="Public scope">
  <img src="docs/assets/badges/ocr.svg" alt="Local Arabic OCR">
  <img src="docs/assets/badges/database.svg" alt="SQLite FTS5">
  <img src="docs/assets/badges/images.svg" alt="Freely licensed images">
  <img src="docs/assets/badges/site.svg" alt="Static site, no CDN">
  <a href="https://github.com/rn0x/prophetic-medicine-kb/releases"><img src="https://img.shields.io/github/downloads/rn0x/prophetic-medicine-kb/total?style=flat-square&amp;label=release%20downloads&amp;color=0e4a38" alt="Total release downloads from GitHub Releases"></a>
  <a href="https://github.com/rn0x/prophetic-medicine-kb/releases/latest"><img src="https://img.shields.io/github/v/release/rn0x/prophetic-medicine-kb?style=flat-square&amp;label=release&amp;color=9c6f22" alt="Latest release"></a>
</p>

<p align="center">
  <a href="README.md"><strong>العربية</strong></a> ·
  <a href="https://tibb-nabawi.i8x.net/"><strong>Static website</strong></a> ·
  <a href="https://github.com/rn0x/prophetic-medicine-kb/releases/latest"><strong>Releases & downloads</strong></a> ·
  <a href="docs/verification-report.md"><strong>Verification report</strong></a> ·
  <a href="docs/coverage-report.md"><strong>Coverage report</strong></a>
</p>

<p align="center">
  <a href="https://tibb-nabawi.i8x.net/"><img src="docs/assets/site-preview.png" alt="The static showcase site" width="100%"></a>
</p>

---

## <img src="docs/assets/icons/book-open.svg" width="22" height="22" alt=""> What is this?

A research/educational heritage project that turns a scanned, image-only PDF (617 pages, no text layer) into a searchable, documented Arabic knowledge base using a fully local pipeline:

1. **Local Arabic OCR** with `Nuqta-Arabic-OCR 0.8B` (GGUF via llama.cpp/CUDA) — no paid cloud services.
2. **Structure & passages** from the embedded TOC (20 chapters · 290 sections), with the **editor's footnotes separated from the author's matn**.
3. **Extractive knowledge** with transparent rules: entities, extractive cards, typed claims, hadith quotations, Quran references, co-mention relations, safety notes.
4. **External verification of scientific names** via GBIF + iNaturalist + PubChem (the Latin/chemical name is verified; the historical Arabic identification remains a curated estimate).
5. **240 freely licensed illustrative images** (Wikimedia Commons · iNaturalist · Openverse) with author, license and source URLs.
6. **Ready exports**: SQLite + FTS5, JSON/JSONL/CSV/Parquet, a RAG corpus, an extractive QA set, and a **fully static SEO site** with permanent URLs for every item.
7. **Disambiguation & benefits audit**: homograph-aware matching (ظهر/الظهر, عين/العين, صبر/الصَّبِر, نسا/نساء…), a **"Benefits in the book"** panel per entity (138 cards, 390 source-linked benefits), corrected images, and a continuous audit script (`scripts/audit_kb.py`).

<p align="center">
  <img src="docs/assets/architecture.png" alt="Architecture: three layers, pipeline and outputs" width="100%">
</p>

## <img src="docs/assets/icons/database.svg" width="22" height="22" alt=""> Key numbers (v0.3.0)

| Area | Numbers |
|---|---|
| **Public scope** | pages **11–598** · **636** passages of the author's matn · **18** chapters · **284** sections |
| **Entities & cards** | **226** entities · **226** extractive cards · **3917** co-mention relations |
| **Knowledge** | **4319** typed sentences · **337** hadith quotations (0 external takhrij · 0 grades) · **132** Quran references · **410** safety notes · **4** written ruqyah formulas |
| **Name verification** | **98 / 98** Latin/chemical names verified externally (**85** in the public entities) |
| **Images** | **240** freely licensed images · **218** linked to public entities and shown on the site |
| **Data** | **35** data tables + `meta` · **596** RAG chunks · **1389** QA items · **382** pages with separated edition footnotes (local only) |
| **Quality** | **27 / 27** acceptance checks passed · **53** pytest tests · **1,592** static pages · **1280×640** repository social-preview image |

> All numbers are computed from the public export (pages 11–598) after the latest build. See [docs/coverage-report.md](docs/coverage-report.md) and [docs/verification-report.md](docs/verification-report.md).

## <img src="docs/assets/icons/download.svg" width="22" height="22" alt=""> Download the data

| File | Content |
|---|---|
| [pmkb_public.sqlite](data/exports/public/pmkb_public.sqlite) | Public SQLite database: 35 tables + FTS5 + verification tables |
| [JSONL](site/downloads/pmkb-public-jsonl.zip) · [JSON](site/downloads/pmkb-public-json.zip) | Every table as JSONL / JSON |
| [CSV](site/downloads/pmkb-public-csv.zip) · [Parquet](site/downloads/pmkb-public-parquet.zip) | Same tables for spreadsheets and analytics warehouses |
| [RAG corpus](site/downloads/pmkb-public-rag.zip) | 596 chunks with page/chapter/entities/claim types |
| [Training set](site/downloads/pmkb-public-training.zip) | 1389 deterministic extractive QA items (train/val/test + dataset card) |
| [Images](site/downloads/pmkb-public-images.zip) | 240 images + manifest + `ATTRIBUTION.md` |
| [Docs & licenses](site/downloads/pmkb-public-docs.zip) | README, attribution, licenses, reports |
| [Original scanned PDF](https://github.com/rn0x/prophetic-medicine-kb/releases/download/v0.3.0/al-tibb-al-nabawi-original-scan.pdf) | The source scan the project was built from: 617 pages, no text layer — attached to the release as a source reference | PDF · 137 MB |

- All files are also listed with sizes and SHA-256 checksums on the site's data page: [site/data/index.html](site/data/index.html), together with copy-ready **SQL · Python · Node.js · Android (Kotlin) · RAG · CLI** examples.
- Release archives: [GitHub Releases](https://github.com/rn0x/prophetic-medicine-kb/releases/latest); the live count of release downloads is shown in the `release downloads` badge at the top.
- **Scope:** the public-domain author text only (pp. 11–598). Edition front matter (1–10), the index (599–617), editor footnotes and scan images are not included in the clean dataset. The **original scanned PDF** is attached to the GitHub Release as a source reference only; it is not covered by the CC BY 4.0 data license and the edition's own material remains the edition rights holder's.

## <img src="docs/assets/icons/terminal.svg" width="22" height="22" alt=""> Quick start

```bash
git clone https://github.com/rn0x/prophetic-medicine-kb.git
cd prophetic-medicine-kb
pip install -e ".[core,exports]"

python -m pmkb search "الحبة السوداء"          # Arabic-normalised search
python examples/python/query.py black_seed
node examples/node/query.mjs honey             # Node.js >= 22.5 (node:sqlite)
python -m http.server 8000                     # http://localhost:8000/site/
```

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

```sql
-- Arabic-normalised FTS5 search (ignores diacritics, hamza forms and ta marbuta)
SELECT kind, title, substr(body, 1, 160) AS snippet
FROM search_docs
WHERE doc_id IN (
  SELECT rowid FROM search_fts
  WHERE search_fts MATCH '"الحبه"* AND "السودا"*'
)
LIMIT 5;
```

More: [examples/README.md](examples/README.md) · [docs/integration.md](docs/integration.md) · [docs/data-model.md](docs/data-model.md).

## <img src="docs/assets/icons/network.svg" width="22" height="22" alt=""> Static site & SEO

`site/` is a fully static website (no CDN, no backend) that works from `file://`, any static host, or GitHub Pages:

- **Permanent URL per item:** entities (226), cards (226), hadiths (337), Quran references (132), chapters (18), formulas (4), passages (636); claims and safety notes have stable anchors.
- **SEO:** unique titles/descriptions, canonical URLs, Open Graph/Twitter cards, JSON-LD (`WebSite` + `SearchAction`, `Dataset`, `DefinedTerm`, `CreativeWork`/`Quotation`/`Chapter`, `BreadcrumbList`), `sitemap.xml`, `robots.txt`, `manifest.webmanifest`, `llms.txt`, `404.html`.
- **Features:** instant Arabic search page, light/dark themes, responsive RTL layout, consistent line SVG icons (no emoji), interactive canvas knowledge graph, data page with downloads (SQLite and ZIP archives) and usage snippets.
- **Build:** `python scripts/build_brand.py && python scripts/build_site.py` — reads only `data/exports/public/`.
- **Deploy (custom domain):** `.github/workflows/pages.yml` publishes `site/` to GitHub Pages at `tibb-nabawi.i8x.net`; the `CNAME` file is generated in `site/` from `base_url`. DNS setup: a `CNAME` record named `tibb-nabawi` pointing to `rn0x.github.io` (DNS only if the zone is on Cloudflare), then enable `Enforce HTTPS`. URL: <https://tibb-nabawi.i8x.net/>.
- Full guide: [docs/site.md](docs/site.md).

## <img src="docs/assets/icons/spark.svg" width="22" height="22" alt=""> Methodology, verification & review

<p align="center">
  <img src="docs/assets/verification.png" alt="Verification and review summary" width="100%">
</p>

- **OCR review (2026-12-24):** every record was scanned and flagged pages were inspected visually. Pages **282, 333 and 540** were re-OCR'd with preprocessing (grayscale + autocontrast + a mask for the decorative panel on p. 282), recovering their full text. **Six pages** were accepted as "no text": p. 40 (photo plate), pp. 238 & 406 (faded ghost scans whose hallucinated text was rejected), and pp. 614–616 (blank/faded). Corrections apply to layer 2 only: [data/review/text_corrections.json](data/review/text_corrections.json).
- **Editor footnotes separated:** 382 pages / 101,382 characters of the modern edition's editorial footnotes were split from the author's matn and kept local-only; none appear in public passages, exports or the site. Local takhrij hints (620) are unpublished and never merged into hadith grades.
- **Strict scope:** entity/card counters and the training set are computed from pages 11–598 only; no out-of-scope page numbers; entity counters match public mentions.
- **Scientific names:** 98/98 Latin/chemical names verified via GBIF + iNaturalist + PubChem. This verifies the Latin/chemical name only — not the historical Arabic identification.
- **Hadiths:** 337 quotations, no external takhrij, no grades; `grade*` columns stay NULL.
- **Formulas:** 4 written ruqyah formulas from section headings (the detector now requires an explicit measure unit).
- **Images:** 240 freely licensed images (CC0/PD/CC BY/CC BY-SA only); illustrative candidates, not taxonomic verification.
- Details: [docs/verification-report.md](docs/verification-report.md) · [docs/coverage-report.md](docs/coverage-report.md) · [docs/taxonomy-verification.md](docs/taxonomy-verification.md).

## <img src="docs/assets/icons/shield.svg" width="22" height="22" alt=""> Licensing

| Component | License | File |
|---|---|---|
| **Code** (src, scripts, tests, site JS/CSS) | **MIT** | [LICENSE](LICENSE) |
| **Author's heritage text** (pp. 11–598) | **Public Domain** (author died 751 AH / 1350 CE) | [LICENSE-DATA](LICENSE-DATA) |
| **Project-created structured data** (entities, cards, claims, relations, verification metadata, RAG/training) | **CC BY 4.0** | [LICENSE-DATA](LICENSE-DATA) |
| **External images** | **CC0 / Public Domain / CC BY / CC BY-SA** per file with attribution | [ATTRIBUTION.md](ATTRIBUTION.md) |
| **Fonts** (Amiri · IBM Plex Sans Arabic · Noto Naskh Arabic for honorific ligatures) | **SIL OFL 1.1** | [LICENSE-NOTICE.md](site/assets/fonts/LICENSE-NOTICE.md) |
| **Edition matter** (front matter 1–10, index 599–617, editor footnotes, scan images) | unresolved rights — **not included in the dataset/site**; the original PDF is attached to the release as a source reference only | [data/release_policy.json](data/release_policy.json) |

## <img src="docs/assets/icons/alert.svg" width="22" height="22" alt=""> Known limitations

- Research/educational heritage project only — **not** medical advice, diagnosis, treatment, a religious ruling, or authoritative hadith grading.
- **AI-assisted review**, not a full expert human review; extraction, typing, cards, relations and formulas need specialist review before critical academic or commercial use.
- **No external verified takhrij or grading** for any hadith; `modern_evidence_status = not_reviewed` everywhere.
- Scientific-name verification covers the Latin/chemical name, not the historical Arabic-to-species identification.
- Illustrations are candidate illustrations, not taxonomic verification; 21 additional images in the full archive belong to lexicon-only entries absent from the matn.

## <img src="docs/assets/icons/file.svg" width="22" height="22" alt=""> Citation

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

<p align="center"><sub>Prophetic Medicine Knowledge Base · v0.3.0 · Code MIT · Structured data CC BY 4.0 · Heritage text public domain · Images per file</sub></p>
