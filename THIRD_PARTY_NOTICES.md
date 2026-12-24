# Third-Party Notices

This repository's original code is MIT-licensed (`LICENSE-CODE`). It uses / was built with
the following third-party software, models and services. None of the third-party binaries or
model weights are committed to this repository; the table documents what the pipeline uses.

| Component | Role | License | Source |
|---|---|---|---|
| Nuqta-Arabic-OCR 0.8B (GGUF Q8_0 + mmproj f16) — Salah AlHaismawi et al. | Arabic OCR engine (default) | Apache-2.0 | https://huggingface.co/SalahALHaismawi/Nuqta-Arabic-OCR-0.8B · https://huggingface.co/SalahALHaismawi/Nuqta-Arabic-OCR-0.8B-GGUF |
| KITAB-Bench (MBZUAI ORYX) | Arabic OCR benchmark referenced in model card | see repository | https://github.com/mbzuai-oryx/KITAB-Bench |
| llama.cpp b13682 (ggml-org) | Local inference runtime for Nuqta GGUF (CUDA 12.4 build) | MIT | https://github.com/ggml-org/llama.cpp |
| Tesseract OCR 5.4 + tessdata_best `ara` | Evaluated fallback OCR (not used for final extraction) | Apache-2.0 | https://github.com/tesseract-ocr/tessdata_best |
| PaddleOCR 2.10 + PaddlePaddle 3.0 + arabic PP-OCRv5 mobile rec | Evaluated OCR alternative (not used for final extraction) | Apache-2.0 | https://github.com/PaddlePaddle/PaddleOCR · https://huggingface.co/PaddlePaddle/arabic_PP-OCRv5_mobile_rec |
| PyMuPDF (`pymupdf`) | PDF inspection, page image extraction | AGPL-3.0 (or commercial license from Artifex) | https://pymupdf.readthedocs.io |
| Pillow | Image processing | MIT-CMU (HPND) | https://python-pillow.org |
| NumPy | Numerical arrays | BSD-3-Clause | https://numpy.org |
| OpenCV (opencv-python-headless) | Colour-region / photo-plate analysis | Apache-2.0 | https://opencv.org |
| PyArrow | Parquet export | Apache-2.0 | https://arrow.apache.org |
| requests | HTTP client for Openverse / optional external sources | Apache-2.0 | https://requests.readthedocs.io |
| pytest | Tests | MIT | https://pytest.org |
| Openverse API | Search and metadata for openly licensed images | API: see Openverse terms; images: per-file license | https://api.openverse.org |
| Wikimedia Commons API | Evaluated image source (rate-limited at build time; a few files fetched) | per-file license | https://commons.wikimedia.org |

## Important notes
- **PyMuPDF is AGPL-3.0.** It is used as an external dependency (not vendored). If you
  redistribute a bundled binary/application using this pipeline, review AGPL obligations or
  obtain a commercial PyMuPDF license. The exported data files (JSON/SQLite) do not contain
  PyMuPDF code.
- **Nuqta model weights** are NOT included in this repository. `tools/README.md` explains how
  to download them locally; they remain under Apache-2.0.
- The **book PDF** is not included. The text of Ibn Qayyim al-Jawziyya is public domain; the
  rights in this specific modern scanned edition (editor's introduction, footnotes,
  typesetting, photographs) are **unresolved** and are excluded from the public export — see
  `LICENSE-DATA` and `data/release_policy.json`.
- External illustrative images are not bundled into the code license; each carries its own
  license and attribution in `ATTRIBUTION.md` and the `images` table.
