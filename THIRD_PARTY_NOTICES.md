# Third-Party Notices

This repository's original code is MIT-licensed (`LICENSE`). The dataset is released under
`LICENSE-DATA`: the author's heritage text (pp. 11-598, author d. 751 AH / 1350 CE) is public
domain, project-created structured data (entities, cards, typed claims, relations, verification
metadata, RAG/training sets) is **CC BY 4.0**, and external images keep their per-file licenses.
Fonts and third-party services keep their own licenses listed below. No third-party binaries or
model weights are committed to this repository.

## 1. Tools & models used to build the dataset

| Component | Role | License | Source |
|---|---|---|---|
| Nuqta-Arabic-OCR 0.8B (GGUF Q8_0 + mmproj f16) — Salah AlHaismawi et al. | Arabic OCR engine (all 617 pages) | Apache-2.0 | https://huggingface.co/SalahALHaismawi/Nuqta-Arabic-OCR-0.8B · https://huggingface.co/SalahALHaismawi/Nuqta-Arabic-OCR-0.8B-GGUF |
| KITAB-Bench (MBZUAI ORYX) | Arabic OCR benchmark referenced in model card | see repository | https://github.com/mbzuai-oryx/KITAB-Bench |
| llama.cpp b13682 (ggml-org) | Local inference runtime for Nuqta GGUF (CUDA 12.4 build) | MIT | https://github.com/ggml-org/llama.cpp |
| Tesseract OCR 5.4 + tessdata_best `ara` | Evaluated fallback OCR (not used for final extraction) | Apache-2.0 | https://github.com/tesseract-ocr/tessdata_best |
| PaddleOCR 2.10 + PaddlePaddle 3.0 + arabic PP-OCRv5 mobile rec | Evaluated OCR alternative (not used for final extraction) | Apache-2.0 | https://github.com/PaddlePaddle/PaddleOCR · https://huggingface.co/PaddlePaddle/arabic_PP-OCRv5_mobile_rec |
| PyMuPDF (`pymupdf`) | PDF inspection, page image extraction | AGPL-3.0 (or commercial license from Artifex) | https://pymupdf.readthedocs.io |
| Pillow | Image processing | MIT-CMU (HPND) | https://python-pillow.org |
| NumPy | Numerical arrays | BSD-3-Clause | https://numpy.org |
| OpenCV (opencv-python-headless) | Colour-region / photo-plate analysis | Apache-2.0 | https://opencv.org |
| PyArrow | Parquet export | Apache-2.0 | https://arrow.apache.org |
| requests | HTTP client for open APIs | Apache-2.0 | https://requests.readthedocs.io |
| pytest | Tests | MIT | https://pytest.org |

## 2. External data sources used for verification & enrichment (v0.3.0)

| Source | What we used | License / terms | URL |
|---|---|---|---|
| **GBIF Backbone Taxonomy** (`species/match`, backbone `species/search`) | Verification of 93 Latin taxon names (accepted name, rank, family, GBIF key) for 98 scientific-name entries minus 5 chemicals | GBIF data **CC BY 4.0** | https://api.gbif.org/v1/species/match |
| **iNaturalist API** (`taxa`, research-grade `observations` with `photo_license=cc0,cc-by,cc-by-sa`) | Taxonomic cross-check (active taxon) + 12 illustrative photos by observers (each with author, license and observation page) | API metadata per iNaturalist terms; each photo has its own license — only CC0 / CC BY / CC BY-SA accepted | https://api.inaturalist.org/v1 |
| **PubChem PUG REST** | Chemical identity of 5 minerals/substances (CID, molecular formula, molecular weight, IUPAC name) | NLM/NIH public data (public domain where applicable) | https://pubchem.ncbi.nlm.nih.gov/rest/pug |
| **Wikimedia Commons API** (`imageinfo`, extmetadata) | License/author/description metadata + 225 illustrative images reached through Wikipedia lead images; only CC0 / Public Domain / CC BY / CC BY-SA accepted; NC/ND/GFDL-only and non-Commons local files rejected | Per-file license — recorded in the `images` table and `ATTRIBUTION.md` | https://commons.wikimedia.org/w/api.php |
| **Wikipedia REST API** (`page/summary`, `page/media-list`) | Lead-image discovery for encyclopedia articles (English first, Arabic fallback) | Article text CC BY-SA 4.0; images per Commons file (we do not store article text) | https://en.wikipedia.org/api/rest_v1/ |
| **Wikidata API** (`wbgetclaims` P18) | Fallback lookup of an image filename (no final image sourced from it in this release) | CC0 | https://www.wikidata.org/w/api.php |
| **Openverse API** | 3 retained images from v0.3.0; new calls were rate-limited (HTTP 429) during the v0.3.0 build | Per-image CC license (recorded) | https://api.openverse.org/v1/ |

All other external image candidates (rate-limited or license-rejected) are recorded in
`data/images/external_manifest.json` → `errors`, and none of their files were kept.

## 3. Fonts bundled in `site/assets/fonts/` (showcase page only)

| Font | Copyright | License | Source |
|---|---|---|---|
| Amiri (Regular, Bold) — project WOFF2 subset | © 2010–2025 Khaled Hosny / Amiri Project Authors | **SIL OFL 1.1** | https://github.com/aliftype/amiri · https://github.com/google/fonts/tree/main/ofl/amiri |
| IBM Plex Sans Arabic (Regular, SemiBold) — project WOFF2 subset | © 2017 IBM Corp. | **SIL OFL 1.1** | https://github.com/IBM/plex · https://github.com/google/fonts/tree/main/ofl/ibmplexsansarabic |
| Noto Naskh Arabic (subset: honorific ligatures U+FD40–FD45, U+FDFF only) | © 2014–2025 The Noto Project Authors | **SIL OFL 1.1** | https://github.com/notofonts/arabic · https://github.com/google/fonts/tree/main/ofl/notonaskharabic |

The fonts are self-hosted WOFF2 Arabic subsets built from the upstream regular/bold TTFs and are
not part of the dataset; see `site/assets/fonts/LICENSE-NOTICE.md`.

## 4. Important notes

- **PyMuPDF is AGPL-3.0.** It is used as an external dependency (not vendored). If you
  redistribute a bundled binary/application using this pipeline, review AGPL obligations or
  obtain a commercial PyMuPDF license. The exported data files (JSON/SQLite) do not contain
  PyMuPDF code.
- **Nuqta model weights** are NOT included in this repository. `tools/README.md` explains how
  to download them locally; they remain under Apache-2.0.
- **The book PDF** is not included. The text of Ibn Qayyim al-Jawziyya (d. 751 AH / 1350 CE) is
  public domain; the rights in this specific modern scanned edition (editor's introduction,
  footnotes, typesetting, photographs) are **unresolved** and excluded from the public export —
  see `LICENSE-DATA` and `data/release_policy.json`.
- **Edition footnote takhrij hints** extracted into `data/knowledge/takhrij_hints_local.jsonl`
  and the local `takhrij_hints` table are the editor's editorial work: **local only**, never
  exported publicly, never merged into `hadiths.grade*`, and not independent verification.
- **External illustrative images** are not bundled into the code license; each carries its own
  license and attribution in `ATTRIBUTION.md` and the `images` table. Image identity is a
  candidate illustration, not a taxonomic verification of the depicted organism.
- **Taxonomic/chemical verification metadata** (accepted names, GBIF keys, family, PubChem CIDs)
  are factual records from the open sources above and do not imply endorsement by GBIF,
  iNaturalist, or PubChem.
