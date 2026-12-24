#!/usr/bin/env python3
"""Fetch legally reusable illustrative images (Openverse API; optional Wikimedia Commons).

Openverse (https://api.openverse.org) aggregates openly licensed images (CC0, Public
Domain Mark, CC BY, CC BY-SA) from sources such as Flickr and Wikimedia Commons and returns
the license, creator and landing page for each result. Only those four license families are
accepted; NC/ND/unknown are rejected. Every downloaded image is resized to max 900px and
recorded in data/images/external_manifest.json with full attribution metadata.

Identification of the depicted plant is a *candidate illustration* only — not a taxonomic
verification. See .opencode/skills/botanical-image-identification/SKILL.md.

Usage: python scripts/fetch_openverse_images.py [--only entity_id,entity_id] [--force] [--sleep 1.2]
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pmkb import config  # noqa: E402

API = "https://api.openverse.org/v1/images/"
UA = "PropheticMedicineKB/0.1 (open-source Arabic medical heritage dataset)"

# entity_id -> (search query, scientific name, Arabic display name)
TARGETS = {
    "black_seed": ("Nigella sativa seeds", "Nigella sativa", "الحبة السوداء"),
    "fenugreek": ("Trigonella foenum-graecum seeds", "Trigonella foenum-graecum", "الحلبة"),
    "senna": ("Senna alexandrina", "Senna alexandrina", "السنا"),
    "miswak": ("Salvadora persica", "Salvadora persica", "السواك"),
    "henna": ("Lawsonia inermis leaves", "Lawsonia inermis", "الحناء"),
    "ginger": ("Zingiber officinale rhizome", "Zingiber officinale", "الزنجبيل"),
    "garlic": ("Allium sativum bulbs", "Allium sativum", "الثوم"),
    "onion": ("Allium cepa bulb", "Allium cepa", "البصل"),
    "costus": ("Saussurea costus", "Saussurea costus", "القسط"),
    "olive": ("Olea europaea fruit", "Olea europaea", "الزيتون"),
    "olive_oil": ("olive oil bottle", "Olea europaea", "زيت الزيتون"),
    "date_fruit": ("Phoenix dactylifera dates fruit", "Phoenix dactylifera", "التمر"),
    "honey": ("honey jar", "Apis mellifera (honey)", "العسل"),
    "fig": ("Ficus carica fruit", "Ficus carica", "التين"),
    "pomegranate": ("Punica granatum fruit", "Punica granatum", "الرمان"),
    "quince": ("Cydonia oblonga fruit", "Cydonia oblonga", "السفرجل"),
    "grape": ("Vitis vinifera grapes", "Vitis vinifera", "العنب"),
    "citron": ("Citrus medica fruit", "Citrus medica", "الأترج"),
    "watermelon": ("Citrullus lanatus fruit", "Citrullus lanatus", "البطيخ"),
    "cucumber": ("Cucumis sativus fruit", "Cucumis sativus", "القثاء"),
    "eggplant": ("Solanum melongena fruit", "Solanum melongena", "الباذنجان"),
    "barley": ("Hordeum vulgare ears", "Hordeum vulgare", "الشعير"),
    "wheat": ("Triticum aestivum ears", "Triticum aestivum", "القمح"),
    "rice": ("Oryza sativa grains", "Oryza sativa", "الأرز"),
    "lentil": ("Lens culinaris seeds", "Lens culinaris", "العدس"),
    "chickpea": ("Cicer arietinum seeds", "Cicer arietinum", "الحمص"),
    "sesame": ("Sesamum indicum seeds", "Sesamum indicum", "السمسم"),
    "almond": ("Prunus dulcis almonds", "Prunus dulcis", "اللوز"),
    "walnut": ("Juglans regia walnuts", "Juglans regia", "الجوز"),
    "apple": ("Malus domestica fruit", "Malus domestica", "التفاح"),
    "banana": ("Musa banana fruit", "Musa spp.", "الموز"),
    "truffle": ("Terfezia desert truffle", "Terfezia spp.", "الكمأة"),
    "saffron": ("Crocus sativus saffron", "Crocus sativus", "الزعفران"),
    "clove": ("Syzygium aromaticum cloves", "Syzygium aromaticum", "القرنفل"),
    "camphor": ("Cinnamomum camphora tree", "Cinnamomum camphora", "الكافور"),
    "mint": ("Mentha leaves", "Mentha spp.", "النعناع"),
    "marjoram": ("Origanum majorana", "Origanum majorana", "المرزنجوش"),
    "chicory": ("Cichorium intybus", "Cichorium intybus", "الهندبا"),
    "nabq": ("Ziziphus spina-christi fruit", "Ziziphus spina-christi", "النبق"),
    "agarwood": ("Aquilaria malaccensis", "Aquilaria spp.", "العود"),
    "frankincense": ("Boswellia sacra resin", "Boswellia spp.", "اللبان"),
    "myrrh": ("Commiphora myrrha resin", "Commiphora spp.", "المر"),
    "flax": ("Linum usitatissimum seeds", "Linum usitatissimum", "الكتان"),
    "lupin": ("Lupinus albus seeds", "Lupinus spp.", "الترمس"),
    "mustard": ("Sinapis alba seeds", "Sinapis/Brassica spp.", "الخردل"),
    "sugar_cane": ("Saccharum officinarum", "Saccharum officinarum", "قصب السكر"),
    "milk": ("glass of milk", "Bos taurus / Camelus (milk)", "اللبن"),
    "egg": ("chicken eggs", "Gallus gallus domesticus", "البيض"),
    "cheese": ("cheese slices", "dairy product", "الجبن"),
    "ghee": ("ghee clarified butter", "clarified butter", "السمن"),
    "fish": ("fish food market", "fish", "السمك"),
    "locust": ("Schistocerca gregaria", "Schistocerca gregaria", "الجراد"),
    "camel_animal": ("Camelus dromedarius", "Camelus dromedarius", "الإبل"),
    "palm_pollen": ("Phoenix dactylifera pollen", "Phoenix dactylifera", "الطلع"),
}

LICENSE_OK = {"cc0", "pdm", "by", "by-sa"}
LICENSE_NAMES = {
    "cc0": "CC0 1.0", "pdm": "Public Domain Mark", "by": "CC BY", "by-sa": "CC BY-SA",
}


def _get_with_backoff(params: dict, tries: int = 4) -> requests.Response:
    r = None
    for i in range(tries):
        r = requests.get(API, params=params, headers={"User-Agent": UA}, timeout=40)
        if r.status_code != 429:
            return r
        wait = float(r.headers.get("Retry-After") or 0) or (8 + i * 8)
        print(f"  429 rate limited, waiting {wait:.0f}s ...", file=sys.stderr)
        time.sleep(min(wait, 45))
    return r


def search_openverse(q: str) -> list[dict]:
    params = {"q": q, "license": "cc0,pdm,by,by-sa", "page_size": "12", "mature": "false"}
    r = _get_with_backoff(params)
    r.raise_for_status()
    return [x for x in (r.json().get("results") or []) if x.get("license") in LICENSE_OK and not x.get("mature")]


def pick(cands: list[dict], preferred_sources: tuple[str, ...] = ("wikimedia", "flickr", " museums", "sciencemuseum", "nasa", "smithsonian")) -> dict | None:
    def score(c: dict) -> tuple:
        src = (c.get("source") or "") + (c.get("provider") or "")
        pref = 0 if "wikimedia" in src else 1
        min_side = min(c.get("width") or 0, c.get("height") or 0)
        good_size = 0 if min_side >= 500 else 1
        return (pref, good_size, -(c.get("width") or 0))
    ok = [c for c in cands if (c.get("width") or 0) >= 500 and (c.get("height") or 0) >= 400
          and (c.get("filetype") or "jpg") in ("jpg", "jpeg", "png")]
    ok.sort(key=score)
    return ok[0] if ok else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--sleep", type=float, default=1.2)
    args = ap.parse_args()
    only = [x.strip() for x in args.only.split(",") if x.strip()]
    out_dir = ROOT / "data" / "images" / "external"
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = ROOT / "data" / "images" / "external_manifest.json"
    existing: dict[str, dict] = {}
    if manifest_path.exists():
        for it in json.loads(manifest_path.read_text(encoding="utf-8")).get("items", []):
            existing[it["entity_id"]] = it
    errors: list[dict] = []
    for eid, (term, sci, name_ar) in TARGETS.items():
        if only and eid not in only:
            continue
        if eid in existing and not args.force and (ROOT / existing[eid]["file_path"]).exists():
            continue
        try:
            c = pick(search_openverse(term))
            if not c:
                existing.pop(eid, None)
                errors.append({"entity_id": eid, "term": term, "error": "no_reusable_image_found"})
                print(f"[none] {eid}")
                time.sleep(args.sleep)
                continue
            resp = requests.get(c["url"], headers={"User-Agent": UA}, timeout=90)
            resp.raise_for_status()
            img = Image.open(io.BytesIO(resp.content)).convert("RGB")
            img.thumbnail((900, 900), Image.LANCZOS)
            fname = f"{eid}.jpg"
            img.save(out_dir / fname, quality=88)
            lic = c["license"]
            ver = c.get("license_version") or ""
            lic_label = f"{LICENSE_NAMES.get(lic, lic.upper())} {ver}".strip()
            existing[eid] = {
                "image_id": f"img-ext-{eid}", "source_type": "openverse", "entity_id": eid,
                "file_path": f"data/images/external/{fname}", "width": img.width, "height": img.height,
                "page_number": None, "bbox": None, "crop_method": "resized_to_max_900px",
                "source_url": c["url"], "source_page_url": c.get("foreign_landing_url"),
                "author": (c.get("creator") or "unknown")[:200], "license": lic_label,
                "license_url": c.get("license_url"),
                "attribution_text": c.get("attribution") or f"\"{c.get('title')}\" by {c.get('creator')} is licensed under {lic_label}. Source: {c.get('foreign_landing_url')}",
                "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "scientific_name": sci, "identification_status": "candidate_illustration_not_taxonomically_verified",
                "verification_notes": f"بحث Openverse بعبارة: {term}. الصورة توضيحية مرشحة للعنصر «{name_ar}» من {c.get('source')}؛ لم يُتحقق من الهوية النباتية من قبل مختص تصنيف. أعد استخدامها مع النسبة والترخيص المذكورين.",
                "review_status": "metadata_from_openverse_api_identity_unreviewed",
                "publication_status": "publishable", "confidence": 0.55,
                "openverse_id": c.get("id"), "title": c.get("title"), "provider": c.get("provider"),
                "source": c.get("source"), "license_code": lic, "license_version": ver,
                "original_license": f"{c.get('license')} {ver}".strip(), "license_url_api": c.get("license_url"),
            }
            print(f"[ok] {eid}: {c.get('title')} | {lic_label} | {c.get('creator')} | {c.get('source')}")
        except Exception as e:  # noqa: BLE001
            errors.append({"entity_id": eid, "term": term, "error": f"{type(e).__name__}: {e}"})
            print(f"[err] {eid}: {e}", file=sys.stderr)
        time.sleep(args.sleep)
    ordered = [existing[k] for k in TARGETS if k in existing]
    manifest_path.write_text(json.dumps({
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "Openverse API (aggregates CC0/PDM/CC BY/CC BY-SA images; primary metadata source)",
        "source_note": "Wikimedia Commons API returned HTTP 429 (rate limited) at build time; Openverse was used instead and each image records its original provider/source and landing page.",
        "targets": len(TARGETS), "downloaded": len(ordered), "errors": errors, "items": ordered,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"downloaded/kept: {len(ordered)} | errors: {len(errors)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
