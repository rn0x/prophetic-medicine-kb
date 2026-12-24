"""Stage 1: PDF inspection — page inventory, embedded TOC, image inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import config
from .normalize import normalize_digits


def sha256_file(p: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def clean_title(t: str) -> str:
    return re.sub(r"[\x00-\x1f]", "", t or "").strip()


def inspect_pdf(pdf_path: Path | None = None, save: bool = True) -> dict[str, Any]:
    import pymupdf  # local import keeps CLI start-up fast

    pdf_path = pdf_path or config.resolve_book_pdf()
    pipeline = config.load_pipeline()
    min_chars = pipeline["pdf"]["min_text_layer_chars"]

    doc = pymupdf.open(pdf_path)
    pages: list[dict[str, Any]] = []
    for i in range(doc.page_count):
        pg = doc[i]
        text = pg.get_text("text") or ""
        text_len = len(text.strip())
        images = []
        for im in pg.get_images(full=True):
            images.append({
                "xref": im[0], "smask": im[1], "width": im[2], "height": im[3],
                "bpc": im[4], "colorspace": im[5], "filter": im[8] if len(im) > 8 else None,
            })
        if text_len >= min_chars:
            page_type = "text_layer+images" if images else "text_layer"
        elif text_len > 0:
            page_type = "sparse_text"
        elif images:
            page_type = "image_only"
        else:
            page_type = "blank"
        pages.append({
            "page_number": i + 1,
            "width_pt": round(pg.rect.width, 2),
            "height_pt": round(pg.rect.height, 2),
            "rotation": pg.rotation,
            "text_layer": text_len >= min_chars,
            "text_chars": text_len,
            "image_count": len(images),
            "images": images,
            "page_type": page_type,
            "needs_ocr": page_type in ("image_only", "sparse_text"),
        })

    toc_raw = doc.get_toc(simple=True)
    toc = []
    for lvl, title, page in toc_raw:
        toc.append({"level": int(lvl), "title": clean_title(title), "page_number": int(page)})

    meta = {k: v for k, v in (doc.metadata or {}).items()}
    doc.close()

    result: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "pdf_path": config.rel_to_root(pdf_path),
        "file_name": pdf_path.name,
        "file_size_bytes": pdf_path.stat().st_size,
        "sha256": sha256_file(pdf_path),
        "page_count": len(pages),
        "metadata": meta,
        "toc_entries": len(toc),
        "toc_levels": {str(l): sum(1 for t in toc if t["level"] == l) for l in sorted({t["level"] for t in toc})},
        "pages_text_layer": sum(1 for p in pages if p["text_layer"]),
        "pages_need_ocr": sum(1 for p in pages if p["needs_ocr"]),
        "pages_with_images": sum(1 for p in pages if p["image_count"] > 0),
        "pages": pages,
        "toc": toc,
    }
    if save:
        out_dir = config.path("data", "raw")
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "inspection.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        (out_dir / "pages.json").write_text(
            json.dumps({"book_id": config.load_book()["book"]["id"], "pages": pages, "toc": toc},
                       ensure_ascii=False, indent=1), encoding="utf-8")
    return result


def summary(result: dict[str, Any]) -> str:
    lines = [
        f"PDF: {result['file_name']}  ({result['file_size_bytes'] / 1e6:.1f} MB)",
        f"SHA256: {result['sha256']}",
        f"Pages: {result['page_count']} | text layer: {result['pages_text_layer']} | need OCR: {result['pages_need_ocr']} | with images: {result['pages_with_images']}",
        f"Embedded TOC entries: {result['toc_entries']} levels={result['toc_levels']}",
    ]
    return "\n".join(lines)
