"""Stage 12-13: image handling.

Part A — book scan analysis: detect coloured/ornamental regions (chapter badges, ornaments)
in the scanned pages and crop them as *candidates*. They are edition decorations, not
botanical illustrations, and their rights are unresolved, so they are stored with
publication_status = needs_review and never exported publicly by default.

Part B — external images: see scripts/fetch_wikimedia_images.py; only Commons files with an
explicit reusable license are downloaded and every field from the Commons API is recorded.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import config


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_image_analysis(pages: str | None = None, max_candidates: int = 60) -> dict[str, Any]:
    import cv2
    import numpy as np
    import pymupdf
    from PIL import Image

    cfg = config.load_pipeline()
    total = json.loads(config.path("data", "raw", "inspection.json").read_text(encoding="utf-8"))["page_count"]
    insp = json.loads(config.path("data", "raw", "inspection.json").read_text(encoding="utf-8"))
    doc = pymupdf.open(config.resolve_book_pdf())
    outdir = config.path("data", "images", "book")
    outdir.mkdir(parents=True, exist_ok=True)

    if pages:
        plist = []
        for part in pages.split(","):
            if "-" in part:
                a, b = part.split("-")
                plist += list(range(int(a), int(b) + 1))
            else:
                plist.append(int(part))
    else:
        plist = list(range(1, total + 1))

    candidates: list[dict[str, Any]] = []
    page_summaries: list[dict[str, Any]] = []
    for p in plist:
        if not (1 <= p <= total):
            break
        pg = doc[p - 1]
        imgs = pg.get_images(full=True)
        if not imgs:
            continue
        best = max(imgs, key=lambda im: (im[2] or 0) * (im[3] or 0))
        try:
            base = doc.extract_image(best[0])
            import io
            img = Image.open(io.BytesIO(base["image"])).convert("RGB")
        except Exception:
            continue
        w, h = img.size
        scale = 900.0 / max(w, h)
        small = img.resize((int(w * scale), int(h * scale)), Image.BILINEAR)
        arr = np.array(small)
        hsv = cv2.cvtColor(arr, cv2.COLOR_RGB2HSV)
        sat, val = hsv[:, :, 1], hsv[:, :, 2]
        # ---- full-page photographic plate detection (e.g. section-divider herb photos)
        ocr_rec = config.ROOT / "data" / "raw" / "ocr" / f"p{p:04d}.json"
        txt_len = 0
        if ocr_rec.exists():
            try:
                txt_len = json.loads(ocr_rec.read_text(encoding="utf-8")).get("text_chars") or 0
            except Exception:
                txt_len = 0
        color_frac = float(((sat > 60) & (val > 40)).mean())
        if txt_len < 90 and color_frac > 0.30:
            m2 = ((sat > 45) & (val > 35)).astype(np.uint8)
            ys, xs = np.where(m2 > 0)
            if len(xs) > 100:
                pad = 4
                x0 = max(0, int((xs.min() - pad) / scale)); y0 = max(0, int((ys.min() - pad) / scale))
                x1 = min(w, int((xs.max() + pad) / scale)); y1 = min(h, int((ys.max() + pad) / scale))
                crop = img.crop((x0, y0, x1, y1))
                fname = f"p{p:04d}_plate.jpg"
                crop.save(outdir / fname, quality=90)
                candidates.append({
                    "image_id": f"img-book-p{p:04d}-plate", "source_type": "book_scan_photo", "entity_id": None,
                    "file_path": f"data/images/book/{fname}", "width": crop.width, "height": crop.height,
                    "page_number": p, "bbox": [x0, y0, x1, y1], "crop_method": "photo_plate_color_bbox_v1",
                    "source_url": None, "source_page_url": None, "author": None,
                    "license": "edition_rights_unresolved", "license_url": None,
                    "attribution_text": "صورة فوتوغرافية من الطبعة المصورة — حقوق الطبعة/المصور غير محسومة",
                    "retrieved_at": _now(), "scientific_name": None,
                    "identification_status": "unidentified_book_photo_plate",
                    "verification_notes": "صفحة شبه خالية من النص وتحتوي صورة فوتوغرافية ملونة (غالباً فاصل قسم أو لوحة أعشاب)؛ لم يتم تحديد العناصر المصورة بدقة.",
                    "review_status": "needs_human_review", "publication_status": "needs_review",
                    "confidence": 0.75, "role": "book_plate_photo", "page_color_fraction": round(color_frac, 3),
                })
                page_summaries.append({"page": p, "photo_plate": True, "coloured_region_candidates": 0,
                                       "note": f"text_chars={txt_len}, color_fraction={color_frac:.2f}"})
                continue
        if len(candidates) >= max_candidates:
            page_summaries.append({"page": p, "photo_plate": False, "coloured_region_candidates": 0, "note": "decorative cap reached"})
            continue
        # coloured (red/green/blue badges) OR very dark solid ornaments
        mask = ((sat > 85) & (val > 50)).astype(np.uint8) * 255
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        n, labels, stats, cent = cv2.connectedComponentsWithStats(mask, 8)
        page_area = small.width * small.height
        found_on_page = 0
        for i in range(1, n):
            x, y, ww, hh, area = stats[i]
            if area < page_area * 0.006:
                continue
            if ww > small.width * 0.9 and hh > small.height * 0.7:
                continue
            found_on_page += 1
            if len(candidates) >= max_candidates:
                break
            # map to full-res coordinates with padding
            pad = 6
            x0 = max(0, int((x - pad) / scale)); y0 = max(0, int((y - pad) / scale))
            x1 = min(w, int((x + ww + pad) / scale)); y1 = min(h, int((y + hh + pad) / scale))
            crop = img.crop((x0, y0, x1, y1))
            fname = f"p{p:04d}_r{found_on_page:02d}.jpg"
            crop.save(outdir / fname, quality=88)
            candidates.append({
                "image_id": f"img-book-p{p:04d}-r{found_on_page:02d}", "source_type": "book_scan_crop",
                "entity_id": None, "file_path": str((Path("data/images/book") / fname)).replace("\\", "/"),
                "width": crop.width, "height": crop.height, "page_number": p, "bbox": [x0, y0, x1, y1],
                "crop_method": "coloured_region_component_crop_v1",
                "source_url": None, "source_page_url": None, "author": None, "license": "edition_rights_unresolved",
                "license_url": None,
                "attribution_text": "قصّ من صفحة الكتاب المصوّرة — حقوق الطبعة/التصميم غير محسومة",
                "retrieved_at": _now(), "scientific_name": None, "identification_status": "not_an_entity_illustration",
                "verification_notes": "عنصر زخرفي/ملون في صفحة من الطبعة (شارة فصل أو زخرفة أو خط عنوان)؛ ليس صورة نبات أو عنصر طبي.",
                "review_status": "needs_human_review", "publication_status": "needs_review", "confidence": 0.6, "role": "decorative_candidate",
            })
        page_summaries.append({"page": p, "coloured_region_candidates": found_on_page})
    doc.close()
    doc_out = {
        "generated_at": _now(), "pages_scanned": len(plist), "candidates": len(candidates),
        "note": "جميع الصفحات عبارة عن صور مسح نصية لصفحات مطبوعة؛ لم يُعثر آلياً على رسوم نباتية أو صور توضيحية. المرشحات الملونة هي شارات وزخارف الطبعة.",
        "pages": page_summaries, "items": candidates,
    }
    (config.path("data", "images", "book_candidates.json")).write_text(json.dumps(doc_out, ensure_ascii=False, indent=1), encoding="utf-8")
    merge_manifest()
    return {"pages_scanned": len(plist), "candidates": len(candidates), "note": doc_out["note"],
            "images_by_source": _manifest_counts()}


def merge_manifest() -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    bc = config.path("data", "images", "book_candidates.json")
    if bc.exists():
        items += json.loads(bc.read_text(encoding="utf-8")).get("items", [])
    ext = config.path("data", "images", "external_manifest.json")
    if ext.exists():
        items += json.loads(ext.read_text(encoding="utf-8")).get("items", [])
    # validate publishable images carry license metadata
    for it in items:
        if it.get("publication_status") == "publishable":
            if not (it.get("license") and it.get("source_url") and it.get("attribution_text")):
                it["publication_status"] = "needs_review"
                it["verification_notes"] = (it.get("verification_notes") or "") + " | missing license metadata -> blocked"
    manifest = {"generated_at": _now(), "images": items,
                "by_source": {s: sum(1 for x in items if x.get("source_type") == s) for s in sorted({x.get("source_type") for x in items})},
                "by_publication": {s: sum(1 for x in items if x.get("publication_status") == s) for s in sorted({x.get("publication_status") for x in items})}}
    (config.path("data", "images", "manifest.json")).write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    try:
        config.path("data", "images", "manifest").mkdir(parents=True, exist_ok=True)
        (config.path("data", "images", "manifest.json")).write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass
    return {"count": len(items), "by_source": manifest["by_source"], "by_publication": manifest["by_publication"]}


def _manifest_counts() -> dict[str, Any]:
    m = config.path("data", "images", "manifest.json")
    if not m.exists():
        return {}
    d = json.loads(m.read_text(encoding="utf-8"))
    return {"count": len(d.get("images", [])), "by_source": d.get("by_source"), "by_publication": d.get("by_publication")}
