#!/usr/bin/env python3
"""Verify every candidate scientific name against external open taxonomic / chemical databases.

Sources (all free, no API key, no paid cloud service):
  * GBIF species/match + GBIF Backbone species search — https://api.gbif.org (CC BY 4.0 data)
  * iNaturalist taxa API — https://api.inaturalist.org (cross-check that a name is in active use)
  * PubChem PUG REST — https://pubchem.ncbi.nlm.nih.gov (mineral / chemical identities)

The verification here answers a narrow question: *does this Latin name resolve to an accepted or
validly published taxon / chemical identity, and what is its accepted name, family and rank?*
It does NOT prove that the historical Arabic name in the book refers to that taxon — that
identification remains a curated hypothesis recorded in `scientific_name_status`.

Outputs:
  data/knowledge/taxonomy_verification.json  (full results, one item per entity)
  docs/taxonomy-verification.md              (human-readable Arabic report)
  data/knowledge/taxonomy_api_cache.json     (raw API cache, resumable; local only)

Usage: python scripts/verify_taxonomy.py [--only entity_id,...] [--force] [--sleep 0.6]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pmkb import config  # noqa: E402

UA = "PropheticMedicineKB/0.2 (open-source Arabic medical heritage dataset; research use)"
GBIF = "https://api.gbif.org/v1"
INAT = "https://api.inaturalist.org/v1"
PUBCHEM = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
BACKBONE = "d7dddbf4-2cf0-4f39-9b2a-bb099caae36c"  # GBIF Backbone Taxonomy dataset key

# Entities whose "scientific_name" is a chemical / mineral identity rather than a taxon.
CHEMICALS: dict[str, dict[str, str]] = {
    "salt": {"query": "sodium chloride", "label_ar": "كلوريد الصوديوم", "note": "الاسم العلمي هنا صيغة كيميائية (NaCl) لا اسم تصنيفي."},
    "silver": {"query": "silver", "label_ar": "الفضة (عنصر)", "note": "عنصر كيميائي (Ag)."},
    "gold": {"query": "gold", "label_ar": "الذهب (عنصر)", "note": "عنصر كيميائي (Au)."},
    "antimony": {"query": "antimony trisulfide", "label_ar": "كبريتيد الإثمد الثلاثي (الستبنيت)", "note": "معدن/مركب كيميائي (Sb2S3)؛ الستبنيت هو الخام الطبيعي."},
    "lime": {"query": "calcium hydroxide", "label_ar": "هيدروكسيد الكالسيوم", "note": "مركب كيميائي (Ca(OH)2)؛ «النورة» في كتب الطب القديم."},
}

ANIMAL_GENERA = {"Apis", "Ovis", "Capra", "Bos", "Camelus", "Gallus", "Columba", "Schistocerca", "Musca", "Uromastyx"}
FUNGI_GENERA = {"Terfezia"}

# Derived products: the scientific name identifies the source organism, not the product itself.
DERIVED_NOTE_TYPES = {"food", "oil", "beverage"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class CachedClient:
    def __init__(self, cache_path: Path, sleep: float):
        self.cache_path = cache_path
        self.sleep = sleep
        self.cache: dict[str, Any] = {}
        if cache_path.exists():
            try:
                self.cache = json.loads(cache_path.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                self.cache = {}
        self._dirty = 0

    def save(self, force: bool = False) -> None:
        if self._dirty or force:
            self.cache_path.write_text(json.dumps(self.cache, ensure_ascii=False, indent=1), encoding="utf-8")
            self._dirty = 0

    def get_json(self, url: str, params: dict[str, Any] | None = None, *, cache_key: str | None = None,
                 allow_404: bool = False, tries: int = 4) -> dict[str, Any] | None:
        key = cache_key or (url + "?" + "&".join(f"{k}={params[k]}" for k in sorted(params or {})))
        if key in self.cache:
            return self.cache[key]
        last_err: str | None = None
        for attempt in range(tries):
            try:
                r = requests.get(url, params=params, headers={"User-Agent": UA}, timeout=35)
                if r.status_code == 404 and allow_404:
                    self.cache[key] = {"_status": 404}
                    self._dirty += 1
                    return self.cache[key]
                if r.status_code == 429:
                    wait = float(r.headers.get("Retry-After") or 0) or (4 + attempt * 6)
                    print(f"  [429] waiting {min(wait, 40):.0f}s ...", file=sys.stderr)
                    time.sleep(min(wait, 40))
                    continue
                r.raise_for_status()
                data = r.json()
                self.cache[key] = data
                self._dirty += 1
                if self.sleep:
                    time.sleep(self.sleep)
                return data
            except Exception as e:  # noqa: BLE001
                last_err = f"{type(e).__name__}: {e}"
                time.sleep(1.5 * (attempt + 1))
        print(f"  [warn] request failed: {url} params={params} err={last_err}", file=sys.stderr)
        return None


def expected_kingdom(query: str) -> str | None:
    genus = query.split()[0] if query.split() else query
    if genus in ANIMAL_GENERA:
        return "Animalia"
    if genus in FUNGI_GENERA:
        return "Fungi"
    return "Plantae"


def split_taxon_queries(raw: str) -> list[dict[str, Any]]:
    """Turn a curated scientific-name string into one or more resolvable queries."""
    base = re.sub(r"\s*\([^)]*\)", "", raw).strip()
    has_spp = bool(re.search(r"\bspp\.?", base))
    parts = [p.strip() for p in base.split("/") if p.strip()]
    out: list[dict[str, Any]] = []
    for p in parts:
        q = re.sub(r"\bspp\.?", "", p)
        q = re.sub(r"\s+", " ", q).strip(" ,;")
        if not q:
            continue
        words = q.split()
        rank = "GENUS" if (len(words) == 1 and (has_spp or len(parts) > 1)) else None
        out.append({"query": q, "rank": rank, "kingdom": expected_kingdom(q)})
    return out


def _gbif_taxon_summary(d: dict[str, Any] | None) -> dict[str, Any] | None:
    if not d or d.get("_status") == 404:
        return None
    keys = ["usageKey", "acceptedUsageKey", "scientificName", "canonicalName", "rank", "status", "confidence",
            "matchType", "kingdom", "phylum", "class", "order", "family", "genus", "species", "synonym",
            "accordingTo", "datasetKey", "note"]
    out = {k: d.get(k) for k in keys if k in d}
    return out


RANK_PRIORITY = {"species": 0, "subspecies": 1, "variety": 2, "form": 3, "hybrid": 4, "complex": 5, "genus": 0, "family": 2}


def _inat_summary(t: dict[str, Any]) -> dict[str, Any]:
    photo = t.get("default_photo") or {}
    return {
        "id": t.get("id"), "name": t.get("name"), "rank": t.get("rank"), "is_active": bool(t.get("is_active")),
        "observations_count": t.get("observations_count"), "common_name": t.get("preferred_common_name"),
        "iconic_taxon_name": t.get("iconic_taxon_name"), "parent_id": t.get("parent_id"),
        "default_photo_license": photo.get("license_code"),
        "source_url": f"https://www.inaturalist.org/taxa/{t.get('id')}" if t.get("id") else None,
    }


def _inat_lookup(client: CachedClient, query: str, rank: str | None) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Return (exact active taxon, top active result) from iNaturalist for `query`.

    iNaturalist may use a different accepted name than the queried one (e.g. Prunus dulcis →
    Prunus amygdalus, Lens culinaris → Vicia lens); `top` preserves that cross-check signal.
    """
    data = client.get_json(f"{INAT}/taxa", {"q": query, "per_page": "12", "locale": "en"},
                           cache_key=f"inat:taxa:{query}", allow_404=True)
    if not data:
        return None, None
    target = query.lower()
    expected_rank = (rank or ("genus" if len(query.split()) == 1 else "species")).lower()
    active = [t for t in (data.get("results") or []) if t.get("is_active")]

    def rank_ok(t: dict[str, Any]) -> bool:
        r = (t.get("rank") or "").lower()
        if r == expected_rank:
            return True
        # single-word genus queries: accept genus only; species queries accept infraspecific ranks too
        if expected_rank == "species" and r in ("subspecies", "variety", "form"):
            return True
        return False

    exact = [t for t in active if (t.get("name") or "").lower() == target and rank_ok(t)]
    if not exact:
        exact = [t for t in active if (t.get("name") or "").lower() == target]
    exact.sort(key=lambda t: (0 if (t.get("rank") or "").lower() == expected_rank else 1,
                              RANK_PRIORITY.get((t.get("rank") or "").lower(), 9),
                              -(t.get("observations_count") or 0)))
    top = None
    if active:
        top = sorted(active, key=lambda t: (-(t.get("observations_count") or 0),
                                            RANK_PRIORITY.get((t.get("rank") or "").lower(), 9)))[0]
    return (_inat_summary(exact[0]) if exact else None, _inat_summary(top) if top else None)


def verify_taxon_query(client: CachedClient, q: str, rank: str | None, kingdom: str | None) -> dict[str, Any]:
    """Resolve one Latin name via GBIF (+ backbone search fallback) and cross-check iNaturalist."""
    params: dict[str, Any] = {"name": q, "verbose": "true"}
    if rank:
        params["rank"] = rank
    if kingdom:
        params["kingdom"] = kingdom
    m = client.get_json(f"{GBIF}/species/match", params, cache_key=f"gbif:match:{q}:{rank}:{kingdom}", allow_404=True)
    gb = _gbif_taxon_summary(m)
    status = (gb or {}).get("status")
    match_type = (gb or {}).get("matchType")
    resolved: dict[str, Any] = {
        "query": q, "requested_rank": rank, "expected_kingdom": kingdom,
        "gbif_match": gb,
        "gbif_accepted_record": None, "gbif_backbone_search_record": None, "inat": None,
        "accepted_name": None, "canonical_name": None, "rank_resolved": None, "family": None, "genus": None,
        "kingdom_resolved": None, "result": "not_found", "notes": [],
    }
    inat_exact, inat_top = _inat_lookup(client, q, rank)
    resolved["inat"] = inat_exact
    resolved["inat_top"] = inat_top

    def apply_record(rec: dict[str, Any]) -> None:
        resolved["accepted_name"] = rec.get("scientificName") or rec.get("canonicalName")
        resolved["canonical_name"] = rec.get("canonicalName")
        resolved["rank_resolved"] = rec.get("rank")
        resolved["family"] = rec.get("family")
        resolved["genus"] = rec.get("genus")
        resolved["kingdom_resolved"] = rec.get("kingdom")

    # 1) direct accepted / synonym match from GBIF species/match
    if gb and match_type in ("EXACT",) and status == "ACCEPTED":
        apply_record(gb)
        resolved["result"] = "verified_genus" if (gb.get("rank") == "GENUS") else "verified_accepted"
        # sanity: a single-word query expecting a species but resolved only to genus is suspicious
        if gb.get("rank") == "GENUS" and not rank and len(q.split()) > 1:
            resolved["result"] = "needs_review"
            resolved["notes"].append("أعاد GBIF رتبة جنس بدل النوع المطلوب.")
    elif gb and match_type in ("EXACT",) and status == "SYNONYM" and gb.get("acceptedUsageKey"):
        acc = client.get_json(f"{GBIF}/species/{gb['acceptedUsageKey']}", cache_key=f"gbif:species:{gb['acceptedUsageKey']}", allow_404=True)
        if acc and acc.get("_status") != 404:
            resolved["gbif_accepted_record"] = _gbif_taxon_summary(acc)
            apply_record(acc)
        else:
            apply_record(gb)
        resolved["result"] = "verified_synonym"
        resolved["notes"].append(
            f"الاسم «{q}» مرادف (synonym) في تصنيف GBIF Backbone، والاسم المقبول هو «{resolved['accepted_name']}».")
    elif gb and match_type == "EXACT" and status == "DOUBTFUL":
        apply_record(gb)
        resolved["result"] = "gbif_doubtful"
    elif gb and match_type == "HIGHERRANK" and rank is None and len(q.split()) > 1:
        # species query that only resolved to genus — try exact species search in the GBIF backbone
        res = client.get_json(f"{GBIF}/species/search", {
            "q": q, "rank": "SPECIES", "kingdom": kingdom or "Plantae", "datasetKey": BACKBONE, "limit": "24",
        }, cache_key=f"gbif:search:{q}:{kingdom}", allow_404=True)
        exact = [r for r in (res or {}).get("results", []) if (r.get("canonicalName") or "").lower() == q.lower()]
        if exact:
            accepted = [r for r in exact if r.get("taxonomicStatus") == "ACCEPTED"]
            pick = accepted[0] if accepted else None
            if pick is None:
                # several homotypic records may exist; prefer the accepted name also used by iNaturalist
                top_name = ((inat_top or {}).get("name") or "").lower()
                for r in exact:
                    if top_name and (r.get("accepted") or "").lower().startswith(top_name):
                        pick = r
                        break
                if pick is None:
                    pick = exact[0]
            resolved["gbif_backbone_search_record"] = {
                k: pick.get(k) for k in ["key", "canonicalName", "scientificName", "taxonomicStatus", "rank", "acceptedKey",
                                         "accepted", "genus", "species", "family", "kingdom"] if k in pick
            }
            resolved["canonical_name"] = pick.get("canonicalName")
            resolved["rank_resolved"] = pick.get("rank")
            resolved["family"] = pick.get("family")
            resolved["genus"] = pick.get("genus")
            resolved["kingdom_resolved"] = pick.get("kingdom") or kingdom
            resolved["accepted_name"] = pick.get("accepted") or pick.get("scientificName")
            resolved["result"] = "verified_accepted_backbone_search" if pick.get("taxonomicStatus") == "ACCEPTED" else "verified_synonym_backbone_search"
            if pick.get("taxonomicStatus") != "ACCEPTED":
                resolved["notes"].append(
                    f"الاسم «{q}» موجود في GBIF Backbone لكنه مرادف حسب السجل المختار؛ الاسم المقبول في GBIF: «{pick.get('accepted')}».")
        else:
            resolved["result"] = "needs_review"
            resolved["notes"].append("طابق GBIF الجنس فقط ولم يُعثر على سجل نوع مطابق في الـ Backbone.")
    elif gb and match_type == "NONE":
        resolved["result"] = "not_found"
    elif gb:
        resolved["result"] = "needs_review"
        if match_type or status:
            resolved["notes"].append(f"نتيجة GBIF غير حاسمة: matchType={match_type}, status={status}.")

    # 2) iNaturalist cross-check (exact name, active taxon; top result may carry a different accepted name)
    inat = inat_exact

    # 3) reconcile
    if inat and inat.get("is_active"):
        if resolved["result"] in ("verified_accepted", "verified_genus", "verified_synonym"):
            resolved["notes"].append("يؤكد iNaturalist أن الاسم مستخدم وفعال (active taxon) ويطابق الرتبة.")
            if resolved["result"] == "verified_synonym" and inat.get("name", "").lower() == q.lower():
                resolved["notes"].append("iNaturalist يستخدم الاسم الأصلي اسماً مقبولاً بينما يعتبره GBIF مرادفاً؛ الاختلاف اختلاف تصنيفات لا خطأ.")
        elif resolved["result"] == "gbif_doubtful":
            resolved["result"] = "verified_name_in_use"
            resolved["notes"].append(
                "GBIF Backbone يوسم هذا الاسم بحالة DOUBTFUL (مشكلة تصنيفية في الـ Backbone)، بينما iNaturalist يصنفه taxon فعالاً مطابقاً؛ يُعتمد الاسم مع هذا التحفظ.")
        elif resolved["result"] in ("not_found", "needs_review"):
            if resolved["canonical_name"] is None:
                resolved["canonical_name"] = inat.get("name")
                resolved["rank_resolved"] = (inat.get("rank") or "").upper() or None
                resolved["accepted_name"] = inat.get("name")
            resolved["result"] = "verified_inat_only"
            resolved["notes"].append("لم يطابق GBIF الاسم، لكن iNaturalist يضم taxon فعالاً بهذا الاسم المطابق؛ يحتاج تحققاً إضافياً.")
    elif inat and not inat.get("is_active"):
        resolved["notes"].append("يوجد في iNaturalist taxon بهذا الاسم لكنه غير فعال (inactive).")

    # iNaturalist may redirect to the accepted name (e.g. Prunus dulcis → Prunus amygdalus, Lens culinaris → Vicia lens)
    if inat is None and inat_top and inat_top.get("is_active") and resolved["result"] in (
            "verified_accepted", "verified_genus", "verified_synonym"):
        top_name = (inat_top.get("name") or "").lower()
        acc_name = (resolved.get("accepted_name") or "").lower()
        if top_name and acc_name.startswith(top_name):
            resolved["notes"].append(
                f"iNaturalist يعتمد الاسم المقبول نفسه «{inat_top.get('name')}» (اسم taxon: {inat_top.get('source_url')}).")

    if resolved["result"] == "verified_accepted_backbone_search":
        resolved["result"] = "verified_accepted"
        resolved["notes"].append("طابق GBIF الجنس فقط، ثم أُكد النوع بالبحث المباشر في GBIF Backbone (سجل مقبول).")
    if resolved["result"] == "verified_synonym_backbone_search":
        resolved["result"] = "verified_synonym"

    return resolved


def verify_chemical(client: CachedClient, eid: str, spec: dict[str, str]) -> dict[str, Any]:
    q = spec["query"]
    url = f"{PUBCHEM}/compound/name/{requests.utils.quote(q)}/property/MolecularFormula,MolecularWeight,Title,IUPACName/JSON"
    data = client.get_json(url, cache_key=f"pubchem:{q}", allow_404=True)
    props: dict[str, Any] | None = None
    if isinstance(data, dict) and data.get("PropertyTable", {}).get("Properties"):
        p = data["PropertyTable"]["Properties"][0]
        props = {"cid": p.get("CID"), "molecular_formula": p.get("MolecularFormula"), "molecular_weight": p.get("MolecularWeight"),
                 "title": p.get("Title"), "iupac_name": p.get("IUPACName")}
    ok = bool(props and props.get("cid") and props.get("molecular_formula"))
    return {
        "query": q, "requested_rank": None, "expected_kingdom": None,
        "gbif_match": None, "gbif_accepted_record": None, "gbif_backbone_search_record": None, "inat": None,
        "accepted_name": (props or {}).get("title") or q,
        "canonical_name": (props or {}).get("iupac_name") or (props or {}).get("title") or q,
        "rank_resolved": "chemical", "family": None, "genus": None, "kingdom_resolved": None,
        "pubchem": props,
        "source_url": f"https://pubchem.ncbi.nlm.nih.gov/compound/{props['cid']}" if ok else None,
        "result": "verified_chemical_identity" if ok else "needs_review",
        "notes": [spec.get("note", ""), f"تحقق عبر PubChem: {spec.get('label_ar', q)}."],
    }


def _overall_status(results: list[dict[str, Any]]) -> str:
    statuses = [r["result"] for r in results]
    if len(statuses) == 1:
        return statuses[0]
    good = {"verified_accepted", "verified_genus", "verified_synonym", "verified_name_in_use", "verified_accepted_backbone_search"}
    if all(s in good for s in statuses):
        return "verified_multi_candidate"
    if any(s in good for s in statuses):
        return "partially_verified"
    return "needs_review"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true", help="ignore the raw API cache and query again")
    ap.add_argument("--sleep", type=float, default=0.55)
    args = ap.parse_args()
    only = {x.strip() for x in args.only.split(",") if x.strip()}

    kdir = ROOT / "data" / "knowledge"
    cache_path = kdir / "taxonomy_api_cache.json"
    out_path = kdir / "taxonomy_verification.json"
    if args.force and cache_path.exists():
        cache_path.unlink()
    client = CachedClient(cache_path, args.sleep)

    ents = json.loads((kdir / "entities.json").read_text(encoding="utf-8"))["entities"]
    targets = [e for e in ents if e.get("scientific_name")]
    items: list[dict[str, Any]] = []
    previous: dict[str, dict[str, Any]] = {}
    if out_path.exists():
        try:
            previous = {it["entity_id"]: it for it in json.loads(out_path.read_text(encoding="utf-8")).get("items", [])}
        except Exception:  # noqa: BLE001
            previous = {}

    for i, e in enumerate(targets, 1):
        eid = e["entity_id"]
        if only and eid not in only:
            if eid in previous:
                items.append(previous[eid])
            continue
        raw = (e.get("scientific_name") or "").strip()
        print(f"[{i}/{len(targets)}] {eid}: {raw}", flush=True)
        if eid in CHEMICALS:
            res = verify_chemical(client, eid, CHEMICALS[eid])
            results = [res]
            vtype = "chemical"
        else:
            qs = split_taxon_queries(raw)
            results = [verify_taxon_query(client, q["query"], q["rank"], q["kingdom"]) for q in qs]
            vtype = "taxon" if len(results) == 1 else "taxon_multi_candidate"
            if eid == "ajwa":
                results[0]["notes"].append("الصنف «Ajwa» (العجوة) صنف زراعي من Phoenix dactylifera؛ التحقق شمل النوع النباتي دون تمييز الصنف.")
            if e.get("scientific_name_status") == "uncertain":
                results[0]["notes"].append("حالة التعريف في المعجم «uncertain»: التحقق أدناه يخص الاسم اللاتيني فقط ولا يثبت أن المقصود التاريخي هو هذا النوع.")
        if vtype == "taxon" and e.get("entity_type") in DERIVED_NOTE_TYPES:
            results[0]["notes"].append("الاسم العلمي يشير إلى الكائن المصدر (النبات/الحيوان) وليس إلى المنتج الغذائي نفسه.")
        overall = _overall_status(results)
        if vtype == "chemical":
            accepted = results[0]["accepted_name"]
        elif len(results) == 1:
            accepted = results[0].get("accepted_name")
        else:
            accepted = " / ".join(r.get("accepted_name") or r["query"] for r in results)
        first = results[0]
        item = {
            "entity_id": eid,
            "name_ar": e.get("name_ar"),
            "entity_type": e.get("entity_type"),
            "scientific_name_raw": raw,
            "identification_status_in_lexicon": e.get("scientific_name_status"),
            "verification_type": vtype,
            "verification_status": overall,
            "accepted_name": accepted,
            "canonical_name": first.get("canonical_name") if len(results) == 1 else " | ".join(
                f"{r['query']} → {r.get('canonical_name') or r.get('accepted_name') or '—'}" for r in results),
            "rank": first.get("rank_resolved") if len(results) == 1 else "MULTI",
            "kingdom": first.get("kingdom_resolved") if len(results) == 1 else " | ".join(
                str(r.get("kingdom_resolved") or "—") for r in results),
            "family": first.get("family") if len(results) == 1 else " | ".join(
                str(r.get("family") or "—") for r in results),
            "genus": first.get("genus") if len(results) == 1 else " | ".join(
                str(r.get("genus") or "—") for r in results),
            "gbif": first.get("gbif_match") if len(results) == 1 else [r.get("gbif_match") for r in results],
            "inat": (first.get("inat") or first.get("inat_top")) if len(results) == 1 else [
                (r.get("inat") or r.get("inat_top")) for r in results],
            "inat_match_type": ("exact" if first.get("inat") else ("accepted_name_redirect" if first.get("inat_top") else None)) if len(results) == 1 else "per_candidate",
            "pubchem": first.get("pubchem") if vtype == "chemical" else None,
            "results": results,
            "sources": (["PubChem PUG REST (https://pubchem.ncbi.nlm.nih.gov)"] if vtype == "chemical"
                        else ["GBIF Backbone Taxonomy (https://www.gbif.org/developer/species)",
                              "iNaturalist taxa API (https://api.inaturalist.org/v1/taxa)"]),
            "verified_at": _now(),
            "notes": " ".join(n for r in results for n in r.get("notes", []) if n).strip(),
            "release_status": "public",
        }
        items.append(item)

    # stable order = entities order
    order = {e["entity_id"]: n for n, e in enumerate(ents)}
    items.sort(key=lambda x: order.get(x["entity_id"], 9999))
    summary: dict[str, Any] = {}
    for it in items:
        summary[it["verification_status"]] = summary.get(it["verification_status"], 0) + 1
    status_labels = {
        "verified_accepted": "اسم مقبول مطابق (GBIF + iNaturalist)",
        "verified_genus": "جنس متحقق منه (استخدام على مستوى الجنس)",
        "verified_synonym": "اسم مرادف وله اسم مقبول مسجل",
        "verified_name_in_use": "الاسم مستخدم وفعال (تحفظ على وسم GBIF)",
        "verified_multi_candidate": "عدة أسماء مرشحة لكلٍ منها تحقق",
        "verified_chemical_identity": "هوية كيميائية/معدنية متحققة (PubChem)",
        "verified_inat_only": "موجود في iNaturalist فقط",
        "partially_verified": "تحقق جزئي لبعض المرشحين",
        "needs_review": "يحتاج مراجعة بشرية",
        "not_found": "لم يُعثر عليه",
    }
    out = {
        "generated_at": _now(),
        "method": "GBIF species/match + GBIF Backbone species search (taxa) · iNaturalist taxa API cross-check (taxa) · PubChem PUG REST (chemicals/minerals)",
        "scope_note": "التحقق يثبت وجود الاسم اللاتيني وحالته التصنيفية/الكيميائية في قواعد خارجية مفتوحة. لا يثبت أن الاسم العربي التاريخي في الكتاب يعادل هذا النوع؛ حالة التعريف في المعجم (scientific_name_status) تبقى تقدير المشروع.",
        "total": len(items),
        "summary": summary,
        "status_labels": {k: status_labels.get(k, k) for k in summary},
        "items": items,
    }
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    client.save()

    # markdown report (public-safe facts only)
    lines: list[str] = []
    lines.append("# التحقق من الأسماء العلمية (مُوَلَّد آلياً من `data/knowledge/taxonomy_verification.json`)\n")
    lines.append(f"تاريخ التحقق: {out['generated_at']}  ")
    lines.append("المصادر: GBIF Backbone Taxonomy (https://www.gbif.org) · iNaturalist taxa API (https://api.inaturalist.org) · PubChem PUG REST (https://pubchem.ncbi.nlm.nih.gov)\n")
    lines.append("> **ماذا يثبت هذا التحقق؟** يثبت أن الاسم اللاتيني/الكيميائي المستخدم في المعجم موجود في قواعد تصنيفية/كيميائية مفتوحة، وما اسمه المقبول ورتبته وعائلته. **لا يثبت** أن الاسم العربي التاريخي في الكتاب يعادل هذا النوع بعينه؛ ذلك تقدير علمي مسجل في `scientific_name_status` في المعجم (commonly_identified / genus_level / uncertain).\n")
    lines.append("## الملخص\n")
    lines.append("| حالة التحقق | العدد | المعنى |\n|---|---|---|")
    for k, v in sorted(summary.items(), key=lambda kv: -kv[1]):
        lines.append(f"| `{k}` | {v} | {status_labels.get(k, k)} |")
    lines.append(f"| **الإجمالي** | **{len(items)}** | كل العناصر التي لها اسم علمي في المعجم |\n")
    lines.append("## النتائج التفصيلية\n")
    lines.append("| العنصر | الاسم في المعجم | حالة التعريف | الاسم المقبول / المتحقق | الرتبة | العائلة | حالة التحقق | GBIF | iNaturalist | PubChem |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for it in items:
        raw = it["scientific_name_raw"] or ""
        accepted = (it.get("accepted_name") or "—").replace("|", "/")
        family = (it.get("family") or "—").replace("|", "/")
        rank = it.get("rank") or "—"
        g = it.get("gbif")
        if isinstance(g, dict):
            gs = f"{g.get('matchType') or '—'} / {g.get('status') or '—'} ({g.get('confidence', '—')})"
        else:
            gs = "—"
        inat = it.get("inat")
        if isinstance(inat, dict):
            ins = f"[{inat.get('name')}]({inat.get('source_url')}) ({'active' if inat.get('is_active') else 'inactive'})"
        else:
            ins = "—"
        pc = it.get("pubchem")
        pcs = f"CID [{pc.get('cid')}](https://pubchem.ncbi.nlm.nih.gov/compound/{pc.get('cid')}) · {pc.get('molecular_formula')}" if isinstance(pc, dict) and pc.get("cid") else "—"
        lines.append(f"| `{it['entity_id']}` — {it['name_ar']} | {raw} | {it.get('identification_status_in_lexicon')} | {accepted} | {rank} | {family} | `{it['verification_status']}` | {gs} | {ins} | {pcs} |")
    lines.append("\n## ملاحظات وحدود\n")
    lines.append("- `scientific_name_status` في المعجم = درجة ثقة المشروع في أن الاسم العربي التاريخي يدل على هذا النوع؛ أما `verification_status` هنا = هل الاسم اللاتيني/الكيميائي نفسه صحيح ومسجل خارجياً. لا يلزم من صحة الاسم اللاتيني صحة التعيين التاريخي (مثال: «الشبرم» و«الخردل» و«القرع»).")
    lines.append("- الاختلافات التصنيفية بين GBIF وiNaturalist (مثل اعتبار GBIF لـ Prunus dulcis مرادفاً لـ Prunus amygdalus أو وسم جنس Euphorbia/Artemisia بـ DOUBTFUL) مسجلة في `notes` لكل عنصر ولا تُخفى.")
    lines.append("- الأسماء المستخرجة من الفهرس/المعجم ولم ترد في متن الكتاب (lexicon_only) مشمولة أيضاً في التحقق؛ في القاعدة العامة تظهر فقط العناصر العامة (status != lexicon_only).")
    lines.append("- المصادر جميعها مجانية وبلا مفاتيح؛ لا تُستدعى أي خدمة مدفوعة. النتائج قابلة لإعادة التوليد عبر `python scripts/verify_taxonomy.py`.")
    (ROOT / "docs" / "taxonomy-verification.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps({"total": len(items), "summary": summary}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
