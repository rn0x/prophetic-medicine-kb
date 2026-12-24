#!/usr/bin/env python3
"""Enrich entity illustrations from open, keyless sources with documented licenses.

Sources (all free, no API key, no paid cloud service):
  1. Wikipedia lead image (English first, Arabic fallback) → exact Commons file → Commons imageinfo
     (license, author, description page). Only CC0 / Public Domain / CC BY / CC BY-SA accepted;
     NC, ND, GFDL-only and local (non-Commons) wiki files are rejected.
  2. iNaturalist research-grade observations with CC0 / CC BY / CC BY-SA photos (used first for
     duplicate Phoenix taxa to avoid identical pictures, and as fallback for taxa).
  3. Wikidata P18 image property as a last resort for wiki pages without a lead image.
  4. Existing Openverse items (data/images/external_manifest.json) are retained unless --force.

State is resumable: data/images/enrich_state.json stores per-entity results; images are saved as
JPEG (max 900px) in data/images/external/<entity_id>.jpg. Every item keeps title, author, license,
license URL and source page. Identification remains a candidate illustration (not a taxonomic
verification) — see docs/enrichment-report.md.

Usage: python scripts/enrich_images.py [--only eid1,eid2] [--force] [--limit N] [--wiki-delay 1.5]
"""
from __future__ import annotations

import argparse
import html
import io
import json
import re
import sys
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote, urlparse

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pmkb import config  # noqa: E402

TARGETS_PATH = ROOT / "config" / "images" / "targets.json"
OUT_DIR = ROOT / "data" / "images" / "external"
STATE_PATH = ROOT / "data" / "images" / "enrich_state.json"
MANIFEST_PATH = ROOT / "data" / "images" / "external_manifest.json"
COMMONS_CACHE_PATH = ROOT / "data" / "images" / "commons_cache.json"
UA = "PropheticMedicineKB/0.2 (open-source Arabic medical heritage dataset; research use; contact: project maintainers)"
HEADERS = {"User-Agent": UA}

ALLOWED_LICENSE_RE = re.compile(r"(cc0|cc[- ]?zero|public domain|pdm|pd[- ]|cc[- ]by)", re.I)
DISALLOWED_RE = re.compile(r"(non-?commercial|\bNC\b|-NC\b|no ?deriv|\bND\b|-ND\b|gfdl)", re.I)
I_NAT_LICENSE = {
    "cc0": ("CC0 1.0", "https://creativecommons.org/publicdomain/zero/1.0/"),
    "cc-by": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
    "cc-by-sa": ("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
}
I_NAT_OK = set(I_NAT_LICENSE)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def clean_text(s: Any, limit: int = 200) -> str:
    if not s:
        return ""
    t = str(s)
    t = re.sub(r"<style.*?</style>|<script.*?</script>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = html.unescape(t)
    t = re.sub("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0E\uFE0F\u2B00-\u2BFF\u200d\u20e3]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:limit].strip()


def load_json(path: Path, default: Any) -> Any:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return default
    return default


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


class Pacer:
    def __init__(self, delays: dict[str, float]):
        self.delays = delays
        self.last: dict[str, float] = {}

    def wait(self, bucket: str) -> None:
        d = self.delays.get(bucket, 0.0)
        prev = self.last.get(bucket, 0.0)
        delta = time.monotonic() - prev
        if delta < d:
            time.sleep(d - delta)
        self.last[bucket] = time.monotonic()


class Http:
    def __init__(self, pacer: Pacer):
        self.s = requests.Session()
        self.s.headers.update(HEADERS)
        self.pacer = pacer
        self.stats = {"requests": 0, "retries_429": 0, "errors": 0}

    def get(self, url: str, params: dict[str, Any] | None = None, *, bucket: str, allow_404: bool = False,
            tries: int = 5, timeout: float = 45, stream_ret_image: bool = False) -> requests.Response | None:
        for attempt in range(tries):
            self.pacer.wait(bucket)
            try:
                self.stats["requests"] += 1
                r = self.s.get(url, params=params, timeout=timeout)
            except Exception as e:  # noqa: BLE001
                self.stats["errors"] += 1
                print(f"    [net-err] {type(e).__name__}: {str(e)[:90]}", file=sys.stderr)
                time.sleep(2.0 * (attempt + 1))
                continue
            if r.status_code == 429:
                self.stats["retries_429"] += 1
                ra = r.headers.get("Retry-After")
                try:
                    wait = float(ra) if ra else 0.0
                except ValueError:
                    wait = 0.0
                wait = max(wait, 5.0 + attempt * 4.0)
                if wait > 70:
                    print(f"    [429] Retry-After too long ({wait:.0f}s) → skip", file=sys.stderr)
                    return None
                print(f"    [429] waiting {wait:.0f}s (bucket={bucket}) ...", file=sys.stderr)
                time.sleep(wait)
                continue
            if r.status_code == 404 and allow_404:
                return r
            if r.status_code >= 500 or r.status_code == 403:
                time.sleep(2.5 * (attempt + 1))
                continue
            return r
        return None


def extract_commons_file(url: str | None) -> str | None:
    """Return Commons file title from an upload.wikimedia.org URL, or None if not a Commons file."""
    if not url:
        return None
    p = urlparse(url if url.startswith("http") else "https:" + url)
    if "upload.wikimedia.org" not in p.netloc:
        return None
    parts = p.path.split("/")
    if "commons" not in parts:
        return None  # local wiki file (possibly non-free) — reject
    try:
        i = parts.index("thumb") if "thumb" in parts else parts.index("commons") + 3
    except ValueError:
        return None
    if "thumb" in parts:
        # .../commons/thumb/a/ab/File.jpg/900px-File.jpg
        idx = parts.index("thumb")
        if len(parts) <= idx + 4:
            return None
        raw = parts[idx + 4]
    else:
        if len(parts) <= 4:
            return None
        raw = parts[-1]
    name = unquote(raw)
    return f"File:{name}"


def license_ok(em: dict[str, Any]) -> tuple[bool, str, str, str]:
    def val(k: str) -> str:
        return clean_text((em.get(k) or {}).get("value", ""), 120)

    short = val("LicenseShortName")
    usage = val("UsageTerms")
    lic_url = clean_text((em.get("LicenseUrl") or {}).get("value", ""), 240) if isinstance(em.get("LicenseUrl"), dict) else str(em.get("LicenseUrl") or "")
    # LicenseUrl value may be an empty dict when missing; handle raw string
    if isinstance((em.get("LicenseUrl") or {}).get("value", ""), str):
        lic_url = (em.get("LicenseUrl") or {}).get("value", "")
    combined = f"{short} {usage}".strip()
    if not combined:
        return False, short, "", lic_url
    if DISALLOWED_RE.search(combined):
        # dual-licensed GFDL + CC BY-SA is acceptable if an allowed CC license is present; but explicit NC/ND never is
        if re.search(r"(non-?commercial|\bNC\b|-NC\b|no ?deriv|\bND\b|-ND\b)", combined, re.I):
            return False, short, usage, lic_url
        if "gfdl" in combined.lower() and not ALLOWED_LICENSE_RE.search(combined):
            return False, short, usage, lic_url
    m = ALLOWED_LICENSE_RE.search(combined)
    if not m:
        return False, short, usage, lic_url
    # guard against strings like "CC BY-NC" where NC was not separated by word boundary (covered by NC regex above)
    return True, short or usage, usage, lic_url


def map_license_url(label: str, existing: str) -> str:
    if existing:
        return existing
    l = label.lower()
    if "cc0" in l:
        return "https://creativecommons.org/publicdomain/zero/1.0/"
    if "by-sa" in l or "by-sa" in l.replace(" ", "-"):
        m = re.search(r"(\d\.\d)", label)
        v = m.group(1) if m else "4.0"
        return f"https://creativecommons.org/licenses/by-sa/{v}/"
    if "cc by" in l or "cc-by" in l:
        m = re.search(r"(\d\.\d)", label)
        v = m.group(1) if m else "4.0"
        return f"https://creativecommons.org/licenses/by/{v}/"
    return ""


class Enricher:
    def __init__(self, args: argparse.Namespace):
        self.args = args
        pacer = Pacer({
            "wiki-rest": 0.22,
            "commons-api": args.wiki_delay,
            "wikidata-api": args.wiki_delay,
            "inat": args.inat_delay,
            "download": 0.35,
        })
        self.http = Http(pacer)
        self.targets: dict[str, dict[str, Any]] = load_json(TARGETS_PATH, {}).get("targets", {})
        self.state: dict[str, Any] = load_json(STATE_PATH, {"targets": {}})
        if "targets" not in self.state:
            self.state = {"targets": {}}
        self.commons_cache: dict[str, Any] = load_json(COMMONS_CACHE_PATH, {})
        # seed from previously tracked Openverse manifest (keep those images/attributions)
        old_manifest = load_json(MANIFEST_PATH, {"items": []})
        for it in old_manifest.get("items", []):
            eid = it.get("entity_id")
            if eid and eid in self.targets and eid not in self.state["targets"]:
                self.state["targets"][eid] = {"status": "ok", "source": it.get("source_type") or "openverse",
                                              "item": it, "updated_at": now(), "origin": "previous_manifest"}
        self.used_photos: set[str] = set()
        for st in self.state["targets"].values():
            if st.get("status") == "ok":
                sid = (st.get("item") or {}).get("source_photo_id")
                if sid:
                    self.used_photos.add(str(sid))

    # ---------------- Commons metadata ---------------
    def commons_info(self, file_title: str) -> dict[str, Any] | None:
        key = file_title
        if key in self.commons_cache:
            return self.commons_cache[key]
        r = self.http.get("https://commons.wikimedia.org/w/api.php", {
            "action": "query", "format": "json", "titles": file_title, "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata|user", "iiurlwidth": "900",
        }, bucket="commons-api", allow_404=True)
        if r is None or r.status_code != 200:
            self.commons_cache[key] = None
            return None
        try:
            d = r.json()
        except Exception:  # noqa: BLE001
            self.commons_cache[key] = None
            return None
        pages = d.get("query", {}).get("pages", {})
        info = None
        for p in pages.values():
            if "imageinfo" in p and p["imageinfo"]:
                info = p["imageinfo"][0]
                info["_page_title"] = p.get("title")
                break
        self.commons_cache[key] = info
        save_json(COMMONS_CACHE_PATH, self.commons_cache)
        return info

    # ---------------- downloads ---------------
    def download_and_save(self, url: str, eid: str) -> tuple[int, int, str] | None:
        r = self.http.get(url, bucket="download", stream_ret_image=True, tries=4, timeout=70)
        if r is None or r.status_code != 200:
            return None
        data = r.content
        if len(data) > 25 * 1024 * 1024 or len(data) < 1500:
            return None
        try:
            im = Image.open(io.BytesIO(data))
            if getattr(im, "is_animated", False):
                im.seek(0)
            im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
            if im.mode == "RGBA":
                bg = Image.new("RGB", im.size, (255, 255, 255))
                bg.paste(im, mask=im.split()[-1])
                im = bg
            if im.width < 220 or im.height < 160:
                return None
            im.thumbnail((900, 900), Image.LANCZOS)
            OUT_DIR.mkdir(parents=True, exist_ok=True)
            out = OUT_DIR / f"{eid}.jpg"
            im.save(out, "JPEG", quality=86, optimize=True)
            if out.stat().st_size < 7000:
                out.unlink(missing_ok=True)
                return None
            return im.width, im.height, self.rel(out)
        except Exception:  # noqa: BLE001
            return None

    @staticmethod
    def rel(path: Path) -> str:
        return str(path.relative_to(ROOT)).replace("\\", "/")

    # ---------------- iNaturalist ---------------
    def try_inat(self, t: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        reasons: list[str] = []
        q = t.get("inat")
        if not q:
            return None, ["no_taxon_query"]
        eid = t["entity_id"]
        # 1) find the taxon id (exact active name, else top active redirect such as Prunus dulcis → Prunus amygdalus)
        r = self.http.get("https://api.inaturalist.org/v1/taxa", {"q": q, "per_page": "10"}, bucket="inat", allow_404=True)
        taxon = None
        if r is None or r.status_code != 200:
            return None, ["inat_taxa_lookup_failed"]
        try:
            res = [x for x in (r.json().get("results") or []) if x.get("is_active")]
        except Exception:  # noqa: BLE001
            res = []
        expected_genus = " " not in q
        for x in res:
            if (x.get("name") or "").lower() == q.lower() and (not expected_genus or (x.get("rank") or "").lower() == "genus"):
                taxon = x
                break
        if taxon is None and res:
            # choose active result with the same first word (redirected synonym)
            same_genus = [x for x in res if (x.get("name") or "").split()[0].lower() == q.split()[0].lower()]
            if same_genus:
                same_genus.sort(key=lambda x: (-(x.get("observations_count") or 0),
                                               {"species": 0, "genus": 0, "complex": 2, "subspecies": 1}.get((x.get("rank") or "").lower(), 3)))
                taxon = same_genus[0]
        if taxon is None:
            return None, ["inat_taxon_not_found"]
        taxon_id = taxon.get("id")
        taxon_name = taxon.get("name")
        rotate = int(t.get("inat_rotate") or 0)

        # 2) research-grade observations with allowed photo licenses
        r = self.http.get("https://api.inaturalist.org/v1/observations", {
            "taxon_id": str(taxon_id), "photo_license": "cc0,cc-by,cc-by-sa", "quality_grade": "research",
            "photos": "true", "per_page": "30", "order_by": "votes", "order": "desc",
        }, bucket="inat", allow_404=True)
        obs = []
        if r is not None and r.status_code == 200:
            try:
                obs = r.json().get("results") or []
            except Exception:  # noqa: BLE001
                obs = []
        candidates: list[dict[str, Any]] = []
        for o in obs:
            oid = o.get("id")
            user = o.get("user") or {}
            login = user.get("login") or user.get("name") or "iNaturalist contributor"
            for ph in (o.get("photos") or []):
                lc = (ph.get("license_code") or "").lower()
                if lc not in I_NAT_OK:
                    continue
                pid = ph.get("id")
                if pid is not None and str(pid) in self.used_photos:
                    continue
                url_sq = ph.get("url") or ""
                if not url_sq:
                    continue
                candidates.append({
                    "photo_id": pid, "license_code": lc, "attribution": ph.get("attribution") or "",
                    "attribution_name": ph.get("attribution_name"), "url_sq": url_sq,
                    "obs_id": oid, "login": login, "observed_on": o.get("observed_on"),
                    "place": o.get("place_guess"), "obs_taxon": (o.get("taxon") or {}).get("name") or taxon_name,
                    "taxon_id": taxon_id, "taxon_name": taxon_name,
                })
        if not candidates:
            reasons.append("inat_no_research_grade_cc_photo")
            # 3) fallback: taxon default photo (if license allowed)
            dp = taxon.get("default_photo") or {}
            lc = (dp.get("license_code") or "").lower()
            if lc in I_NAT_OK and dp.get("medium_url"):
                photo_id = str(dp.get("id") or f"default-{taxon_id}")
                if photo_id not in self.used_photos:
                    candidates.append({
                        "photo_id": photo_id, "license_code": lc, "attribution": dp.get("attribution") or "",
                        "attribution_name": dp.get("attribution_name"), "url_sq": dp.get("medium_url"),
                        "obs_id": None, "login": dp.get("attribution_name") or "iNaturalist contributor",
                        "observed_on": None, "place": None, "obs_taxon": taxon_name, "taxon_id": taxon_id,
                        "taxon_name": taxon_name, "is_default_photo": True,
                    })
        if not candidates:
            return None, reasons

        # rotate deterministically among available candidates for duplicate taxa (e.g. Phoenix products)
        start = rotate % len(candidates)
        ordered = candidates[start:] + candidates[:start]
        for cand in ordered[:6]:
            url_sq = cand["url_sq"]
            base = re.sub(r"/(square|medium)\.(jpg|jpeg|png)$", "", url_sq)
            ok_dl = None
            for ext in ("jpg", "jpeg"):
                for variant in ("large", "original", "medium"):
                    cand_url = f"{base}/{variant}.{ext}"
                    dl = self.download_and_save(cand_url, eid)
                    if dl:
                        ok_dl = (cand_url, dl)
                        break
                if ok_dl:
                    break
            if not ok_dl:
                reasons.append("inat_download_failed")
                continue
            cand_url, dl = ok_dl
            w, h = dl[0], dl[1]
            lc = cand["license_code"]
            lic_label, lic_url = I_NAT_LICENSE[lc]
            login = cand["login"]
            attribution = f"صورة «{cand['taxon_name']}» بواسطة {login} على iNaturalist — {lic_label} (https://www.inaturalist.org/photos/{cand['photo_id']})"
            if cand.get("obs_id"):
                page_url = f"https://www.inaturalist.org/observations/{cand['obs_id']}"
                ident = "research_grade_inaturalist_community_identification"
                verif = (f"صورة توضيحية مرشحة للعنصر «{t['name_ar']}» من ملاحظة بحثية (Research Grade) على iNaturalist "
                         f"للنوع {cand['taxon_name']}؛ التعريف مجتمعي بحثي وليس تحققاً تصنيفياً مستقلاً من فريق المشروع.")
                conf = 0.8
                review = "metadata_from_inaturalist_api;identity_community_research_grade"
            else:
                page_url = f"https://www.inaturalist.org/taxa/{cand['taxon_id']}"
                ident = "inaturalist_default_taxon_photo_candidate_illustration"
                verif = (f"الصورة الافتراضية لصفحة taxon {cand['taxon_name']} على iNaturalist؛ توضيحية مرشحة للعنصر «{t['name_ar']}» وليست تحققاً تصنيفياً مستقلاً.")
                conf = 0.68
                review = "metadata_from_inaturalist_api;default_taxon_photo"
            item = {
                "image_id": f"img-ext-{eid}", "source_type": "inaturalist", "entity_id": eid,
                "file_path": self.rel(OUT_DIR / f"{eid}.jpg"), "width": w, "height": h,
                "page_number": None, "bbox": None, "crop_method": "resized_to_max_900px_jpeg",
                "source_url": cand_url, "source_page_url": page_url,
                "author": login[:200], "license": lic_label, "license_url": lic_url,
                "attribution_text": attribution, "retrieved_at": now(),
                "scientific_name": t.get("scientific_name"),
                "identification_status": ident, "verification_notes": verif,
                "review_status": review, "publication_status": "publishable", "confidence": conf,
                "role": "illustration",
                "title": f"{cand['taxon_name']} (iNaturalist observation)" if cand.get("obs_id") else f"{cand['taxon_name']} (iNaturalist taxon photo)",
                "provider": "iNaturalist", "source": "iNaturalist",
                "license_code": lc,
                "source_photo_id": str(cand["photo_id"]),
                "inat_observation_id": cand.get("obs_id"), "inat_taxon_id": cand["taxon_id"],
                "inat_taxon_name": cand["taxon_name"], "inat_observer": login,
                "inat_observed_on": cand.get("observed_on"), "inat_place": cand.get("place"),
                "description": " ".join(x for x in [cand.get("obs_taxon"), cand.get("observed_on"), cand.get("place")] if x)[:300],
            }
            self.used_photos.add(str(cand["photo_id"]))
            return item, reasons
        return None, reasons

    # ---------------- Wikipedia / Commons ---------------
    def commons_item_from_file(self, file_title: str, t: dict[str, Any], wiki_article: str, wiki_lang: str,
                               reasons: list[str]) -> dict[str, Any] | None:
        info = self.commons_info(file_title)
        if not info:
            reasons.append(f"commons_missing:{file_title[:60]}")
            return None
        mime = info.get("mime") or ""
        allow_svg = bool(t.get("allow_svg"))
        if mime == "image/svg+xml":
            if not allow_svg:
                reasons.append("svg_rejected_for_photo_target")
                return None
        elif not mime.startswith("image/"):
            reasons.append(f"not_image:{mime}")
            return None
        elif mime not in ("image/jpeg", "image/png", "image/webp", "image/gif", "image/tiff"):
            reasons.append(f"mime_rejected:{mime}")
            return None
        em = info.get("extmetadata") or {}
        ok, lic_short, lic_usage, lic_url = license_ok(em)
        if not ok:
            reasons.append(f"license_rejected:{lic_short or lic_usage or 'none'}".replace(" ", "_"))
            return None
        width, height = int(info.get("width") or 0), int(info.get("height") or 0)
        min_w = int(t.get("min_width") or 400)
        min_h = int(t.get("min_height") or 260)
        if width < min_w or height < min_h:
            reasons.append(f"too_small:{width}x{height}")
            return None
        if mime == "image/svg+xml":
            dl_url = info.get("thumburl") or info.get("url")
        else:
            dl_url = info.get("thumburl") or info.get("url")
            if not dl_url and width > 0:
                dl_url = info.get("url")
        if not dl_url:
            reasons.append("no_download_url")
            return None
        dl = self.download_and_save(dl_url, t["entity_id"])
        if not dl:
            reasons.append("download_failed_or_too_small")
            return None
        w, h, _ = dl
        lic_label = lic_short or lic_usage
        lic_url = map_license_url(lic_label, lic_url)
        artist = clean_text((em.get("Artist") or {}).get("value", ""), 140) or clean_text((em.get("Credit") or {}).get("value", ""), 140) or clean_text(info.get("user"), 80) or "Unknown author (Wikimedia Commons)"
        desc = clean_text((em.get("ImageDescription") or {}).get("value", ""), 260)
        page_title = info.get("_page_title") or file_title
        page_url = info.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{quote(page_title.replace(' ', '_'))}"
        title = page_title[5:] if page_title.startswith("File:") else page_title
        attribution = f"«{title}» by {artist} — {lic_label}. Source: {page_url}"
        is_taxon = bool(t.get("taxon"))
        item = {
            "image_id": f"img-ext-{t['entity_id']}", "source_type": "wikimedia_commons", "entity_id": t["entity_id"],
            "file_path": self.rel(OUT_DIR / f"{t['entity_id']}.jpg"), "width": w, "height": h,
            "page_number": None, "bbox": None, "crop_method": "resized_to_max_900px_jpeg",
            "source_url": dl_url, "source_page_url": page_url,
            "author": artist, "license": lic_label, "license_url": lic_url,
            "attribution_text": attribution, "retrieved_at": now(),
            "scientific_name": t.get("scientific_name"),
            "identification_status": ("encyclopedia_lead_image_candidate" if is_taxon else "illustrative_image_for_entity_topic"),
            "verification_notes": (f"صورة من ويكيبيديا ({wiki_lang}: «{wiki_article}») عبر ويكيميديا كومنز، ترخيصها «{lic_label}» ومسجلة بياناتها كاملة. "
                                   f"توضيحية مرشحة للعنصر «{t['name_ar']}»؛ لم يتحقق فريق المشروع من هوية الكائن المصوّر تصنيفياً."
                                   + ("" if not desc else f" وصف الملف: {desc[:160]}")),
            "review_status": "metadata_from_commons_api;identity_candidate_unreviewed",
            "publication_status": "publishable", "confidence": 0.7 if is_taxon else 0.66, "role": "illustration",
            "title": title, "provider": "Wikimedia Commons", "source": "Wikimedia Commons",
            "description": desc, "credit": clean_text((em.get("Credit") or {}).get("value", ""), 120),
            "license_code": lic_short or lic_usage, "usage_terms": lic_usage,
            "commons_title": page_title, "wiki_article": wiki_article, "wiki_lang": wiki_lang,
            "commons_mime": mime, "source_photo_id": f"commons:{page_title}",
        }
        return item

    def wikidata_p18(self, qid: str, reasons: list[str]) -> str | None:
        r = self.http.get("https://www.wikidata.org/w/api.php", {
            "action": "wbgetclaims", "entity": qid, "property": "P18", "format": "json",
        }, bucket="wikidata-api", allow_404=True)
        if r is None or r.status_code != 200:
            reasons.append("wikidata_p18_lookup_failed")
            return None
        try:
            claims = (r.json().get("claims") or {}).get("P18") or []
            for c in claims:
                v = ((c.get("mainsnak") or {}).get("datavalue") or {}).get("value")
                if isinstance(v, str) and v.strip():
                    return "File:" + v.strip()
        except Exception:  # noqa: BLE001
            pass
        reasons.append("wikidata_p18_missing")
        return None

    def try_wiki(self, t: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        reasons: list[str] = []
        if t.get("commons_file"):
            item = self.commons_item_from_file(t["commons_file"], t, "Commons file (curated)", "commons", reasons)
            if item:
                return item, reasons
        candidates: list[tuple[str, str]] = []
        if t.get("wiki_en"):
            candidates.append(("en", t["wiki_en"]))
        if t.get("wiki_ar"):
            candidates.append(("ar", t["wiki_ar"]))
        qids: list[str] = []
        for lang, title in candidates:
            slug = quote(title.replace(" ", "_"), safe="")
            r = self.http.get(f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{slug}", bucket="wiki-rest", allow_404=True)
            if r is None:
                reasons.append(f"wiki_{lang}_error")
                continue
            if r.status_code == 404:
                reasons.append(f"wiki_{lang}_404:{title[:50]}")
                continue
            if r.status_code != 200:
                reasons.append(f"wiki_{lang}_http_{r.status_code}")
                continue
            try:
                d = r.json()
            except Exception:  # noqa: BLE001
                reasons.append(f"wiki_{lang}_bad_json")
                continue
            if d.get("type") == "disambiguation":
                reasons.append(f"wiki_{lang}_disambiguation")
                continue
            qid = d.get("wikibase_item")
            if qid:
                qids.append(qid)
            # media-list has the exact lead file title; summary has the original image URL
            file_title = None
            src = (d.get("originalimage") or {}).get("source") or (d.get("thumbnail") or {}).get("source")
            if src:
                file_title = extract_commons_file(src)
            if not file_title:
                ml = self.http.get(f"https://{lang}.wikipedia.org/api/rest_v1/page/media-list/{slug}", bucket="wiki-rest", allow_404=True)
                if ml is not None and ml.status_code == 200:
                    try:
                        items = ml.json().get("items") or []
                        lead = next((x for x in items if x.get("leadImage") and x.get("title")), None)
                        if lead:
                            ft = lead["title"]
                            if ft.startswith("File:"):
                                file_title = ft
                    except Exception:  # noqa: BLE001
                        pass
            if not file_title:
                reasons.append(f"wiki_{lang}_no_commons_lead_image")
                continue
            art_title = d.get("title") or title
            item = self.commons_item_from_file(file_title, t, art_title, lang, reasons)
            if item:
                return item, reasons
        # P18 fallback from Wikidata when a page exists but has no usable lead image
        for qid in qids[:2]:
            ft = self.wikidata_p18(qid, reasons)
            if ft:
                item = self.commons_item_from_file(ft, t, f"Wikidata:{qid}", "wikidata", reasons)
                if item:
                    item["verification_notes"] += " (عبر خاصية P18 في Wikidata)."
                    item["wikidata_qid"] = qid
                    return item, reasons
        return None, reasons

    # ---------------- per-target orchestration ---------------
    def run_target(self, eid: str, t: dict[str, Any]) -> dict[str, Any]:
        attempts: list[dict[str, Any]] = []
        order = ["inat", "wiki"] if t.get("prefer") == "inat" else ["wiki", "inat"]
        for source in order:
            if source == "inat" and not t.get("inat"):
                continue
            if source == "inat":
                item, reasons = self.try_inat(t)
            else:
                item, reasons = self.try_wiki(t)
            attempts.append({"source": source, "ok": bool(item), "reasons": reasons[:12]})
            if item:
                return {"status": "ok", "source": item["source_type"], "item": item, "attempts": attempts, "updated_at": now()}
        return {"status": "no_image", "source": None, "item": None, "attempts": attempts, "updated_at": now()}

    def run(self) -> int:
        args = self.args
        only = {x.strip() for x in (args.only or "").split(",") if x.strip()}
        todo: list[tuple[str, dict[str, Any]]] = []
        for eid, t in self.targets.items():
            if only and eid not in only:
                continue
            st = self.state["targets"].get(eid)
            if st and st.get("status") == "ok" and not args.force:
                f = ROOT / (st.get("item") or {}).get("file_path", "")
                if f.exists():
                    continue
            todo.append((eid, t))
        if args.limit:
            todo = todo[: args.limit]
        print(f"targets={len(self.targets)} | to process={len(todo)} | existing ok={sum(1 for s in self.state['targets'].values() if s.get('status') == 'ok')}", flush=True)
        processed = 0
        for i, (eid, t) in enumerate(todo, 1):
            print(f"[{i}/{len(todo)}] {eid} ({t.get('entity_type')}) wiki={t.get('wiki_en')} inat={t.get('inat')}", flush=True)
            try:
                st = self.run_target(eid, t)
            except Exception as e:  # noqa: BLE001
                st = {"status": "error", "source": None, "item": None, "attempts": [], "error": f"{type(e).__name__}: {e}", "updated_at": now()}
                print(f"    [err] {e}", file=sys.stderr)
            self.state["targets"][eid] = st
            if st["status"] == "ok":
                it = st["item"]
                print(f"    [ok:{st['source']}] {it.get('title','')[:60]} | {it.get('license')} | {it.get('author','')[:40]}", flush=True)
            else:
                reasons = [r for a in st.get("attempts", []) for r in a.get("reasons", [])]
                print(f"    [{st['status']}] {', '.join(reasons[:5])}", flush=True)
            processed += 1
            if processed % 8 == 0 or processed == len(todo):
                save_json(STATE_PATH, self.state)
                self.write_manifest()
        save_json(STATE_PATH, self.state)
        self.write_manifest()
        print(f"done: processed={processed} | requests={self.http.stats['requests']} | 429_retries={self.http.stats['retries_429']}", flush=True)
        return 0

    def write_manifest(self) -> None:
        items: list[dict[str, Any]] = []
        errors: list[dict[str, Any]] = []
        by_source: dict[str, int] = {}
        for eid, t in self.targets.items():
            st = self.state["targets"].get(eid)
            if not st:
                continue
            if st.get("status") == "ok" and st.get("item"):
                it = st["item"]
                # keep only publishable items that carry full license metadata and exist on disk
                if it.get("publication_status") == "publishable" and (ROOT / it.get("file_path", "")).exists():
                    items.append(it)
                    by_source[it.get("source_type") or "?"] = by_source.get(it.get("source_type") or "?", 0) + 1
                else:
                    errors.append({"entity_id": eid, "error": "item_missing_file_or_metadata"})
            else:
                reasons = [r for a in st.get("attempts", []) for r in a.get("reasons", [])]
                errors.append({"entity_id": eid, "error": st.get("error") or "no_reusable_image_found", "reasons": reasons[:8]})
        doc = {
            "generated_at": now(),
            "source": "Wikimedia Commons via Wikipedia lead images + iNaturalist research-grade observations (CC0/CC BY/CC BY-SA) + retained Openverse items",
            "source_note": "كل صورة تحمل ترخيصاً حراً (CC0/Public Domain/CC BY/CC BY-SA) ومؤلفاً وصفحة مصدر؛ رُفضت تراخيص NC/ND/GFDL-only وملفات الويكي المحلية. الهوية توضيحية مرشحة وليست تحققاً تصنيفياً مستقلاً.",
            "targets": len(self.targets),
            "downloaded": len(items),
            "by_source": by_source,
            "errors": errors,
            "errors_count": len(errors),
            "items": items,
        }
        save_json(MANIFEST_PATH, doc)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--wiki-delay", type=float, default=1.5)
    ap.add_argument("--inat-delay", type=float, default=0.8)
    args = ap.parse_args()
    return Enricher(args).run()


if __name__ == "__main__":
    raise SystemExit(main())
