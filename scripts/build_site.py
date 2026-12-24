#!/usr/bin/env python3
"""Build the static, SEO-first showcase site (`site/`) from the PUBLIC export only.

Reads only data/exports/public (+ data/review/coverage.json, data/images/external for licensed
images and archives). Never reads data/knowledge, data/raw, data/database or data/exports/all.

Outputs a fully static, self-contained site that works from file:// and on any static host
(including GitHub Pages):
  - index.html + index pages (entities, cards, chapters, hadiths, quran, safety, recipes,
    graph, data, about, attribution, search)
  - one permanent URL per entity / card / hadith / Quran reference / chapter / recipe / passage
  - sitemap.xml, robots.txt, manifest.webmanifest, llms.txt, 404.html, .nojekyll
  - pre-rendered HTML content (no JS required to read), progressive enhancement JS
  - JSON-LD structured data, canonical URLs, Open Graph / Twitter meta
  - downloads/ with SQLite + zipped public datasets and licensed images
  - assets/css/site.css, assets/js/site.js, assets/js/search-data.js, assets/js/graph-data.js
  - assets/img/*.jpg (downscaled copies of publishable images), assets/fonts/*, assets/brand/*

Usage: python scripts/build_brand.py && python scripts/build_site.py
Env: SITE_BASE_URL overrides config/site.json -> base_url (also PMKB_SITE_BASE_URL).
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import shutil
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import quote, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from pmkb import config  # noqa: E402
from site_icons import TYPE_ICONS, icon  # noqa: E402
from PIL import Image  # noqa: E402

PUB = ROOT / "data" / "exports" / "public"
JD = PUB / "jsonl"
OUT = ROOT / "site"
SRC = ROOT / "site_src"
IMG_OUT = OUT / "assets" / "img"

PDF_ASSET_NAME = "al-tibb-al-nabawi-original-scan.pdf"  # source scan attached to GitHub Releases (not in git, >100 MB)
PDF_SIZE_MB = 137
TASH_RE = re.compile(r"[\u064B-\u065F\u0670\u0640]")
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "0123456789" * 2)
# No emoji in any generated page (house style): strip emoji/zwj/variation selectors from external credit strings.
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D\u2B00-\u2BFF\u20E3]")


def clean_credit(s: Any) -> str:
    return re.sub(r"\s+", " ", EMOJI_RE.sub("", str(s or ""))).strip()

TYPE_META: dict[str, dict[str, str]] = {
    "plant": {"ar": "نبات", "plural": "نباتات وأعشاب", "icon": "leaf", "tone": "emerald"},
    "food": {"ar": "غذاء", "plural": "أغذية", "icon": "bowl", "tone": "amber"},
    "disease": {"ar": "مرض", "plural": "أمراض", "icon": "activity", "tone": "rose"},
    "symptom": {"ar": "عَرَض", "plural": "أعراض", "icon": "activity", "tone": "rose"},
    "body_part": {"ar": "عضو", "plural": "أعضاء الجسم", "icon": "heart", "tone": "violet"},
    "method": {"ar": "طريقة علاج", "plural": "طرق العلاج", "icon": "shield", "tone": "sky"},
    "mineral": {"ar": "معدن", "plural": "معادن", "icon": "diamond", "tone": "slate"},
    "animal": {"ar": "حيوان", "plural": "حيوانات", "icon": "feather", "tone": "lime"},
    "oil": {"ar": "زيت", "plural": "زيوت", "icon": "drop", "tone": "yellow"},
    "substance": {"ar": "مادة", "plural": "مواد", "icon": "flask", "tone": "teal"},
    "beverage": {"ar": "شراب", "plural": "أشربة ومياه", "icon": "cup", "tone": "blue"},
    "person": {"ar": "عَلَم", "plural": "أعلام وأطباء", "icon": "user", "tone": "orange"},
    "book": {"ar": "كتاب", "plural": "كتب ومصادر", "icon": "book", "tone": "brown"},
}
SCI_STATUS = {
    "commonly_identified": "تعريف شائع معروف",
    "genus_level": "تعيين على مستوى الجنس",
    "uncertain": "تعيين غير مؤكد (يحتاج مراجعة)",
}
TAX_STATUS = {
    "verified_accepted": "اسم مقبول متحقق",
    "verified_genus": "جنس متحقق",
    "verified_synonym": "مرادف باسم مقبول",
    "verified_name_in_use": "مستخدم وفعّال (مع تحفظ GBIF)",
    "verified_multi_candidate": "مرشحان متحققان",
    "verified_chemical_identity": "هوية كيميائية متحققة",
    "verified_inat_only": "موجود في iNaturalist فقط",
    "partially_verified": "تحقق جزئي",
    "needs_review": "يحتاج مراجعة",
    "not_found": "غير موجود",
}
TAX_RESOLVED = {"verified_accepted", "verified_genus", "verified_synonym", "verified_name_in_use",
                "verified_multi_candidate", "verified_chemical_identity"}
CLAIM_LABELS = {
    "author_statement": "كلام المؤلف",
    "quoted_other": "نقل عن الغير",
    "hadith": "حديث نبوي",
    "quran_verse": "آية قرآنية",
    "transmitted_experience": "تجربة منقولة",
    "author_inference": "استنتاج المؤلف",
    "historical_description": "وصف تاريخي",
    "athar_or_report": "أثر أو خبر",
    "modern_external_evidence": "معلومة حديثة خارجية",
}
CLAIM_BADGE = {
    "author_statement": "badge-brand", "quoted_other": "badge-muted", "hadith": "badge-gold",
    "quran_verse": "badge-info", "transmitted_experience": "badge-warn", "author_inference": "badge-ok",
}
RECIPE_KINDS = {
    "ingredient_formula_candidate": "وصفة/تركيب مرشح",
    "prophetic_written_ruqyah_formula": "رقية مكتوبة منقولة",
}
FLAG_LABELS = {
    "few_mentions": "ذِكر قليل في المتن",
    "no_dedicated_section": "بلا قسم مخصص",
    "scientific_identification_not_final": "التعريف العلمي غير نهائي",
    "attribution_unclear": "نسبة القول غير واضحة",
    "mixed_quotation_in_sentence": "جملة تجمع اقتباساً وكلاماً",
    "needs_external_takhrij": "بانتظار تخريج خارجي متحقق",
    "ruqyah_formula_text_requires_editorial_review": "صيغة رقية تحتاج مراجعة تحريرية",
    "rule_based_recipe_candidate": "مرشح بقواعد آلية",
    "toc_item_only_no_body_match": "عنوان فهرس بلا ذكر في المتن",
}
GITHUB_SVG = ('<svg viewBox="0 0 24 24" width="19" height="19" fill="currentColor" aria-hidden="true">'
              '<path d="M12 .8a11.2 11.2 0 0 0-3.54 21.83c.56.1.77-.24.77-.54v-1.9c-3.12.68-3.78-1.5-3.78-1.5'
              '-.51-1.3-1.25-1.64-1.25-1.64-1.02-.7.08-.69.08-.69 1.13.08 1.72 1.16 1.72 1.16 1 1.72 2.63 1.22 3.27.94'
              '.1-.73.39-1.22.71-1.5-2.49-.28-5.11-1.25-5.11-5.55 0-1.23.44-2.23 1.16-3.02-.12-.28-.5-1.43.11-2.98 0 0 '
              '.94-.3 3.08 1.15a10.7 10.7 0 0 1 5.6 0c2.14-1.45 3.08-1.15 3.08-1.15.61 1.55.23 2.7.11 2.98.72.79 1.16 1.79 '
              '1.16 3.02 0 4.31-2.63 5.26-5.13 5.54.4.35.76 1.03.76 2.08v3.08c0 .3.2.65.78.54A11.2 11.2 0 0 0 12 .8Z"/></svg>')


# --------------------------------------------------------------------------- helpers
def esc(s: Any) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def jl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def norm_search(s: str) -> str:
    s = TASH_RE.sub("", s or "")
    s = re.sub(r"[أإآٱٲٳ]", "ا", s)
    s = s.replace("ى", "ي").replace("ئ", "ي").replace("ؤ", "و").replace("ة", "ه")
    s = s.translate(AR_DIGITS).lower()
    s = re.sub(r"[^\w\s]|_", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def fmt(n: Any) -> str:
    try:
        return f"{int(n):,}"
    except Exception:  # noqa: BLE001
        return str(n)


def snippet(text: str, n: int = 150) -> str:
    t = re.sub(r"\s+", " ", text or "").strip()
    return t if len(t) <= n else t[:n].rstrip() + "…"


def bytes_human(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f} MB"
    if n >= 1000:
        return f"{n / 1000:.0f} KB"
    return f"{n} B"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_url(u: Any) -> str:
    s = str(u or "")
    return s if re.match(r"^https?://", s, re.I) else ""


def hl_alias(text: str, alias: str) -> str:
    raw = text or ""
    letters = [c for c in (alias or "") if not TASH_RE.match(c)]
    if len(letters) < 2:
        return esc(raw)
    pat = r"[\u064B-\u065F\u0670\u0640]*".join(re.escape(c) for c in letters)
    m = re.search(pat, raw)
    if not m:
        return esc(raw)
    return esc(raw[:m.start()]) + '<span class="hl">' + esc(m.group(0)) + "</span>" + esc(raw[m.end():])


def ld_script(obj: Any) -> str:
    payload = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{payload}</script>'


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# --------------------------------------------------------------------------- builder
class Site:
    def __init__(self) -> None:
        cfgp = ROOT / "config" / "site.json"
        self.cfg = json.loads(cfgp.read_text(encoding="utf-8")) if cfgp.exists() else {}
        self.base = (os.environ.get("SITE_BASE_URL") or os.environ.get("PMKB_SITE_BASE_URL")
                     or self.cfg.get("base_url") or "https://tibb-nabawi.i8x.net").rstrip("/")
        self.repo = (self.cfg.get("repo_url") or "https://github.com/rn0x/prophetic-medicine-kb").rstrip("/")
        self.version = config.VERSION
        self.pdf_url = f"{self.repo}/releases/download/v{self.version}/{PDF_ASSET_NAME}"
        self.build_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self.load()
        self.pages: list[dict[str, Any]] = []
        self.thumb: dict[str, dict[str, Any]] = {}
        self.downloads: list[dict[str, Any]] = []
        self.image_count = 0
        self.data_gen_date = (self.pub_manifest.get("generated_at") or now_iso())[:10]

    # ---- data loading ----
    def load(self) -> None:
        self.raw_entities = jl(JD / "entities.jsonl")
        self.entities = sorted(self.raw_entities, key=lambda e: (-(e.get("mentions") or 0), e["name_ar"]))
        self.entity_by_id = {e["entity_id"]: e for e in self.entities}
        self.aliases_by_eid: dict[str, list[str]] = defaultdict(list)
        for a in jl(JD / "entity_aliases.jsonl"):
            eid = a.get("entity_id")
            if eid in self.entity_by_id and a.get("alias") and a["alias"] != self.entity_by_id[eid]["name_ar"]:
                if a["alias"] not in self.aliases_by_eid[eid]:
                    self.aliases_by_eid[eid].append(a["alias"])
        self.categories = {c["category_id"]: c for c in jl(JD / "categories.jsonl")}
        self.tax_by_eid = {t["entity_id"]: t for t in jl(JD / "taxonomy_verifications.jsonl")}

        self.passages = sorted(jl(JD / "passages.jsonl"), key=lambda p: (p.get("order_index") or 0, p["passage_id"]))
        self.passage_by_id = {p["passage_id"]: p for p in self.passages}
        self.pidx = {p["passage_id"]: i for i, p in enumerate(self.passages)}
        self.passage_meta = []
        for p in self.passages:
            self.passage_meta.append(None)

        self.cards = sorted(jl(JD / "knowledge_cards.jsonl"), key=lambda c: c["card_id"])
        self.card_by_id = {c["card_id"]: c for c in self.cards}
        self.card_by_eid = {c["entity_id"]: c for c in self.cards}
        cp_map: dict[str, dict[str, list[str]]] = defaultdict(lambda: {"summary_source": [], "related_passage": []})
        for cp in jl(JD / "card_passages.jsonl"):
            role = cp.get("role") or "related_passage"
            if cp["passage_id"] in self.passage_by_id and cp["card_id"] in self.card_by_id:
                arr = cp_map[cp["card_id"]].setdefault(role, [])
                if cp["passage_id"] not in arr:
                    arr.append(cp["passage_id"])
        self.card_passages = cp_map

        self.chapters = sorted(jl(JD / "chapters.jsonl"), key=lambda c: (c.get("chapter_number") or 0, c["chapter_id"]))
        self.chapter_by_id = {c["chapter_id"]: c for c in self.chapters}
        self.sections = sorted([s for s in jl(JD / "sections.jsonl") if s.get("chapter_id") in self.chapter_by_id],
                               key=lambda s: (s.get("chapter_id") or "", s.get("toc_index") or 0, s["section_id"]))
        self.section_by_id = {s["section_id"]: s for s in self.sections}
        for p in self.passages:
            ch = self.chapter_by_id.get(p.get("chapter_id") or "")
            sec = self.section_by_id.get(p.get("section_id") or "")
            self.passage_meta[self.pidx[p["passage_id"]]] = {
                "chapter": ch["title"] if ch else "", "chapter_id": ch["chapter_id"] if ch else "",
                "section": sec["title"] if sec else "", "section_id": sec["section_id"] if sec else "",
            }

        self.mentions = jl(JD / "entity_mentions.jsonl")
        self.mentions_by_eid: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.mentions_by_pid: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for m in self.mentions:
            if m["entity_id"] in self.entity_by_id and m["passage_id"] in self.passage_by_id:
                self.mentions_by_eid[m["entity_id"]].append(m)
                self.mentions_by_pid[m["passage_id"]].append(m)
        for eid in self.mentions_by_eid:
            self.mentions_by_eid[eid].sort(key=lambda m: (m["page_number"], self.passage_by_id[m["passage_id"]].get("order_index") or 0))

        self.claims = sorted(jl(JD / "claims.jsonl"), key=lambda c: (c.get("page_number") or 0, c["claim_id"]))
        self.claim_by_id = {c["claim_id"]: c for c in self.claims}
        self.claims_by_pid: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for c in self.claims:
            self.claims_by_pid[c["passage_id"]].append(c)
        self.claim_entities: dict[str, list[str]] = defaultdict(list)
        for ce in jl(JD / "claim_entities.jsonl"):
            if ce.get("entity_id") in self.entity_by_id:
                self.claim_entities[ce["claim_id"]].append(ce["entity_id"])

        self.hadiths = sorted(jl(JD / "hadiths.jsonl"), key=lambda h: (h.get("page_number") or 0, h["hadith_id"]))
        self.hadith_by_id = {h["hadith_id"]: h for h in self.hadiths}
        self.hadiths_by_pid: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for h in self.hadiths:
            self.hadiths_by_pid[h["passage_id"]].append(h)

        self.quran = sorted(jl(JD / "quran_references.jsonl"), key=lambda q: (q.get("page_number") or 0, q["quran_ref_id"]))
        self.quran_by_id = {q["quran_ref_id"]: q for q in self.quran}
        self.quran_by_pid: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for q in self.quran:
            self.quran_by_pid[q["passage_id"]].append(q)

        self.recipes = sorted(jl(JD / "recipes.jsonl"), key=lambda r: r["recipe_id"])
        self.recipe_by_id = {r["recipe_id"]: r for r in self.recipes}
        self.recipes_by_pid: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.recipe_ings: dict[str, list[str]] = defaultdict(list)
        for r in self.recipes:
            self.recipes_by_pid[r["passage_id"]].append(r)
        for ri in jl(JD / "recipe_ingredients.jsonl"):
            if ri.get("entity_id") in self.entity_by_id and ri.get("recipe_id") in self.recipe_by_id:
                if ri["entity_id"] not in self.recipe_ings[ri["recipe_id"]]:
                    self.recipe_ings[ri["recipe_id"]].append(ri["entity_id"])

        self.safety = sorted(jl(JD / "safety_notes.jsonl"), key=lambda s: (s.get("page_number") or 0, s["note_id"]))
        self.safety_by_pid: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.safety_by_eid: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for s in self.safety:
            if s.get("passage_id") in self.passage_by_id:
                self.safety_by_pid[s["passage_id"]].append(s)
            if s.get("entity_id") in self.entity_by_id:
                self.safety_by_eid[s["entity_id"]].append(s)

        self.images = jl(JD / "images.jsonl")
        self.image_by_eid: dict[str, dict[str, Any]] = {}
        for im in self.images:
            if im.get("entity_id") in self.entity_by_id and im["entity_id"] not in self.image_by_eid:
                self.image_by_eid[im["entity_id"]] = im

        self.relations = jl(JD / "relations.jsonl")
        pair: dict[tuple[str, str], dict[str, Any]] = {}
        for r in self.relations:
            a, b = r.get("src_entity_id"), r.get("dst_entity_id")
            if a in self.entity_by_id and b in self.entity_by_id and a != b and r.get("relation_type") == "co_mentioned":
                key = tuple(sorted((a, b)))
                ent = pair.setdefault(key, {"weight": 0, "count": 0, "pidx": None, "page": r.get("evidence_page")})
                ent["weight"] += int(r.get("weight") or 0)
                ent["count"] += 1
                pi = self.pidx.get(r.get("evidence_passage_id"))
                if pi is not None and (ent["pidx"] is None or pi < ent["pidx"]):
                    ent["pidx"] = pi
                    ent["page"] = r.get("evidence_page")
        self.related_by_eid: dict[str, list[tuple[str, int, int, int | None]]] = defaultdict(list)
        for (a, b), v in sorted(pair.items(), key=lambda kv: -kv[1]["weight"]):
            self.related_by_eid[a].append((b, v["weight"], v["count"], v["pidx"]))
            self.related_by_eid[b].append((a, v["weight"], v["count"], v["pidx"]))
        self.edges = [(a, b, v["weight"], v["count"], v["pidx"]) for (a, b), v in sorted(pair.items(), key=lambda kv: -kv[1]["weight"])]

        self.pub_manifest = json.loads((PUB / "manifest.json").read_text(encoding="utf-8")) if (PUB / "manifest.json").exists() else {}
        self.coverage = {}
        covp = ROOT / "data" / "review" / "coverage.json"
        if covp.exists():
            self.coverage = json.loads(covp.read_text(encoding="utf-8"))
            self.coverage.pop("takhrij_hints_local", None)  # local-only stats never embedded publicly
        self.counts = {
            "entities": len(self.entities), "cards": len(self.cards), "passages": len(self.passages),
            "hadiths": len(self.hadiths), "quran": len(self.quran), "claims": len(self.claims),
            "safety": len(self.safety), "recipes": len(self.recipes), "chapters": len(self.chapters),
            "sections": len(self.sections), "images": len(self.image_by_eid), "taxonomy": len(self.tax_by_eid),
            "relations": len(self.edges), "aliases": sum(len(v) for v in self.aliases_by_eid.values()),
            "tables": len([t for t in (self.pub_manifest.get("table_counts") or {}) if t != "meta"]),
        }
        self.type_counts = Counter(e["entity_type"] for e in self.entities)
        self.stats = {
            "byType": [{"type": t, "count": c, **TYPE_META.get(t, {"ar": t, "plural": t, "icon": "leaf", "tone": "slate"})}
                       for t, c in self.type_counts.most_common()],
            "claimsByType": [{"type": t, "label": CLAIM_LABELS.get(t, t), "count": c}
                             for t, c in Counter(c["claim_type"] for c in self.claims).most_common()],
            "safetyBySource": dict(Counter(s["note_source"] for s in self.safety)),
            "licenseCounts": dict(Counter(im.get("license") or "—" for im in self.images)),
            "sourceCounts": dict(Counter(im.get("source_type") or "—" for im in self.images)),
            "totalMentions": sum(e.get("mentions") or 0 for e in self.entities),
            "imagesWithCredit": len(self.images),
        }

    # ---- urls ----
    def clean_url(self, path: str) -> str:
        if path == "index.html":
            return self.base + "/"
        if path.endswith("/index.html"):
            return f"{self.base}/{path[:-len('index.html')]}"
        return f"{self.base}/{path}"

    def prefix_for(self, path: str) -> str:
        return "../" * (len(Path(path).parts) - 1)

    def abs_asset(self, rel: str) -> str:
        return f"{self.base}/{rel.lstrip('/')}"

    def add_page(self, path: str, priority: float = 0.5, changefreq: str = "weekly") -> None:
        self.pages.append({"path": path, "priority": priority, "changefreq": changefreq})

    # ---- icons / badges ----
    def type_label(self, t: str) -> str:
        return TYPE_META.get(t, {}).get("ar", t)

    def type_plural(self, t: str) -> str:
        return TYPE_META.get(t, {}).get("plural", t)

    def type_icon(self, t: str) -> str:
        return TYPE_ICONS.get(t, "leaf")

    def badge(self, cls: str, text: str, ic: str | None = None) -> str:
        return f'<span class="badge {cls}">{icon(ic, 12) if ic else ""}{esc(text)}</span>'

    def entity_img(self, prefix: str, eid: str, cls: str = "", alt: str | None = None, eager: bool = False) -> str:
        t = self.thumb.get(eid)
        if not t:
            return ""
        e = self.entity_by_id.get(eid, {})
        a = alt or f"صورة توضيحية للعنصر {e.get('name_ar', eid)}"
        load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
        return (f'<img class="{cls}" src="{prefix}{esc(t["file"])}" alt="{esc(a)}" width="{t["w"]}" height="{t["h"]}" '
                f'{load} decoding="async">')

    # ---- assets ----
    def copy_static(self) -> None:
        for rel in ("css", "js", "fonts", "brand"):
            src = SRC / rel
            if src.exists():
                shutil.copytree(src, OUT / "assets" / rel, dirs_exist_ok=True)
        if not (OUT / "assets" / "js" / "search-data.js").exists():
            (OUT / "assets" / "js" / "search-data.js").write_text("window.PMK_SEARCH=null;", encoding="utf-8")
        if not (OUT / "assets" / "js" / "graph-data.js").exists():
            (OUT / "assets" / "js" / "graph-data.js").write_text("window.PMK_GRAPH=null;", encoding="utf-8")
        (OUT / ".nojekyll").write_text("", encoding="utf-8")

    def prepare_images(self) -> None:
        IMG_OUT.mkdir(parents=True, exist_ok=True)
        for eid, im in self.image_by_eid.items():
            src = ROOT / (im.get("file_path") or "")
            if not src.exists():
                print(f"[warn] image missing for {eid}: {src}", file=sys.stderr)
                continue
            try:
                pil = Image.open(src).convert("RGB")
                pil.thumbnail((760, 760), Image.LANCZOS)
                dst = IMG_OUT / f"{eid}.jpg"
                pil.save(dst, "JPEG", quality=82, optimize=True, progressive=True)
                self.thumb[eid] = {
                    "file": f"assets/img/{eid}.jpg", "w": pil.width, "h": pil.height,
                    "author": clean_credit(im.get("author"))[:160] or "—", "license": clean_credit(im.get("license")) or "—",
                    "licenseUrl": safe_url(im.get("license_url")), "pageUrl": safe_url(im.get("source_page_url")),
                    "sourceUrl": safe_url(im.get("source_url")), "sourceType": im.get("source_type") or "",
                    "credit": clean_credit(im.get("attribution_text"))[:400], "ident": clean_credit(im.get("identification_status")),
                    "entity_id": eid,
                }
            except Exception as exc:  # noqa: BLE001
                print(f"[warn] image {eid}: {exc}", file=sys.stderr)
        self.image_count = len(self.thumb)

    # ---- layout ----
    def layout(self, *, path: str, title: str, desc: str, body: str, page: str = "", active: str = "",
               jsonld: Iterable[dict[str, Any]] = (), og_type: str = "website", og_image: str | None = None,
               extra_head: str = "", extra_scripts: str = "", noindex: bool = False) -> str:
        prefix = self.prefix_for(path)
        canonical = self.clean_url(path)
        og_img = og_image or self.abs_asset("assets/brand/og-image.png")
        desc = snippet(desc, 168)
        ld = "".join(ld_script(o) for o in jsonld)
        robots = "noindex,follow" if noindex else "index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1"
        nav_items = [("entities", "العناصر", "entities/index.html"), ("cards", "البطاقات", "cards/index.html"),
                     ("chapters", "الفصول", "chapters/index.html"), ("hadiths", "الأحاديث", "hadiths/index.html"),
                     ("quran", "القرآن", "quran/index.html"), ("graph", "الشبكة", "graph/index.html"),
                     ("data", "البيانات", "data/index.html"), ("about", "المنهجية", "about/index.html")]
        nav = "".join(
            f'<a href="{prefix}{href}"{" class=\"is-active\"" if active == key else ""}>{label}</a>'
            for key, label, href in nav_items)
        header = f'''
<header class="site-header" id="siteHeader">
  <div class="container header-inner">
    <a class="brand" href="{prefix}index.html" aria-label="موسوعة الطب النبوي — الصفحة الرئيسية">
      <span class="brand-mark"><img src="{prefix}assets/brand/logo-mark.png" alt="" width="42" height="42" decoding="async"></span>
      <span class="brand-text"><strong>موسوعة الطب النبوي</strong><small>Prophetic Medicine Knowledge Base</small></span>
    </a>
    <nav class="main-nav" id="mainNav" aria-label="التنقل الرئيسي">{nav}</nav>
    <div class="header-actions">
      <a class="search-trigger" id="searchLink" href="{prefix}search/index.html" aria-label="بحث شامل في الموسوعة">{icon("search", 17)}<span>بحث</span><kbd>Ctrl K</kbd></a>
      <a class="btn-github" href="{esc(self.repo)}" target="_blank" rel="noopener" aria-label="المستودع على GitHub" title="GitHub">{GITHUB_SVG}</a>
      <button class="icon-btn" type="button" data-theme-toggle aria-label="تبديل الوضع الليلي" title="الوضع النهاري / الليلي">{icon("sun", 19, "icon-sun", 1.9)}{icon("moon", 19, "icon-moon", 1.9)}</button>
      <button class="icon-btn menu-toggle" id="menuToggle" type="button" aria-label="فتح القائمة" aria-expanded="false">{icon("menu", 21)}</button>
    </div>
  </div>
</header>'''
        year_svg = icon("arrow-right", 16)
        footer = f'''
<footer class="site-footer">
  <div class="container footer-grid">
    <div>
      <div class="brand footer-brand"><span class="brand-mark"><img src="{prefix}assets/brand/logo-mark.png" alt="" width="42" height="42" loading="lazy" decoding="async"></span><span class="brand-text"><strong>موسوعة الطب النبوي</strong><small>Prophetic Medicine Knowledge Base</small></span></div>
      <p class="footer-desc">قاعدة معرفة رقمية مفتوحة المصدر تحوّل «الطب النبوي» لابن قيم الجوزية إلى بيانات عربية منظّمة قابلة للبحث والتحليل والذكاء الاصطناعي، مع توثيق المنشأ وفصل الحقوق وبيان الحدود العلمية.</p>
    </div>
    <div>
      <h4>استكشف</h4>
      <ul class="footer-links">
        <li><a href="{prefix}entities/index.html">العناصر المعرفية</a></li>
        <li><a href="{prefix}cards/index.html">البطاقات الاقتباسية</a></li>
        <li><a href="{prefix}chapters/index.html">الفصول والأقسام</a></li>
        <li><a href="{prefix}hadiths/index.html">الأحاديث المنقولة</a></li>
        <li><a href="{prefix}quran/index.html">المراجع القرآنية</a></li>
        <li><a href="{prefix}safety/index.html">ملاحظات السلامة</a></li>
        <li><a href="{prefix}graph/index.html">شبكة الترابط</a></li>
        <li><a href="{prefix}search/index.html">البحث الشامل</a></li>
      </ul>
    </div>
    <div>
      <h4>البيانات</h4>
      <ul class="footer-links">
        <li><a href="{prefix}data/index.html">مركز التحميل والاستخدام</a></li>
        <li><a href="{prefix}data/index.html#downloads">ملفات SQLite و JSONL و Parquet</a></li>
        <li><a href="{prefix}data/index.html#usage">أمثلة SQL و Python و Node و Android</a></li>
        <li><a href="{prefix}attribution/index.html">نسب الصور وتراخيصها</a></li>
        <li><a href="{prefix}about/index.html">المنهجية والحدود</a></li>
      </ul>
    </div>
    <div>
      <h4>توثيق ومراجع</h4>
      <p class="footer-note">مشروع بحثي تراثي/تعليمي؛ ليس استشارة طبية ولا تخريجاً شرعياً معتمداً. الاستخراج آلي، والتحقق الخارجي يخص الأسماء اللاتينية/الكيميائية، وتلميحات حواشي المحقق محلية وغير منشورة.</p>
      <ul class="footer-links" style="margin-top:.5rem">
        <li><a href="{esc(self.repo)}" target="_blank" rel="noopener">المستودع على GitHub</a></li>
        <li><a href="{esc(self.repo)}/blob/main/docs/coverage-report.md" target="_blank" rel="noopener">تقرير التغطية والجودة</a></li>
        <li><a href="{esc(self.repo)}/blob/main/docs/verification-report.md" target="_blank" rel="noopener">تقرير التحقق والمراجعة</a></li>
        <li><a href="{esc(self.repo)}/blob/main/CITATION.cff" target="_blank" rel="noopener">الاستشهاد (CITATION.cff)</a></li>
      </ul>
    </div>
  </div>
  <div class="container footer-bottom">
    <span>© <span id="year"></span> موسوعة الطب النبوي · الكود بترخيص MIT · البيانات المنظمة بترخيص CC BY 4.0 · الصور بحسب ترخيص كل ملف</span>
    <span>آخر بناء: {esc(self.build_date)}</span>
  </div>
</footer>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<button class="to-top" id="toTop" type="button" aria-label="العودة إلى الأعلى" hidden>{icon("arrow-left", 18)}</button>
{extra_scripts}
<script src="{prefix}assets/js/site.js" defer></script>'''
        return f'''<!doctype html>
<html lang="ar" dir="rtl" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{esc(canonical)}">
<meta name="theme-color" content="#0e4a38">
<meta name="color-scheme" content="light dark">
<meta name="author" content="Prophetic-Medicine-KB contributors">
<meta property="og:site_name" content="موسوعة الطب النبوي">
<meta property="og:locale" content="ar_AR">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(og_img)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="موسوعة الطب النبوي — قاعدة معرفة رقمية مفتوحة المصدر">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(og_img)}">
<link rel="icon" href="{prefix}assets/brand/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{prefix}assets/brand/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{prefix}assets/brand/apple-touch-icon.png">
<link rel="manifest" href="{prefix}manifest.webmanifest">
<link rel="stylesheet" href="{prefix}assets/css/site.css">
<script>(function(){{try{{var t=localStorage.getItem('pmkb-theme');if(t!=='dark'&&t!=='light'){{var q=new URLSearchParams(location.search).get('theme');if(q==='dark'||q==='light'){{t=q;}}}}if(!t){{t=window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}}document.documentElement.dataset.theme=t;}}catch(e){{}}}})();</script>
{ld}{extra_head}
</head>
<body data-page="{esc(page)}" data-base="{prefix}">
<a class="skip-link" href="#main">تخطَّ إلى المحتوى</a>
{header}
<main id="main">
{body}
</main>
{footer}
</body>
</html>
'''

    def write(self, path: str, content: str) -> None:
        target = OUT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    # ---- shared render helpers ----
    def crumbs(self, prefix: str, items: list[tuple[str, str | None]]) -> str:
        lis = []
        for i, (label, href) in enumerate(items):
            if href and i < len(items) - 1:
                lis.append(f'<li><a href="{prefix}{href}">{esc(label)}</a></li>')
            else:
                lis.append(f'<li aria-current="page">{esc(label)}</li>')
            if i < len(items) - 1:
                lis.append(f'<li class="sep" aria-hidden="true">{icon("chevron-left", 13)}</li>')
        return f'<nav class="breadcrumbs" aria-label="مسار التنقل"><ol>{"".join(lis)}</ol></nav>'

    def crumbs_ld(self, items: list[tuple[str, str]]) -> dict[str, Any]:
        return {
            "@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": name, "item": url}
                                for i, (name, url) in enumerate(items)],
        }

    def page_head(self, prefix: str, crumbs: list[tuple[str, str | None]], *, kicker: str, title: str,
                  lead: str = "", meta_html: str = "") -> str:
        return (f'<section class="page-head"><div class="container">{self.crumbs(prefix, crumbs)}'
                f'<span class="kicker">{esc(kicker)}</span><h1>{title}</h1>'
                + (f'<p class="lead">{lead}</p>' if lead else "")
                + (f'<div class="page-meta">{meta_html}</div>' if meta_html else "")
                + "</div></section>")

    def tax_links(self, tax: dict[str, Any]) -> str:
        out = []
        if tax.get("gbif_usage_key"):
            out.append(f'<a class="ext-link" href="https://www.gbif.org/species/{esc(tax["gbif_usage_key"])}" target="_blank" rel="noopener">GBIF {esc(tax["gbif_usage_key"])} {icon("external", 13)}</a>')
        if tax.get("inat_taxon_id"):
            out.append(f'<a class="ext-link" href="https://www.inaturalist.org/taxa/{esc(tax["inat_taxon_id"])}" target="_blank" rel="noopener">iNaturalist {esc(tax["inat_taxon_id"])} {icon("external", 13)}</a>')
        if tax.get("pubchem_cid"):
            out.append(f'<a class="ext-link" href="https://pubchem.ncbi.nlm.nih.gov/compound/{esc(tax["pubchem_cid"])}" target="_blank" rel="noopener">PubChem CID {esc(tax["pubchem_cid"])} {icon("external", 13)}</a>')
        su = safe_url(tax.get("source_url"))
        if su and not tax.get("pubchem_cid") and not tax.get("gbif_usage_key"):
            out.append(f'<a class="ext-link" href="{esc(su)}" target="_blank" rel="noopener">صفحة المصدر {icon("external", 13)}</a>')
        return "".join(out)

    def tax_block(self, e: dict[str, Any], prefix: str) -> str:
        eid = e["entity_id"]
        tax = self.tax_by_eid.get(eid)
        sci = e.get("scientific_name")
        sci_status = e.get("scientific_name_status") or ""
        if not sci and not tax:
            return (f'<div class="notice notice-info"><span class="notice-ico">{icon("info", 17)}</span>'
                    f'<div>لا يوجد اسم علمي أو كيميائي مسجّل لهذا العنصر في معجم المشروع (عنصر وصفي أو طريقة علاج أو عَلَم أو كتاب)؛ لذلك لا ينطبق عليه جدول التحقق التصنيفي.'
                    + (f' {esc(e.get("identification_note"))}' if e.get("identification_note") else "") + "</div></div>")
        rows = []
        if sci:
            rows.append(f'<div class="info-box"><small>الاسم العلمي الخام في المعجم</small><b class="mono">{esc(sci)}</b></div>')
        if sci_status:
            rows.append(f'<div class="info-box"><small>درجة التعريف التاريخي (تقدير المشروع)</small><b>{esc(SCI_STATUS.get(sci_status, sci_status))}</b></div>')
        if tax:
            rows.append(f'<div class="info-box"><small>حالة التحقق الخارجي</small><b>{esc(TAX_STATUS.get(tax["verification_status"], tax["verification_status"]))}</b></div>')
            if tax.get("accepted_name"):
                rows.append(f'<div class="info-box"><small>الاسم المقبول / المتحقق</small><b class="mono">{esc(tax["accepted_name"])}</b></div>')
            if tax.get("rank"):
                rows.append(f'<div class="info-box"><small>الرتبة</small><b class="mono">{esc("عدة مرشحين" if tax["rank"] == "MULTI" else tax["rank"])}</b></div>')
            if tax.get("family"):
                rows.append(f'<div class="info-box"><small>العائلة</small><b class="mono">{esc(tax["family"])}</b></div>')
            if tax.get("kingdom"):
                rows.append(f'<div class="info-box"><small>المملكة</small><b class="mono">{esc(tax["kingdom"])}</b></div>')
            if tax.get("pubchem_cid"):
                rows.append(f'<div class="info-box"><small>الصيغة الجزيئية</small><b class="mono">{esc(tax.get("molecular_formula") or "—")}</b></div>')
                rows.append(f'<div class="info-box"><small>الوزن الجزيئي</small><b class="mono">{esc(tax.get("molecular_weight") or "—")}</b></div>')
            if tax.get("inat_name"):
                rows.append(f'<div class="info-box"><small>اسم iNaturalist</small><b class="mono">{esc(tax["inat_name"])}</b></div>')
            links = self.tax_links(tax)
            note = ('<div class="info-note">التحقق الخارجي يثبت وجود الاسم اللاتيني/الكيميائي وحالته في قواعد مفتوحة (GBIF + iNaturalist + PubChem). '
                    'أما كون الاسم العربي التاريخي في الكتاب يعادل هذا النوع بعينه فهو تقدير المشروع: <b>' + esc(SCI_STATUS.get(sci_status, sci_status or "—")) + "</b>."
                    + (f" تاريخ التحقق: {esc(str(tax.get('verified_at'))[:10])}." if tax.get("verified_at") else "") + "</div>")
        else:
            links = ""
            note = ('<div class="info-note">هذا العنصر يحمل اسماً علمياً في المعجم بلا صف تحقق خارجي مطابق في التصدير العام.</div>')
        notes = ""
        if tax and tax.get("notes"):
            notes += f'<div class="info-note">{icon("info", 15)} <b>ملاحظة التحقق:</b> {esc(tax["notes"])}</div>'
        if e.get("identification_note"):
            notes += f'<div class="info-note">{icon("leaf", 15)} <b>ملاحظة التعريف التاريخي:</b> {esc(e["identification_note"])}</div>'
        return f'<div class="info-grid">{"".join(rows)}</div>' + (f'<div class="em-links" style="margin-top:.7rem">{links}</div>' if links else "") + note + notes

    def relation_chips(self, prefix: str, eid: str, limit: int | None = None) -> str:
        rels = self.related_by_eid.get(eid, [])
        if limit:
            rels = rels[:limit]
        if not rels:
            return '<div class="empty-mini">لا توجد علاقات تلازم مسجلة ضمن الشبكة.</div>'
        out = []
        for rid, w, cnt, _ in rels:
            re_ = self.entity_by_id.get(rid)
            if not re_:
                continue
            img = self.entity_img(prefix, rid, alt="")
            ic = img if img else f'<span>{icon(self.type_icon(re_["entity_type"]), 15)}</span>'
            out.append(f'<a class="rel-chip" href="{prefix}entities/{esc(rid)}/index.html">{ic}<span>{esc(re_["name_ar"])}</span><span class="w">{fmt(w)}</span></a>')
        return f'<div class="rel-grid">{"".join(out)}</div>'

    def safety_list(self, prefix: str, notes: list[dict[str, Any]], link_page: bool = True) -> str:
        if not notes:
            return '<div class="empty-mini">لا توجد ملاحظات سلامة مرتبطة في هذه الصفحة.</div>'
        out = []
        for s in notes:
            modern = s.get("note_source") == "project_curation"
            meta = (f'<span class="badge {"badge-danger" if modern else "badge-warn"}">{esc("تنبيه سلامة حديث (إعداد المشروع)" if modern else "إشارة تحذير أو ضرر من نص الكتاب")}</span>'
                    f'<span class="page-pill">{icon("file", 12)} ص {esc(s.get("page_number") or "—")}</span>'
                    f'<span class="page-pill">حالة الدليل الحديث: {esc(s.get("modern_evidence_status") or "not_reviewed")}</span>')
            if link_page and s.get("passage_id") in self.passage_by_id:
                meta += f'<a class="link-btn" href="{prefix}passages/{esc(s["passage_id"])}/index.html">المقطع {icon("arrow-left", 13)}</a>'
            out.append(f'<article class="safety-card {"is-modern" if modern else ""}" id="{esc(s["note_id"])}">'
                       f'<span class="s-ico">{icon("shield-alert" if modern else "alert", 17)}</span><div class="safety-body">'
                       f'<div class="safety-text">{esc(s["note_text"])}</div><div class="safety-meta">{meta}</div></div></article>')
        return f'<div class="list-stack">{"".join(out)}</div>'

    def card_benefits(self, card: dict[str, Any] | None) -> list[dict[str, Any]]:
        if not card:
            return []
        raw = card.get("benefits_json")
        if not raw:
            return []
        try:
            data = json.loads(raw) if isinstance(raw, str) else raw
        except Exception:  # noqa: BLE001
            return []
        return data if isinstance(data, list) else []

    def benefits_panel(self, prefix: str, card: dict[str, Any] | None) -> str:
        benefits = self.card_benefits(card)
        if not benefits:
            return ""
        items = []
        for i, b in enumerate(benefits, 1):
            pid = b.get("passage_id")
            page = b.get("page")
            tgt_bits = []
            for t in b.get("targets") or []:
                tid = t.get("entity_id")
                label = t.get("name_ar") or ""
                if tid and tid in self.entity_by_id:
                    tgt_bits.append(f'<a class="badge badge-brand" href="{prefix}entities/{esc(tid)}/index.html">{esc(label)}</a>')
                else:
                    tgt_bits.append(f'<span class="badge badge-muted">{esc(label)}</span>')
            if pid and pid in self.passage_by_id:
                src = f'<a class="page-pill" href="{prefix}passages/{esc(pid)}/index.html">{icon("file", 12)} ص {esc(page)}</a>'
                more = f'<a class="link-btn" href="{prefix}passages/{esc(pid)}/index.html">المقطع كاملاً {icon("arrow-left", 13)}</a>'
            else:
                src = f'<span class="page-pill">{icon("file", 12)} ص {esc(page)}</span>'
                more = ""
            items.append(f'''<article class="mention-card benefit-item"><div class="mention-top">{src}<span class="badge badge-gold">{icon("spark", 12)} فائدة {i}</span>{"".join(tgt_bits)}{more}</div><div class="mention-text"><p>{esc(b.get("text") or "")}</p></div></article>''')
        return f'''<section class="panel" id="benefits"><h2 class="panel-title">{icon("spark", 16)} الفوائد والمنافع في الكتاب ({fmt(len(benefits))})</h2>
<p class="fine" style="margin-bottom:.7rem">جمل مقتبسة حرفياً من متن المؤلف وردت فيها منفعة للعنصر، مع وسوم لما ذكرته الجملة من أعضاء أو أمراض أو «الجسم والبدن» عامة. هي ما ورد في الكتاب وليست توصية طبية حديثة.</p>
<div class="list-stack">{"".join(items)}</div></section>'''

    def claim_card(self, prefix: str, c: dict[str, Any], show_passage: bool = True, anchor: bool = True) -> str:
        ctype = c.get("claim_type") or ""
        label = CLAIM_LABELS.get(ctype, ctype)
        cls = CLAIM_BADGE.get(ctype, "badge-muted")
        eids = [eid for eid in self.claim_entities.get(c["claim_id"], []) if eid in self.entity_by_id][:5]
        tags = "".join(f'<a class="e-tag" href="{prefix}entities/{esc(eid)}/index.html">{icon(self.type_icon(self.entity_by_id[eid]["entity_type"]), 13)}{esc(self.entity_by_id[eid]["name_ar"])}</a>' for eid in eids)
        conf = c.get("classification_confidence")
        conf_html = f'<span class="page-pill">ثقة التصنيف {round(float(conf) * 100)}%</span>' if conf is not None and float(conf) < 0.6 else ""
        attributed = c.get("attributed_to")
        attr_html = f'<span class="page-pill">القائل: {esc(attributed)}</span>' if attributed else ""
        flags = []
        try:
            fl = json.loads(c.get("review_flags_json") or "[]")
            flags = [FLAG_LABELS.get(x, x) for x in fl]
        except Exception:  # noqa: BLE001
            pass
        flag_html = "".join(self.badge("badge-muted", f, "tag") for f in flags)
        passage_link = ""
        if show_passage and c.get("passage_id") in self.passage_by_id:
            passage_link = f'<a class="link-btn" href="{prefix}passages/{esc(c["passage_id"])}/index.html#claims">المقطع والسياق {icon("arrow-left", 13)}</a>'
        anchor_attr = f' id="{esc(c["claim_id"])}"' if anchor else ""
        return (f'<article class="claim-card"{anchor_attr}><div class="claim-top"><span class="badge {cls}">{esc(label)}</span>'
                f'<span class="page-pill">{icon("file", 12)} ص {esc(c.get("page_number") or "—")}</span>{attr_html}{conf_html}{flag_html}</div>'
                f'<div class="claim-text">{esc(c.get("claim_text") or "")}</div>'
                + (f'<div class="claim-ctx">السياق: {esc(snippet(c.get("historical_context") or "", 120))}</div>' if c.get("historical_context") else "")
                + (f'<div class="claim-foot">{passage_link}{"<span>العناصر:</span>" + tags if tags else ""}</div>' if passage_link or tags else "")
                + "</article>")

    # ---- images / downloads pages ----
    def build_home(self) -> None:
        c = self.counts
        prefix = ""
        hero_stats = [
            ("entities", c["entities"], "عنصراً معرفياً", "leaf"), ("cards", c["cards"], "بطاقة اقتباسية", "layers"),
            ("passages", c["passages"], "مقطعاً من المتن", "passage"), ("hadiths", c["hadiths"], "حديثاً منقولاً", "scroll"),
            ("quran", c["quran"], "مرجعاً قرآنياً", "book-open"), ("taxonomy", c["taxonomy"], "اسم علمي متحقق", "spark"),
        ]
        hp = "".join(f'<div class="hp-item"><span class="ic">{icon(ic, 16)}</span><div><b>{fmt(n)}</b><small>{esc(lbl)}</small></div></div>'
                     for _, n, lbl, ic in hero_stats)
        logomark = '<img src="assets/brand/logo-mark.png" alt="" width="48" height="48" decoding="async">'
        hero = f'''
<section class="hero">
  <div class="hero-pattern" aria-hidden="true"></div>
  <div class="container hero-inner">
    <div class="hero-copy">
      <span class="eyebrow"><span class="dot"></span> قاعدة معرفة عربية مفتوحة المصدر · OCR محلي · توثيق مصدري</span>
      <h1><span class="h1-line">الطبُّ النبويُّ</span><span class="h1-line grad">في موسوعةٍ رقمية</span></h1>
      <p class="lead">من النسخة المصوّرة من <strong>«الطب النبوي» لابن قيم الجوزية</strong> (617 صفحة) إلى متنٍ منظّم، وعناصر معرفية، وبطاقات اقتباسية، وأحاديث وآيات، وصور موثقة الترخيص، وبيانات جاهزة للبحث والتحليل والذكاء الاصطناعي — مع فصلٍ واضح بين النص والرأي والحاشية.</p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="entities/index.html">{icon("leaf", 17)} ابدأ باستكشاف العناصر</a>
        <a class="btn btn-ghost" href="search/index.html">{icon("search", 17)} ابحث في الموسوعة</a>
        <a class="btn btn-text" href="data/index.html">تحميل البيانات {icon("arrow-left", 15)}</a>
      </div>
      <ul class="hero-trust">
        <li><span class="tick">{icon("check", 15)}</span> 588 صفحة ضمن النطاق العام</li>
        <li><span class="tick">{icon("check", 15)}</span> فصل حواشي المحقق عن المتن</li>
        <li><span class="tick">{icon("check", 15)}</span> تحقق خارجي من الأسماء العلمية</li>
        <li><span class="tick">{icon("check", 15)}</span> تراخيص موثقة للصور</li>
      </ul>
    </div>
    <aside class="hero-panel" aria-label="ملخص الموسوعة">
      <div class="hp-head"><span class="hp-logo">{logomark}</span><div><h2>موسوعة الطب النبوي</h2><small>Prophetic Medicine Knowledge Base · الإصدار {esc(self.version)}</small></div></div>
      <div class="hp-grid">{hp}</div>
      <div class="hp-foot">{icon("database", 15)} <span>بيانات منظمة بصيغ SQLite و JSON و JSONL و CSV و Parquet و RAG</span> · <a href="data/index.html">التفاصيل</a></div>
    </aside>
  </div>
</section>'''
        stats_cards = [
            ("entities", "leaf", "عنصراً معرفياً"), ("cards", "layers", "بطاقة اقتباسية"), ("passages", "passage", "مقطعاً من المتن"),
            ("hadiths", "scroll", "حديثاً منقولاً"), ("quran", "book-open", "مرجعاً قرآنياً"), ("claims", "claim", "جملة مصنفة"),
            ("images", "image", "صورة حرة الترخيص"), ("taxonomy", "spark", "اسم علمي متحقق"),
        ]
        stats_html = f'''
<section class="stats-section" aria-label="أرقام الموسوعة">
  <div class="container">
    <div class="stats-grid">{"".join(f'<div class="stat-card"><span class="stat-ico">{icon(ic, 19)}</span><b class="stat-num">{fmt(c[k])}</b><span class="stat-label">{esc(lbl)}</span></div>' for k, ic, lbl in stats_cards)}</div>
    <p class="stats-note">الأرقام محسوبة من التصدير العام (صفحات 11–598) فقط. حواشي المحقق التحريرية مفصولة عن متن المؤلف ومحفوظة محلياً ولا تُنشر ضمن هذه الصفحة.</p>
  </div>
</section>'''

        features = [
            ("entities/index.html", "leaf", "عناصر معرفية", f"{fmt(c['entities'])} عنصراً: نباتات وأغذية وأمراض وأعضاء وطرق علاج وأعلام وكتب، لكل عنصر صفحة دائمة وبطاقة وصور ومقاطع."),
            ("cards/index.html", "layers", "بطاقات اقتباسية", f"{fmt(c['cards'])} بطاقة مبنية على جُمل مقتبسة حرفياً من الكتاب، مربوطة بمقاطعها المصدرية وصفحاتها."),
            ("chapters/index.html", "book", "فصول وأقسام", f"{fmt(c['chapters'])} فصلاً و{fmt(c['sections'])} قسماً من الفهرس المدمج، مع المتن مرتباً بحسب موضعه من الكتاب."),
            ("hadiths/index.html", "scroll", "أحاديث منقولة", f"{fmt(c['hadiths'])} نصاً حديثياً مستخرجاً بين «» في سياق نبوي — بلا تخريج خارجي أو أحكام صحة واهية."),
            ("quran/index.html", "book-open", "مراجع قرآنية", f"{fmt(c['quran'])} مرجعاً قرآنياً مع السورة ورقم الآية عند توفرهما، ورابط إلى موضعه في المتن."),
            ("safety/index.html", "shield", "سلامة وتحذيرات", f"{fmt(c['safety'])} ملاحظة سلامة: إشارات تحذير من نص الكتاب، وتنبيهات حديثة منفصلة من إعداد المشروع."),
            ("graph/index.html", "network", "شبكة الترابط", f"{fmt(c['relations'])} علاقة تلازم على مستوى المقاطع بين العناصر؛ شبكة تفاعلية للاستكشاف."),
            ("data/index.html", "database", "بيانات جاهزة", "SQLite مع بحث FTS5، وتصديرات JSON/JSONL/CSV/Parquet، ومجموعة RAG، ومجموعة تدريب مستخرجة حتمياً، وصوراً بتراخيصها."),
        ]
        feature_html = "".join(
            f'<a class="feature-card" href="{href}"><span class="feature-ico">{icon(ic, 20)}</span><h3>{esc(t)}</h3><p>{esc(p)}</p><span class="feature-link">استكشف {icon("arrow-left", 14)}</span></a>'
            for href, ic, t, p in features)
        types_html = ""
        for t in self.stats["byType"]:
            types_html += (f'<a class="type-card" href="entities/index.html?type={esc(t["type"])}"><span class="ic">{icon(t["icon"], 18)}</span>'
                           f'<span><b>{esc(t["plural"])}</b><small>{fmt(t["count"])} عنصراً</small></span></a>')
        top = [e for e in self.entities if self.thumb.get(e["entity_id"])][:10]
        top_html = ""
        for i, e in enumerate(top, 1):
            top_html += (f'<a class="top-item" href="entities/{esc(e["entity_id"])}/index.html"><span class="rank">{i}</span>'
                         f'<span class="thumb">{self.entity_img(prefix, e["entity_id"], alt="")}</span>'
                         f'<span><b>{esc(e["name_ar"])}</b><small>{esc(e.get("scientific_name") or self.type_label(e["entity_type"]))}</small></span>'
                         f'<span class="cnt">{fmt(e.get("mentions"))} إشارة</span></a>')
        layers_html = '''
<div class="layers">
  <article class="layer-card"><span class="layer-no">LAYER 01</span><h3>النص الخام (OCR)</h3><p>ناتج المحرك المحلي Nuqta-Arabic-OCR 0.8B لكل صفحة، محفوظ كما هو. أُعيد OCR لصفحات قليلة بمعالجة مسبقة موثقة، واستُبعدت الصفحات البيضاء/الشبحية بعد مراجعة.</p></article>
  <article class="layer-card"><span class="layer-no">LAYER 02</span><h3>النص المنظّم</h3><p>فصول وأقسام ومقاطع من <strong>متن المؤلف</strong> في الصفحات 11–598. حواشي المحقق التحريرية مفصولة آلياً في نهاية الصفحات ومحفوظة محلياً فقط، وحقل بحث مطبّع منفصل للفهرسة.</p></article>
  <article class="layer-card"><span class="layer-no">LAYER 03</span><h3>المعرفة المختصرة</h3><p>بطاقات اقتباسية وعناصر وادعاءات مصنفة حسب قائلها وعلاقات تلازم — كلها استخراجية بقواعد شفافة وقابلة للتتبع إلى الصفحة والمقطع، وتحتاج مراجعة بشرية خبيرة.</p></article>
</div>'''
        pipeline_html = f'''
<div class="pipeline" aria-label="خط المعالجة">
  <div class="pipe-step"><span class="pipe-ico">{icon("file", 20)}</span><b>PDF مصوّر</b><small>617 صفحة بلا طبقة نصية</small></div>
  <span class="pipe-arrow" aria-hidden="true">{icon("chevron-left", 18)}</span>
  <div class="pipe-step"><span class="pipe-ico">{icon("search", 20)}</span><b>OCR عربي محلي</b><small>Nuqta 0.8B عبر llama.cpp</small></div>
  <span class="pipe-arrow" aria-hidden="true">{icon("chevron-left", 18)}</span>
  <div class="pipe-step"><span class="pipe-ico">{icon("layers", 20)}</span><b>بنية ومقاطع</b><small>{fmt(c["chapters"])} فصلاً · {fmt(c["sections"])} قسماً · {fmt(c["passages"])} مقطعاً</small></div>
  <span class="pipe-arrow" aria-hidden="true">{icon("chevron-left", 18)}</span>
  <div class="pipe-step"><span class="pipe-ico">{icon("spark", 20)}</span><b>استخراج وتحقق</b><small>عناصر · ادعاءات · أسماء علمية</small></div>
  <span class="pipe-arrow" aria-hidden="true">{icon("chevron-left", 18)}</span>
  <div class="pipe-step"><span class="pipe-ico">{icon("database", 20)}</span><b>قاعدة وتصديرات</b><small>SQLite · JSON · Parquet · RAG</small></div>
</div>'''
        download_preview = f'''
<article class="data-card">
  <h3>{icon("download", 19)} حمّل البيانات</h3>
  <p class="small muted">نسخ عامة جاهزة (صفحات 11–598 فقط). كل الملفات متاحة أيضاً مجمّعة في مركز التحميل.</p>
  <ul class="download-list">
    <li><a href="downloads/pmkb_public.sqlite" download><span class="file-ico">{icon("database", 17)}</span><div><b>pmkb_public.sqlite</b><small>قاعدة SQLite كاملة مع بحث FTS5 وجداول التحقق</small></div><span class="dl-arrow">{icon("download", 16)}</span></a></li>
    <li><a href="downloads/pmkb-public-jsonl.zip" download><span class="file-ico">{icon("file", 17)}</span><div><b>JSONL — كل الجداول</b><small>سطر JSON لكل سجل؛ مناسب للبرمجة وRAG</small></div><span class="dl-arrow">{icon("download", 16)}</span></a></li>
    <li><a href="downloads/pmkb-public-parquet.zip" download><span class="file-ico">{icon("layers", 17)}</span><div><b>Parquet</b><small>جاهز لمستودعات البيانات والتحليل</small></div><span class="dl-arrow">{icon("download", 16)}</span></a></li>
    <li><a href="downloads/pmkb-public-rag.zip" download><span class="file-ico">{icon("network", 17)}</span><div><b>مجموعة RAG</b><small>{fmt(len(jl(ROOT / "data/exports/rag/corpus_public.jsonl")))} مقطعاً عاماً للفهرسة الدلالية</small></div><span class="dl-arrow">{icon("download", 16)}</span></a></li>
    <li><a href="downloads/pmkb-public-images.zip" download><span class="file-ico">{icon("image", 17)}</span><div><b>الصور الحرة</b><small>الصور الخارجية بتراخيصها وملف النسب</small></div><span class="dl-arrow">{icon("download", 16)}</span></a></li>
    <li><a href="data/index.html">{icon("database", 17)}<div><b>كل الملفات والأمثلة</b><small>SQL · Python · Node.js · Android · RAG · CLI</small></div><span class="dl-arrow">{icon("arrow-left", 16)}</span></a></li>
  </ul>
</article>'''
        code_sample = '''-- بحث عربي مطبّع عبر FTS5 (يتجاهل التشكيل والهمزات والتاء المربوطة)
SELECT kind, title, substr(body, 1, 160) AS snippet
FROM search_docs
WHERE doc_id IN (
  SELECT rowid FROM search_fts
  WHERE search_fts MATCH '"الحبه"* AND "السودا"*'
)
LIMIT 5;

-- العناصر الأكثر ذكراً مع حالة التحقق العلمي
SELECT e.name_ar, e.scientific_name, e.mentions,
       t.verification_status, t.accepted_name, t.family
FROM entities e
LEFT JOIN taxonomy_verifications t USING (entity_id)
ORDER BY e.mentions DESC
LIMIT 8;'''
        code_card = f'''
<article class="data-card">
  <h3>{icon("code", 19)} جرّب البيانات</h3>
  <div class="code-wrap">
    <button class="copy-btn" type="button" data-copy="#homeCode" data-copy-msg="تم نسخ مثال SQL">نسخ</button>
    <pre class="code-block" id="homeCode">{esc(code_sample)}</pre>
  </div>
  <div class="cta-row"><a class="btn btn-soft btn-sm" href="data/index.html#usage">أمثلة Python و Node.js و Android {icon("arrow-left", 14)}</a></div>
</article>'''
        limits_card = f'''
<article class="data-card">
  <h3>{icon("shield", 19)} المنهجية والحدود</h3>
  <ul class="check-list">
    <li><span class="ci">{icon("check", 12)}</span><span><b>تحقق خارجي من الأسماء العلمية:</b> {fmt(c["taxonomy"])} اسماً لاتينياً/كيميائياً في التصدير العام فُحص عبر GBIF وiNaturalist وPubChem؛ لكن تعيين الاسم العربي التاريخي على النوع يبقى تقدير المشروع.</span></li>
    <li><span class="ci warn">{icon("alert", 12)}</span><span><b>لا تخريج خارجي ولا أحكام:</b> حقول <code>grade*</code> فارغة عمداً. حواشي المحقق مفصولة عن المتن العام ومحفوظة محلياً فقط ولا تُنشر.</span></li>
    <li><span class="ci warn">{icon("alert", 12)}</span><span><b>استخراج آلي:</b> الادعاءات والبطاقات والعلاقات والوصفات مستخرجة بقواعد <code>rule_based_v1</code> وتحتاج مراجعة بشرية خبيرة؛ حالة الدليل الحديث <code>not_reviewed</code> افتراضاً.</span></li>
    <li><span class="ci">{icon("check", 12)}</span><span><b>الصور توضيحية:</b> {fmt(c["images"])} صورة حرة الترخيص مرتبطة بعناصر التصدير العام، وليست تحققاً تصنيفياً ولا صوراً من الطبعة.</span></li>
  </ul>
  <div class="cta-row"><a class="btn btn-soft btn-sm" href="about/index.html">المنهجية الكاملة {icon("arrow-left", 14)}</a></div>
</article>'''
        search_cta = f'''
<section class="section">
  <div class="container">
    <div class="split-cta">
      <div><span class="kicker">بحث فوري</span><h3>ابحث في {fmt(c["entities"])} عنصراً و{fmt(c["cards"])} بطاقة و{fmt(c["passages"])} مقطعاً و{fmt(c["claims"])} جملة</h3>
      <p>بحث عربي يتجاهل التشكيل والهمزات والتاء المربوطة والألف المقصورة، ويعمل مباشرة في المتصفح على صفحة واحدة.</p></div>
      <div class="cta-row"><a class="btn btn-primary" href="search/index.html">{icon("search", 17)} افتح البحث الشامل</a><a class="btn btn-ghost" href="data/index.html">{icon("download", 17)} حمّل القاعدة</a></div>
    </div>
  </div>
</section>'''
        body = hero + stats_html + f'''
<section class="section" id="explore">
  <div class="container">
    <div class="section-head"><div><span class="kicker">محتوى الموسوعة</span><h2>ماذا تضم <span class="grad">الموسوعة؟</span></h2><p>ثمانية أبواب تغطي النص والبنية والمعرفة والبيانات، وكل باب يقود إلى صفحاته التفصيلية الدائمة.</p></div><div class="section-count"><b>{fmt(c["entities"])}</b> عنصراً · <b>{fmt(c["passages"])}</b> مقطعاً</div></div>
    <div class="grid feature-grid">{feature_html}</div>
  </div>
</section>
<section class="section section-alt">
  <div class="container">
    <div class="section-head"><div><span class="kicker">تصفح سريع</span><h2>أنواع <span class="grad">العناصر</span></h2><p>اختر نوعاً لتصفية صفحة العناصر، أو ابدأ من الأكثر ذكراً في الكتاب.</p></div></div>
    <div class="grid type-grid">{types_html}</div>
    <div style="height:1.6rem"></div>
    <div class="section-head"><div><span class="kicker">الأكثر ذكراً</span><h2>عناصر <span class="grad">تتردد في المتن</span></h2><p>مرتبة حسب عدد الإشارات المرصودة في المقاطع العامة (ص 11–598).</p></div><div class="section-count"><a href="entities/index.html">كل العناصر {icon("arrow-left", 13)}</a></div></div>
    <div class="top-list">{top_html}</div>
  </div>
</section>
<section class="section" id="method">
  <div class="container">
    <div class="section-head"><div><span class="kicker">كيف بُنيت الموسوعة؟</span><h2>ثلاث طبقات <span class="grad">لا تُخلط</span></h2><p>نحفظ النص الخام كما خرج من المحرك، ثم النص المنظّم للمؤلف، ثم المعرفة المختصرة المستخرجة بعناية فاصلة بين القول والحديث والرأي.</p></div><div class="section-count"><a href="about/index.html">المنهجية الكاملة {icon("arrow-left", 13)}</a></div></div>
    {layers_html}
    <div style="height:1.4rem"></div>
    {pipeline_html}
  </div>
</section>
<section class="section section-alt" id="data">
  <div class="container">
    <div class="section-head"><div><span class="kicker">البيانات والاستخدام</span><h2>قاعدة بيانات <span class="grad">جاهزة للاستخدام</span></h2><p>صفحة مستقلة للمنهجية والحدود، ومركز تحميل يجمع القاعدة والتصديرات والصور مع أمثلة بلغات متعددة.</p></div><div class="section-count"><b>{fmt(c["tables"])}</b> جدولاً · <b>{fmt(c["claims"])}</b> جملة</div></div>
    <div class="data-grid">{download_preview}{code_card}{limits_card}{self._home_stats_card()}</div>
  </div>
</section>
{search_cta}
'''
        jsonld = [
            {"@context": "https://schema.org", "@type": "WebSite", "@id": self.base + "/#website", "name": "موسوعة الطب النبوي",
             "alternateName": "Prophetic Medicine Knowledge Base", "url": self.base + "/", "inLanguage": "ar", "description": self.cfg.get("description"),
             "publisher": {"@type": "Organization", "name": "Prophetic-Medicine-KB contributors", "url": self.repo,
                            "logo": {"@type": "ImageObject", "url": self.abs_asset("assets/brand/icon-512.png")}},
             "potentialAction": {"@type": "SearchAction", "target": {"@type": "EntryPoint", "urlTemplate": self.base + "/search/?q={search_term_string}"},
                                  "query-input": "required name=search_term_string"}},
            self._dataset_ld(),
            self.crumbs_ld([("الرئيسية", self.base + "/")]),
        ]
        title = f"موسوعة الطب النبوي — قاعدة معرفة رقمية لكتاب الطب النبوي لابن قيم الجوزية"
        desc = self.cfg.get("description") or "موسوعة الطب النبوي"
        self.write("index.html", self.layout(path="index.html", title=title, desc=desc, body=body, page="home", active="",
                                             jsonld=jsonld, og_image=self.abs_asset("assets/brand/og-image.png")))
        self.add_page("index.html", 1.0, "weekly")

    def _home_stats_card(self) -> str:
        c = self.counts
        tiles = [("tables", fmt(c["tables"]), "جدولاً في SQLite"), ("passages", fmt(c["passages"]), "مقطعاً منظّماً"),
                 ("claims", fmt(c["claims"]), "جملة مصنّفة"), ("hadiths", fmt(c["hadiths"]), "حديثاً مستخرجاً"),
                 ("quran", fmt(c["quran"]), "مرجعاً قرآنياً"), ("entities", fmt(c["entities"]), "عنصراً معرفياً"),
                 ("images", fmt(c["images"]), "صورة حرة الترخيص"), ("taxonomy", fmt(c["taxonomy"]), "اسماً متحققاً"),
                 ("relations", fmt(c["relations"]), "علاقة تلازم"), ("cards", fmt(c["cards"]), "بطاقة اقتباسية"),
                 ("recipes", fmt(c["recipes"]), "وصفة/رقية مرشحة"), ("safety", fmt(c["safety"]), "ملاحظة سلامة")]
        tiles_html = "".join(f'<div class="ss-item"><b>{v}</b><small>{esc(l)}</small></div>' for _, v, l in tiles)
        return (f'<article class="data-card"><h3>{icon("layers", 19)} ما تحتويه القاعدة؟</h3><div class="schema-stats">{tiles_html}</div>'
                f'<p class="fine">ثلاث طبقات لا تُخلط: النص الخام (OCR) ← النص المنظّم (فصول/مقاطع) ← المعرفة المختصرة (بطاقات/ادعاءات/علاقات). حقل بحث مطبّع منفصل للعربية (FTS5).</p>'
                f'<div class="cta-row"><a class="btn btn-soft btn-sm" href="data/index.html">مركز التحميل {icon("arrow-left", 14)}</a></div></article>')

    def _dataset_ld(self) -> dict[str, Any]:
        c = self.counts
        return {
            "@context": "https://schema.org", "@type": "Dataset", "name": "موسوعة الطب النبوي — قاعدة معرفة رقمية",
            "alternateName": "Prophetic Medicine Knowledge Base", "description": self.cfg.get("description"),
            "url": self.base + "/", "sameAs": self.repo, "inLanguage": "ar", "version": self.version,
            "dateModified": self.build_date, "license": "https://creativecommons.org/licenses/by/4.0/",
            "creator": {"@type": "Organization", "name": "Prophetic-Medicine-KB contributors", "url": self.repo},
            "isBasedOn": {"@type": "Book", "name": "الطب النبوي", "author": {"@type": "Person", "name": "ابن قيم الجوزية"},
                           "inLanguage": "ar"},
            "keywords": self.cfg.get("keywords") or [],
            "distribution": [
                {"@type": "DataDownload", "name": "SQLite (public)", "encodingFormat": "application/vnd.sqlite3",
                 "contentUrl": self.base + "/downloads/pmkb_public.sqlite", "contentSize": self._dl_size("pmkb_public.sqlite")},
                {"@type": "DataDownload", "name": "JSONL", "encodingFormat": "application/zip", "contentUrl": self.base + "/downloads/pmkb-public-jsonl.zip"},
                {"@type": "DataDownload", "name": "Parquet", "encodingFormat": "application/zip", "contentUrl": self.base + "/downloads/pmkb-public-parquet.zip"},
                {"@type": "DataDownload", "name": "Images (licensed)", "encodingFormat": "application/zip", "contentUrl": self.base + "/downloads/pmkb-public-images.zip"},
            ],
            "measurementTechnique": "Local Arabic OCR (Nuqta-Arabic-OCR 0.8B) + rule-based extraction + external name verification (GBIF, iNaturalist, PubChem)",
            "variableMeasured": [{"@type": "PropertyValue", "name": "entities", "value": c["entities"]},
                                  {"@type": "PropertyValue", "name": "passages", "value": c["passages"]},
                                  {"@type": "PropertyValue", "name": "hadiths", "value": c["hadiths"]},
                                  {"@type": "PropertyValue", "name": "claims", "value": c["claims"]}],
        }

    def _dl_size(self, name: str) -> int:
        for d in self.downloads:
            if d["name"] == name:
                return d["size"]
        p = OUT / "downloads" / name
        return p.stat().st_size if p.exists() else 0

    # ---- entity pages ----
    def build_entities_index(self) -> None:
        path = "entities/index.html"
        prefix = self.prefix_for(path)
        chips = [f'<button type="button" class="chip is-active" data-chip="">{icon("layers", 14)} الكل <span class="n">{fmt(self.counts["entities"])}</span></button>']
        for t in self.stats["byType"]:
            chips.append(f'<button type="button" class="chip" data-chip="{esc(t["type"])}">{icon(t["icon"], 14)} {esc(t["plural"])} <span class="n">{fmt(t["count"])}</span></button>')
        cards_html = []
        for e in self.entities:
            eid = e["entity_id"]
            tm = TYPE_META.get(e["entity_type"], {"plural": e["entity_type"], "icon": "leaf"})
            t = self.thumb.get(eid)
            card = self.card_by_eid.get(eid)
            summary = (card or {}).get("summary_ar") or ""
            tax = self.tax_by_eid.get(eid)
            verified = tax and tax["verification_status"] in TAX_RESOLVED
            al = self.aliases_by_eid.get(eid, [])
            q = norm_search(" ".join([e["name_ar"], e.get("scientific_name") or "", self.categories.get(e.get("category_id"), {}).get("name_ar") or "", tm.get("ar", ""), *al[:6], summary[:180]]))
            media = (self.entity_img(prefix, eid) if t else f'<div class="ec-fallback">{icon(tm["icon"], 46)}</div>')
            check = f'<span class="ec-check is-verified">{icon("check", 12)} متحقق</span>' if verified else (f'<span class="ec-check">{esc(TAX_STATUS.get(tax["verification_status"], ""))}</span>' if tax else "")
            sci_line = ""
            if e.get("scientific_name"):
                sci_line = f'<em>{esc(e["scientific_name"])}</em>' + (f' {self.badge("badge-brand", SCI_STATUS.get(e["scientific_name_status"], ""))}' if e.get("scientific_name_status") else "")
            else:
                sci_line = f"<span>{esc(tm.get('ar', e['entity_type']))}</span>"
            cards_html.append(f'''<a class="entity-card" href="{prefix}entities/{esc(eid)}/index.html" data-item data-type="{esc(e["entity_type"])}" data-keys="{esc(e["entity_type"])}" data-q="{esc(q)}">
  <div class="ec-media">{media}<span class="ec-type">{icon(tm["icon"], 13)} {esc(tm.get("ar", e["entity_type"]))}</span>{check}</div>
  <div class="ec-body"><h3>{esc(e["name_ar"])}</h3><div class="ec-sci">{sci_line}</div><div class="ec-kicker">{esc(self.categories.get(e.get("category_id"), {}).get("name_ar") or ((card or {}).get("category_name_ar") or ""))}</div>
  <p class="ec-summary">{esc(snippet(summary, 150)) or "—"}</p>
  <div class="ec-foot"><span>{icon("quote", 12)} <b>{fmt(e.get("mentions"))}</b> إشارة</span><span>{icon("file", 12)} <b>{fmt(e.get("page_count"))}</b> صفحة{e.get("first_page") and " · ص " + esc(e["first_page"]) or ""}</span></div></div></a>''')
        body = self.page_head(prefix, [("الرئيسية", "index.html"), ("العناصر", None)], kicker="العناصر المعرفية",
                              title='موسوعة <span class="grad">العناصر</span>',
                              lead="نباتات وأغذية وأمراض وأعضاء وطرق علاج وأعلام وكتب… لكل عنصر صفحة دائمة تجمع بطاقته الاقتباسية، وصورته الموثقة الترخيص، وتحقق اسمه العلمي، ومقاطعه من الكتاب.",
                              meta_html=f'<span class="stat-pill">{icon("leaf", 14)} <b>{fmt(self.counts["entities"])}</b> عنصراً</span><span class="stat-pill">{icon("spark", 14)} <b>{fmt(self.counts["taxonomy"])}</b> اسم علمي متحقق</span><span class="stat-pill">{icon("image", 14)} <b>{fmt(self.counts["images"])}</b> صورة حرة</span>')
        body += f'''
<section class="section">
  <div class="container">
    <div class="toolbar">
      <div class="field field-search">{icon("search", 18)}<input type="search" data-filter-input placeholder="ابحث باسم العنصر أو الاسم العلمي أو المرادف…" aria-label="بحث العناصر" autocomplete="off"></div>
    </div>
    <div class="chips" role="group" aria-label="تصفية حسب النوع">{"".join(chips)}</div>
    <p class="fine" style="margin-bottom:.8rem">عرض <b data-filter-count>{fmt(self.counts["entities"])}</b> عنصراً · اضغط أي بطاقة لفتح صفحتها الكاملة.</p>
    <div class="grid entity-grid" data-list>{"".join(cards_html)}</div>
    <div class="empty" data-filter-empty hidden>لا توجد عناصر مطابقة. جرّب كلمة أخرى أو أعد التصفية.</div>
  </div>
</section>'''
        title = f"العناصر المعرفية — موسوعة الطب النبوي ({fmt(self.counts['entities'])} عنصراً)"
        desc = "تصفح جميع عناصر موسوعة الطب النبوي: نباتات وأغذية وأمراض وأعضاء وطرق علاج وأعلام وكتب مع بطاقات اقتباسية وصور وبيانات تحقق علمي."
        jsonld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "العناصر المعرفية", "url": self.clean_url(path), "inLanguage": "ar",
                   "isPartOf": {"@id": self.base + "/#website"},
                   "mainEntity": {"@type": "ItemList", "numberOfItems": len(self.entities),
                                  "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": self.clean_url(f"entities/{e['entity_id']}/index.html"), "name": e["name_ar"]} for i, e in enumerate(self.entities[:40])]}},
                  self.crumbs_ld([("الرئيسية", self.base + "/"), ("العناصر", self.clean_url(path))])]
        self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="entities", active="entities", jsonld=jsonld))
        self.add_page(path, 0.9, "weekly")

    def build_entity_pages(self) -> None:
        for e in self.entities:
            eid = e["entity_id"]
            path = f"entities/{eid}/index.html"
            prefix = self.prefix_for(path)
            tm = TYPE_META.get(e["entity_type"], {"ar": e["entity_type"], "plural": e["entity_type"], "icon": "leaf"})
            card = self.card_by_eid.get(eid)
            tax = self.tax_by_eid.get(eid)
            aw = e.get("entity_type")
            cat_name = self.categories.get(e.get("category_id"), {}).get("name_ar") or (card or {}).get("category_name_ar") or ""
            mentions = self.mentions_by_eid.get(eid, [])
            summary = (card or {}).get("summary_ar") or ""
            aliases = self.aliases_by_eid.get(eid, [])
            # page head
            crumbs = [("الرئيسية", "index.html"), ("العناصر", "entities/index.html"), (e["name_ar"], None)]
            meta = [f'<span class="badge badge-brand">{icon(tm["icon"], 12)} {esc(tm["ar"])}</span>']
            if cat_name:
                meta.append(f'<span class="badge badge-muted">{esc(cat_name)}</span>')
            if e.get("scientific_name_status"):
                meta.append(self.badge("badge-brand", SCI_STATUS.get(e["scientific_name_status"], e["scientific_name_status"])))
            if tax:
                meta.append(self.badge("badge-ok" if tax["verification_status"] in TAX_RESOLVED else "badge-warn", TAX_STATUS.get(tax["verification_status"], tax["verification_status"]), "check" if tax["verification_status"] in TAX_RESOLVED else None))
            if e.get("has_dedicated_section"):
                meta.append(self.badge("badge-gold", "له قسم مخصص في الفهرس", "book"))
            sci_line = ""
            if e.get("scientific_name"):
                sci_line = f'<p class="lead" style="direction:ltr;text-align:right;unicode-bidi:isolate"><em style="font-family:Georgia,serif;color:var(--brand);font-size:1.12em">{esc(e["scientific_name"])}</em></p>'
            head = (f'<section class="page-head"><div class="container">{self.crumbs(prefix, crumbs)}'
                    f'<span class="kicker">عنصر معرفي · {esc(tm["plural"])}</span><h1>{esc(e["name_ar"])}</h1>{sci_line}'
                    + (f'<div class="alias-list" style="margin:.5rem 0 .8rem">{"".join(f"<span class=alias>{esc(a)}</span>" for a in aliases[:14])}</div>' if aliases else "")
                    + f'<div class="page-meta">{self.badge("badge-muted", tm["ar"], tm["icon"])}{self.badge("badge-muted", cat_name) if cat_name else ""}'
                    + (self.badge("badge-ok", TAX_STATUS.get(tax["verification_status"], ""), "check") if tax and tax["verification_status"] in TAX_RESOLVED else (self.badge("badge-warn", TAX_STATUS.get(tax["verification_status"], "")) if tax else ""))
                    + f'</div></div></section>')
            # aside
            t = self.thumb.get(eid)
            if t:
                credit = f'صورة توضيحية مرشحة · المؤلف: {esc(t["author"])} · الترخيص: ' + (f'<a href="{esc(t["licenseUrl"])}" target="_blank" rel="noopener">{esc(t["license"])}</a>' if t["licenseUrl"] else esc(t["license"])) + (f' · <a href="{esc(t["pageUrl"])}" target="_blank" rel="noopener">صفحة المصدر</a>' if t["pageUrl"] else "") + (f' · <a href="{esc(t["sourceUrl"])}" target="_blank" rel="noopener">الملف</a>' if t["sourceUrl"] else "")
                media = f'<figure class="media-card" style="margin:0">{self.entity_img(prefix, eid, eager=True)}<figcaption class="credit">{credit}<br>ليست تحققاً تصنيفياً ولا صورة من الطبعة.</figcaption></figure>'
            else:
                media = f'<div class="media-card"><div class="media-fallback">{icon(tm["icon"], 58)}</div><div class="credit">لا تتوفر صورة حرة الترخيص لهذا العنصر بعد.</div></div>'
            benefits_html = self.benefits_panel(prefix, card)
            benefits_n = len(self.card_benefits(card))
            toc_entries = [("summary", "الخلاصة الاقتباسية")]
            if benefits_html:
                toc_entries.append(("benefits", f"الفوائد والمنافع ({fmt(benefits_n)})"))
            toc_entries += [("verify", "التعريف والتحقق العلمي"), ("mentions", f"في الكتاب ({fmt(len(mentions))} إشارة)"),
                            ("related", "علاقات التلازم"), ("safety", "ملاحظات السلامة")]
            toc = f'''<nav class="panel" aria-label="محتويات الصفحة"><h2 class="panel-title">{icon("layers", 16)} في هذه الصفحة</h2><div class="toc-list">
{"".join(f'<a href="#{k}"><span class="num">{i + 1:02d}</span> {esc(lbl)}</a>' for i, (k, lbl) in enumerate(toc_entries))}</div></nav>'''
            quick = f'''<div class="panel"><h2 class="panel-title">{icon("info", 16)} بطاقة سريعة</h2><div class="stats-row">
<span class="stat-pill">{icon("quote", 14)} <b>{fmt(e.get("mentions"))}</b> إشارة</span>
<span class="stat-pill">{icon("passage", 14)} <b>{fmt(e.get("passage_count"))}</b> مقطعاً</span>
<span class="stat-pill">{icon("file", 14)} <b>{fmt(e.get("page_count"))}</b> صفحة</span>
{f'<span class="stat-pill">أول ظهور: ص <b>{esc(e.get("first_page"))}</b></span>' if e.get("first_page") else ""}
{f'<span class="stat-pill">ثقة البطاقة: <b>{round(float(card.get("card_confidence") or 0) * 100)}%</b></span>' if card and card.get("card_confidence") is not None else ""}
</div><div class="cta-row" style="margin-top:.7rem"><button type="button" class="btn btn-soft btn-sm" data-copy-link>{icon("link", 14)} نسخ رابط الصفحة</button><a class="btn btn-soft btn-sm" href="{prefix}entities/index.html">كل العناصر</a></div></div>'''
            # main blocks
            summary_html = ""
            if summary:
                srcs = (self.card_passages.get(card["card_id"], {}) or {}).get("summary_source", [])[:4] if card else []
                src_links = "".join(f'<a class="page-pill" href="{prefix}passages/{esc(pid)}/index.html">ص {esc(self.passage_by_id[pid]["page_number"])}</a>' for pid in srcs if pid in self.passage_by_id)
                summary_html = f'''<section class="panel" id="summary"><h2 class="panel-title">{icon("book-open", 16)} الخلاصة الاقتباسية من الكتاب</h2>
<div class="quote-block"><p>{esc(summary)}</p></div>
<div class="src-line">{("بطاقة " + esc(card["card_id"])) if card else ""}{(" · " + self.badge("badge-muted", "استخراج حرفي آلي يحتاج مراجعة", "info")) if card else ""}{(" · المصادر: " + src_links) if src_links else ""}</div></section>'''
            # mentions
            m_html = []
            for m in mentions[:24]:
                p = self.passage_by_id.get(m["passage_id"])
                if not p:
                    continue
                pm = self.passage_meta[self.pidx[p["passage_id"]]]
                alias = m.get("alias_matched") or ""
                m_html.append(f'''<article class="mention-card"><div class="mention-top"><a class="page-pill" href="{prefix}passages/{esc(p["passage_id"])}/index.html">{icon("file", 12)} ص {esc(p["page_number"])}</a>{f'<span class="page-pill">{esc(pm["section"] or pm["chapter"])}</span>' if (pm["section"] or pm["chapter"]) else ""}{f'<span class="badge badge-muted">اللفظ: {esc(alias)}</span>' if alias else ""}<a class="link-btn" href="{prefix}passages/{esc(p["passage_id"])}/index.html">المقطع كاملاً {icon("arrow-left", 13)}</a></div><div class="mention-text">{hl_alias(p["text"], alias)}</div></article>''')
            more_mentions = ""
            if len(mentions) > 24:
                rest = []
                for m in mentions[24:]:
                    p = self.passage_by_id.get(m["passage_id"])
                    if not p:
                        continue
                    pm = self.passage_meta[self.pidx[p["passage_id"]]]
                    alias = m.get("alias_matched") or ""
                    rest.append(f'''<article class="mention-card"><div class="mention-top"><a class="page-pill" href="{prefix}passages/{esc(p["passage_id"])}/index.html">{icon("file", 12)} ص {esc(p["page_number"])}</a>{f'<span class="page-pill">{esc(pm["section"] or pm["chapter"])}</span>' if (pm["section"] or pm["chapter"]) else ""}{f'<span class="badge badge-muted">اللفظ: {esc(alias)}</span>' if alias else ""}<a class="link-btn" href="{prefix}passages/{esc(p["passage_id"])}/index.html">المقطع كاملاً {icon("arrow-left", 13)}</a></div><div class="mention-text">{hl_alias(p["text"], alias)}</div></article>''')
                more_mentions = f'<details style="margin-top:.6rem"><summary class="link-btn" style="cursor:pointer">عرض بقية الإشارات ({fmt(len(mentions) - 24)} إشارة)</summary><div class="list-stack" style="margin-top:.6rem">{"".join(rest)}</div></details>'
            mentions_html = f'''<section class="panel" id="mentions"><h2 class="panel-title">{icon("passage", 16)} في الكتاب — {fmt(len(mentions))} إشارة ضمن {fmt(e.get("passage_count"))} مقطعاً</h2>
<p class="fine" style="margin-bottom:.7rem">المقاطع من متن المؤلف (ص 11–598) مع تظليل اللفظ المطابق. كل مقطع يقود إلى صفحته الدائمة التي تجمع الادعاءات والأحاديث والآيات المرتبطة.</p>
{f'<div class="list-stack">{"".join(m_html)}</div>{more_mentions}' if m_html else '<div class="empty-mini">لم تُرصد إشارات لهذا العنصر في المقاطع العامة.</div>'}</section>'''
            related = self.related_by_eid.get(eid, [])
            related_html = f'''<section class="panel" id="related"><h2 class="panel-title">{icon("network", 16)} علاقات التلازم ({fmt(len(related))} علاقة)</h2>
<p class="fine" style="margin-bottom:.6rem">علاقات مصاحبة آلية في المقاطع (وليست حكماً طبياً)؛ حجم الرقم = قوة التلازم.</p>{self.relation_chips(prefix, eid, 24)}{f'<p class="fine" style="margin-top:.5rem">عرض أقوى 24 علاقة من أصل {fmt(len(related))}.</p>' if len(related) > 24 else ""}</section>'''
            snotes = self.safety_by_eid.get(eid, [])
            safety_html = f'''<section class="panel" id="safety"><h2 class="panel-title">{icon("shield", 16)} ملاحظات السلامة ({fmt(len(snotes))})</h2>{self.safety_list(prefix, snotes)}</section>'''
            aside_links = []
            if card:
                aside_links.append(f'<a href="{prefix}cards/{esc(card["card_id"])}/index.html">صفحة البطاقة الاقتباسية <span class="n">{esc(card["card_id"])}</span></a>')
            if e.get("toc_section_id") and e["toc_section_id"] in self.section_by_id:
                sec = self.section_by_id[e["toc_section_id"]]
                ch = self.chapter_by_id.get(sec.get("chapter_id") or "")
                if ch:
                    aside_links.append(f'<a href="{prefix}chapters/{esc(ch["chapter_id"])}/index.html">الفصل: {esc(snippet(ch["title"], 42))} <span class="n">ص {esc(ch.get("page_start"))}</span></a>')
            if mentions:
                first_pid = mentions[0]["passage_id"]
                aside_links.append(f'<a href="{prefix}passages/{esc(first_pid)}/index.html">أول إشارة في المتن <span class="n">ص {esc(self.passage_by_id[first_pid]["page_number"])}</span></a>')
            aside_links_html = f'<div class="panel"><h2 class="panel-title">{icon("link", 16)} روابط ذات صلة</h2><div class="aside-links">{"".join(aside_links)}</div></div>' if aside_links else ""
            body = head + f'''<div class="detail-wrap"><div class="container detail-layout">
<div class="detail-main">{summary_html}{benefits_html}<section class="panel" id="verify"><h2 class="panel-title">{icon("spark", 16)} التعريف والتحقق العلمي</h2>{self.tax_block(e, prefix)}</section>{mentions_html}{related_html}{safety_html}</div>
<aside class="detail-aside">{media}{quick}{toc}{aside_links_html}</aside>
</div></div>'''
            sci = e.get("scientific_name")
            title = f"{e['name_ar']}" + (f" ({sci})" if sci else "") + f" — {tm['ar']} · موسوعة الطب النبوي"
            desc = snippet(f"{e['name_ar']} — {tm['ar']}{' · ' + cat_name if cat_name else ''}: {summary or (card or {}).get('summary_ar') or 'صفحة العنصر في موسوعة الطب النبوي'}", 160)
            entity_ld = {"@context": "https://schema.org", "@type": "DefinedTerm", "name": e["name_ar"], "alternateName": aliases or None,
                         "description": summary or None, "url": self.clean_url(path), "inLanguage": "ar",
                         "inDefinedTermSet": {"@type": "DefinedTermSet", "name": "موسوعة الطب النبوي", "url": self.base + "/"},
                         "termCode": eid}
            same = []
            if sci:
                entity_ld["additionalProperty"] = [{"@type": "PropertyValue", "name": "scientificName", "value": sci},
                                                     {"@type": "PropertyValue", "name": "scientificNameStatus", "value": e.get("scientific_name_status")}]
            if tax:
                if tax.get("gbif_usage_key"):
                    same.append(f"https://www.gbif.org/species/{tax['gbif_usage_key']}")
                if tax.get("inat_taxon_id"):
                    same.append(f"https://www.inaturalist.org/taxa/{tax['inat_taxon_id']}")
                if tax.get("pubchem_cid"):
                    same.append(f"https://pubchem.ncbi.nlm.nih.gov/compound/{tax['pubchem_cid']}")
            if same:
                entity_ld["sameAs"] = same
            entity_ld = {k: v for k, v in entity_ld.items() if v is not None}
            jsonld = [entity_ld, self.crumbs_ld([("الرئيسية", self.base + "/"), ("العناصر", self.abs_asset("entities/")), (e["name_ar"], self.clean_url(path))])]
            og_image = self.abs_asset(t["file"]) if t else None
            self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="entity", active="entities", jsonld=jsonld, og_type="article", og_image=og_image))
            self.add_page(path, 0.8 if (e.get("mentions") or 0) >= 5 else 0.6, "monthly")

    # ---- cards ----
    def build_cards_index(self) -> None:
        path = "cards/index.html"
        prefix = self.prefix_for(path)
        cats = Counter(c.get("category_name_ar") or "غير مصنف" for c in self.cards)
        chips = [f'<button type="button" class="chip is-active" data-chip="">{icon("layers", 14)} الكل <span class="n">{fmt(len(self.cards))}</span></button>']
        for catn, n in cats.most_common():
            chips.append(f'<button type="button" class="chip" data-chip="{esc(catn)}">{esc(catn)} <span class="n">{fmt(n)}</span></button>')
        items = []
        for c in self.cards:
            e = self.entity_by_id.get(c["entity_id"], {})
            catn = c.get("category_name_ar") or "غير مصنف"
            q = norm_search(" ".join([c["title"], catn, c.get("summary_ar") or "", e.get("name_ar") or ""]))
            flags = []
            try:
                flags = [FLAG_LABELS.get(x, x) for x in json.loads(c.get("review_flags_json") or "[]")]
            except Exception:  # noqa: BLE001
                pass
            items.append(f'''<a class="kcard" href="{prefix}cards/{esc(c["card_id"])}/index.html" data-item data-keys="{esc(catn)}" data-q="{esc(q)}">
<div class="kcard-head"><span class="kcard-cat">{icon(self.type_icon(e.get("entity_type", "plant")), 13)} {esc(catn)}</span><span class="page-pill">ص {esc(e.get("first_page") or "—")}</span></div>
<h3>{esc(c["title"])}</h3><p class="kcard-quote">{esc(snippet(c.get("summary_ar") or "", 300))}</p>
<div class="kcard-foot"><span>{fmt(len((self.card_passages.get(c["card_id"], {}) or {}).get("summary_source", [])))} مقطعاً مصدرياً{(" · ثقة " + str(round(float(c["card_confidence"]) * 100)) + "%") if c.get("card_confidence") is not None else ""}</span><span class="open-link">فتح البطاقة {icon("arrow-left", 13)}</span></div>{("".join(self.badge("badge-muted", f) for f in flags[:2])) if flags else ""}</a>''')
        body = self.page_head(prefix, [("الرئيسية", "index.html"), ("البطاقات", None)], kicker="البطاقات المعرفية",
                              title='بطاقات <span class="grad">اقتباسية</span> من كلام المؤلف',
                              lead="بطاقات مختصرة مبنية على جُمل مقتبسة حرفياً من متن الكتاب، لكل بطاقة صفحة دائمة ومقاطع مصدرية وصفحات. البطاقات استخراجية آلية وتحتاج مراجعة بشرية خبيرة.",
                              meta_html=f'<span class="stat-pill">{icon("layers", 14)} <b>{fmt(len(self.cards))}</b> بطاقة</span><span class="stat-pill">{icon("quote", 14)} <b>{fmt(sum(1 for c in self.cards if c.get("summary_ar")))}</b> خلاصة اقتباسية</span>')
        body += f'''
<section class="section"><div class="container">
  <div class="toolbar"><div class="field field-search">{icon("search", 18)}<input type="search" data-filter-input placeholder="ابحث في البطاقات (العنوان أو التصنيف أو الخلاصة)…" aria-label="بحث البطاقات" autocomplete="off"></div></div>
  <div class="chips" role="group" aria-label="تصفية حسب التصنيف">{"".join(chips)}</div>
  <p class="fine" style="margin-bottom:.8rem">عرض <b data-filter-count>{fmt(len(self.cards))}</b> بطاقة</p>
  <div class="grid card-grid" data-list>{"".join(items)}</div>
  <div class="empty" data-filter-empty hidden>لا توجد بطاقات مطابقة.</div>
</div></section>'''
        title = f"البطاقات الاقتباسية — موسوعة الطب النبوي ({fmt(len(self.cards))} بطاقة)"
        desc = "بطاقات اقتباسية مستخرجة حرفياً من متن «الطب النبوي» لابن قيم الجوزية مع مقاطعها المصدرية وصفحاتها ومستوى ثقة الاستخراج."
        jsonld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "البطاقات الاقتباسية", "url": self.clean_url(path), "inLanguage": "ar",
                   "isPartOf": {"@id": self.base + "/#website"},
                   "mainEntity": {"@type": "ItemList", "numberOfItems": len(self.cards),
                                  "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": self.clean_url(f"cards/{c['card_id']}/index.html"), "name": c["title"]} for i, c in enumerate(self.cards[:40])]}},
                  self.crumbs_ld([("الرئيسية", self.base + "/"), ("البطاقات", self.clean_url(path))])]
        self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="cards", active="cards", jsonld=jsonld))
        self.add_page(path, 0.8, "weekly")

    def build_card_pages(self) -> None:
        for c in self.cards:
            cid = c["card_id"]
            path = f"cards/{cid}/index.html"
            prefix = self.prefix_for(path)
            eid = c["entity_id"]
            e = self.entity_by_id.get(eid, {})
            cp = self.card_passages.get(cid, {})
            crumbs = [("الرئيسية", "index.html"), ("البطاقات", "cards/index.html"), (c["title"], None)]
            head = self.page_head(prefix, crumbs, kicker="بطاقة معرفية اقتباسية",
                                  title=esc(c["title"]),
                                  lead=f'<a href="{prefix}entities/{esc(eid)}/index.html" style="color:var(--brand);font-weight:600">صفحة العنصر: {esc(e.get("name_ar") or eid)}</a>',
                                  meta_html=self.badge("badge-muted", c.get("category_name_ar") or "غير مصنف", "tag") + self.badge("badge-muted", f"بطاقة {cid}", "layers") + (self.badge("badge-muted", f"ثقة الاستخراج {round(float(c['card_confidence']) * 100)}%") if c.get("card_confidence") is not None else ""))
            srcs = [pid for pid in cp.get("summary_source", []) if pid in self.passage_by_id]
            rels = [pid for pid in cp.get("related_passage", []) if pid in self.passage_by_id and pid not in srcs]
            src_html = ""
            for pid in (srcs + rels)[:8]:
                p = self.passage_by_id[pid]
                pm = self.passage_meta[self.pidx[pid]]
                role = "مصدر الخلاصة" if pid in srcs else "مقطع ذو صلة"
                sub = pm["section"] or pm["chapter"]
                sub_html = f'<span class="page-pill">{esc(sub)}</span>' if sub else ""
                src_html += f'<article class="mention-card"><div class="mention-top"><a class="page-pill" href="{prefix}passages/{esc(pid)}/index.html">{icon("file", 12)} ص {esc(p["page_number"])}</a><span class="badge badge-brand">{esc(role)}</span>{sub_html}<a class="link-btn" href="{prefix}passages/{esc(pid)}/index.html">المقطع كاملاً {icon("arrow-left", 13)}</a></div><div class="mention-text">{esc(snippet(p["text"], 520))}</div></article>'
            flags = []
            try:
                flags = [FLAG_LABELS.get(x, x) for x in json.loads(c.get("review_flags_json") or "[]")]
            except Exception:  # noqa: BLE001
                pass
            flag_html = "".join(self.badge("badge-warn", f, "alert") for f in flags)
            t = self.thumb.get(eid)
            media = f'<figure class="media-card" style="margin:0"><a href="{prefix}entities/{esc(eid)}/index.html">{self.entity_img(prefix, eid)}</a><figcaption class="credit">صورة توضيحية للعنصر <a href="{prefix}entities/{esc(eid)}/index.html">{esc(e.get("name_ar") or eid)}</a>' + (f' · {esc(t["author"])} · {esc(t["license"])}' if t else "") + '</figcaption></figure>' if t else ""
            body = head + f'''<div class="detail-wrap"><div class="container detail-layout"><div class="detail-main">
<section class="panel"><h2 class="panel-title">{icon("quote", 16)} الخلاصة الاقتباسية</h2><div class="quote-block"><p>{esc(c.get("summary_ar") or "")}</p></div>
<div class="src-line">{self.badge("badge-muted", "استخراج حرفي آلي غير مراجع بشرياً", "info")} طريقة الاستخراج: <code>{esc(c.get("summary_method") or "extractive")}</code></div>
<div class="notice notice-info" style="margin-top:.7rem">{icon("info", 17)}<div>هذه البطاقة مبنية على جُمل مقتبسة من متن المؤلف كما وردت في الطبعة المصوّرة؛ قد يتخللها خطأ OCR أو اقتطاع للسياق، والمراجعة البشرية الخبيرة مستحسنة قبل الاستشهاد الأكاديمي.</div></div></section>
{self.benefits_panel(prefix, c)}
<section class="panel"><h2 class="panel-title">{icon("file", 16)} المقاطع المصدرية ({fmt(len(srcs) + len(rels))})</h2>{'<div class="list-stack">' + src_html + '</div>' if src_html else '<div class="empty-mini">لا توجد مقاطع مصدرية مرتبطة في التصدير العام.</div>'}</section>
<section class="panel"><h2 class="panel-title">{icon("info", 16)} بيانات البطاقة</h2><div class="info-grid">
<div class="info-box"><small>معرّف البطاقة</small><b class="mono">{esc(cid)}</b></div>
<div class="info-box"><small>العنصر</small><b><a href="{prefix}entities/{esc(eid)}/index.html">{esc(e.get("name_ar") or eid)}</a></b></div>
<div class="info-box"><small>التصنيف</small><b>{esc(c.get("category_name_ar") or "—")}</b></div>
<div class="info-box"><small>الاسم العلمي</small><b class="mono">{esc(c.get("scientific_name") or "—")}</b></div>
<div class="info-box"><small>حالة التحقق</small><b class="mono">{esc(c.get("verification_status") or "—")}</b></div>
<div class="info-box"><small>حالة الدليل الحديث</small><b class="mono">{esc(c.get("modern_evidence_status") or "not_reviewed")}</b></div>
<div class="info-box"><small>الإشارات (النطاق العام)</small><b>{fmt(c.get("mentions"))}</b></div>
<div class="info-box"><small>المقاطع / الصفحات</small><b>{fmt(c.get("passage_count"))} / {fmt(c.get("page_count"))}</b></div>
</div>{f'<div style="margin-top:.6rem" class="stats-row">{flag_html}</div>' if flag_html else ""}</section>
</div><aside class="detail-aside">{media}<div class="panel"><h2 class="panel-title">{icon("link", 16)} روابط</h2><div class="aside-links"><a href="{prefix}entities/{esc(eid)}/index.html">صفحة العنصر الكاملة <span class="n">{icon("arrow-left", 13)}</span></a><a href="{prefix}cards/index.html">كل البطاقات <span class="n">{fmt(len(self.cards))}</span></a><a href="{prefix}search/index.html">البحث الشامل <span class="n">{icon("search", 13)}</span></a></div></div><div class="panel"><h2 class="panel-title">{icon("info", 16)} ملاحظة المنهج</h2><p class="fine">البطاقات استخراجية: لا تُضيف معلومات من خارج الكتاب، ولا تحتوي أحكاماً حديثية ولا معلومات طبية حديثة. راجع <a href="{prefix}about/index.html" style="color:var(--brand)">صفحة المنهجية</a>.</p></div></aside></div></div>'''
            title = f"بطاقة {c['title']} — {snippet(c.get('summary_ar') or '', 70)}"
            desc = snippet(c.get("summary_ar") or f"بطاقة اقتباسية للعنصر {c['title']} من موسوعة الطب النبوي", 160)
            ld = [{"@context": "https://schema.org", "@type": "CreativeWork", "name": f"بطاقة اقتباسية: {c['title']}", "text": c.get("summary_ar") or "",
                   "url": self.clean_url(path), "inLanguage": "ar", "isPartOf": {"@id": self.base + "/#website"},
                   "about": {"@type": "Thing", "name": e.get("name_ar") or c["title"], "url": self.clean_url(f"entities/{eid}/index.html")}},
                  self.crumbs_ld([("الرئيسية", self.base + "/"), ("البطاقات", self.abs_asset("cards/")), (c["title"], self.clean_url(path))])]
            self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="card", active="cards", jsonld=ld, og_type="article"))
            self.add_page(path, 0.6, "monthly")

    # ---- chapters ----
    def build_chapters_index(self) -> None:
        path = "chapters/index.html"
        prefix = self.prefix_for(path)
        cards = []
        for ch in self.chapters:
            chid = ch["chapter_id"]
            pcount = sum(1 for p in self.passages if p.get("chapter_id") == chid)
            scount = sum(1 for s in self.sections if s.get("chapter_id") == chid)
            secs = [s["title"] for s in self.sections if s.get("chapter_id") == chid][:4]
            cards.append(f'''<a class="chapter-card" href="{prefix}chapters/{esc(chid)}/index.html"><div class="chapter-num">{esc(ch.get("chapter_number") or "•")}</div><div class="chapter-body"><h3>{esc(ch["title"])}</h3>
<div class="chapter-meta"><span>{icon("file", 12)} ص {esc(ch.get("page_start"))}–{esc(ch.get("page_end"))}</span><span>{icon("layers", 12)} <b>{fmt(scount)}</b> قسماً</span><span>{icon("passage", 12)} <b>{fmt(pcount)}</b> مقطعاً</span></div>
<div class="chapter-sections">{esc(" · ".join(secs) if secs else "—")}</div></div><span class="go-arrow">{icon("arrow-left", 18)}</span></a>''')
        body = self.page_head(prefix, [("الرئيسية", "index.html"), ("الفصول", None)], kicker="هيكل الكتاب",
                              title='الفصول <span class="grad">والأقسام</span>',
                              lead=f"الفهرس المدمج في النسخة المصوّرة ({fmt(len(self.chapters))} فصلاً و{fmt(len(self.sections))} قسماً) بعد مطابقته مع العناوين المستخرجة من OCR. اضغط أي فصل لقراءة مقاطعه مرتبة بحسب الأقسام.",
                              meta_html=f'<span class="stat-pill">{icon("book", 14)} <b>{fmt(len(self.chapters))}</b> فصلاً</span><span class="stat-pill">{icon("layers", 14)} <b>{fmt(len(self.sections))}</b> قسماً</span><span class="stat-pill">{icon("passage", 14)} <b>{fmt(len(self.passages))}</b> مقطعاً</span>')
        body += f'<section class="section"><div class="container"><div class="grid chapter-grid">{"".join(cards)}</div></div></section>'
        title = f"الفصول والأقسام — موسوعة الطب النبوي ({fmt(len(self.chapters))} فصلاً)"
        desc = "فصول كتاب «الطب النبوي» لابن قيم الجوزية وأقسامه ومقاطعه مرتبة بحسب الفهرس المدمج في الطبعة المصوّرة، مع روابط دائمة لكل فصل ومقطع."
        ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "الفصول والأقسام", "url": self.clean_url(path), "inLanguage": "ar",
               "isPartOf": {"@id": self.base + "/#website"},
               "mainEntity": {"@type": "ItemList", "numberOfItems": len(self.chapters),
                              "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": self.clean_url(f"chapters/{ch['chapter_id']}/index.html"), "name": ch["title"]} for i, ch in enumerate(self.chapters)]}},
              self.crumbs_ld([("الرئيسية", self.base + "/"), ("الفصول", self.clean_url(path))])]
        self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="chapters", active="chapters", jsonld=ld))
        self.add_page(path, 0.7, "weekly")

    def build_chapter_pages(self) -> None:
        for i, ch in enumerate(self.chapters):
            chid = ch["chapter_id"]
            path = f"chapters/{chid}/index.html"
            prefix = self.prefix_for(path)
            ps = [p for p in self.passages if p.get("chapter_id") == chid]
            secs = [s for s in self.sections if s.get("chapter_id") == chid]
            crumbs = [("الرئيسية", "index.html"), ("الفصول", "chapters/index.html"), (ch["title"], None)]
            head = self.page_head(prefix, crumbs, kicker=f"الفصل {ch.get('chapter_number') or ''} · {chid}",
                                  title=esc(ch["title"]),
                                  meta_html=f'<span class="stat-pill">{icon("file", 14)} ص <b>{esc(ch.get("page_start"))}–{esc(ch.get("page_end"))}</b></span><span class="stat-pill">{icon("layers", 14)} <b>{fmt(len(secs))}</b> قسماً</span><span class="stat-pill">{icon("passage", 14)} <b>{fmt(len(ps))}</b> مقطعاً</span>' + (self.badge("badge-ok", "العنوان متحقق في OCR", "check") if ch.get("heading_verified") else self.badge("badge-warn", "العنوان غير متحقق آلياً", "alert")))
            sec_toc = "".join(f'<a href="#{esc(s["section_id"])}"><span class="num">{icon("chevron-left", 12)}</span>{esc(s["title"])}</a>' for s in secs)
            blocks = []
            for s in secs:
                sp = [p for p in ps if p.get("section_id") == s["section_id"]]
                if not sp and s.get("level", 3) > 3:
                    continue
                rows = ""
                for p in sp:
                    rows += f'''<article class="mention-card"><div class="mention-top"><a class="page-pill" href="{prefix}passages/{esc(p["passage_id"])}/index.html">{icon("file", 12)} ص {esc(p["page_number"])}</a><span class="page-pill">{esc(p["passage_id"])}</span><a class="link-btn" href="{prefix}passages/{esc(p["passage_id"])}/index.html">صفحة المقطع {icon("arrow-left", 13)}</a></div><div class="mention-text">{esc(snippet(p["text"], 620))}</div></article>'''
                blocks.append(f'<section class="panel" id="{esc(s["section_id"])}"><h2 class="panel-title">{icon("layers", 16)} {esc(s["title"])} <span class="muted" style="font-weight:400">· ص {esc(s.get("page_start"))}–{esc(s.get("page_end"))}</span></h2>{"<div class=list-stack>" + rows + "</div>" if rows else "<div class=empty-mini>لا توجد مقاطع عامة تحت هذا القسم.</div>"}</section>')
            # passages without section
            no_sec = [p for p in ps if not p.get("section_id")]
            if no_sec:
                rows = "".join(f'<article class="mention-card"><div class="mention-top"><a class="page-pill" href="{prefix}passages/{esc(p["passage_id"])}/index.html">{icon("file", 12)} ص {esc(p["page_number"])}</a><a class="link-btn" href="{prefix}passages/{esc(p["passage_id"])}/index.html">صفحة المقطع {icon("arrow-left", 13)}</a></div><div class="mention-text">{esc(snippet(p["text"], 620))}</div></article>' for p in no_sec)
                blocks.append(f'<section class="panel"><h2 class="panel-title">{icon("passage", 16)} مقاطع أخرى من الفصل</h2><div class="list-stack">{rows}</div></section>')
            prev_ch = self.chapters[i - 1] if i > 0 else None
            next_ch = self.chapters[i + 1] if i + 1 < len(self.chapters) else None
            pager = '<nav class="pager" aria-label="التنقل بين الفصول">'
            pager += (f'<a href="{prefix}chapters/{esc(prev_ch["chapter_id"])}/index.html"><small>{icon("chevron-right", 13)} الفصل السابق</small><b>{esc(snippet(prev_ch["title"], 60))}</b></a>' if prev_ch else '<span></span>')
            pager += (f'<a class="next" href="{prefix}chapters/{esc(next_ch["chapter_id"])}/index.html"><small>الفصل التالي {icon("chevron-left", 13)}</small><b>{esc(snippet(next_ch["title"], 60))}</b></a>' if next_ch else '<span></span>')
            pager += "</nav>"
            body = head + f'''<div class="detail-wrap"><div class="container detail-layout"><div class="detail-main">{''.join(blocks) or '<div class="empty-mini">لا توجد مقاطع ضمن النطاق العام في هذا الفصل.</div>'}{pager}</div>
<aside class="detail-aside"><nav class="panel" aria-label="أقسام الفصل"><h2 class="panel-title">{icon("layers", 16)} أقسام الفصل ({fmt(len(secs))})</h2><div class="toc-list">{sec_toc or '<span class="fine">—</span>'}</div></nav>
<div class="panel"><h2 class="panel-title">{icon("info", 16)} ملاحظة</h2><p class="fine">المقاطع هنا من متن المؤلف ضمن الصفحات 11–598. لا تتضمن الصفحة حواشي المحقق التحريرية المفصولة محلياً، ولا أحكاماً حديثية. <a href="{prefix}about/index.html" style="color:var(--brand)">المنهجية</a></p></div></aside></div></div>'''
            title = f"{ch['title']} — الفصول · موسوعة الطب النبوي"
            desc = snippet(f"الفصل {ch.get('chapter_number') or ''}: {ch['title']} — {len(ps)} مقطعاً و{len(secs)} قسماً من كتاب الطب النبوي لابن قيم الجوزية (ص {ch.get('page_start')}–{ch.get('page_end')}).", 160)
            ld = [{"@context": "https://schema.org", "@type": "Chapter", "name": ch["title"], "position": ch.get("chapter_number"),
                   "url": self.clean_url(path), "inLanguage": "ar", "isPartOf": {"@type": "Book", "name": "الطب النبوي", "author": {"@type": "Person", "name": "ابن قيم الجوزية"}}},
                  self.crumbs_ld([("الرئيسية", self.base + "/"), ("الفصول", self.abs_asset("chapters/")), (ch["title"], self.clean_url(path))])]
            self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="chapter", active="chapters", jsonld=ld))
            self.add_page(path, 0.6, "monthly")

    # ---- hadiths, quran, recipes ----
    def build_hadiths_index(self) -> None:
        path = "hadiths/index.html"
        prefix = self.prefix_for(path)
        cards = []
        for h in self.hadiths:
            q = norm_search(" ".join([h.get("hadith_text") or "", h.get("narrator") or "", h.get("source_reference_raw") or "", "ص " + str(h.get("page_number") or "")]))
            cards.append(f'''<article class="hadith-card" data-item data-q="{esc(q)}"><div class="hadith-top"><span class="page-pill">{icon("file", 12)} ص {esc(h.get("page_number") or "—")}</span>{self.badge("badge-warn", "تخريج غير متحقق", "alert")}{self.badge("badge-muted", "الحكم: غير محكوم")}{f'<span class="page-pill">حاشية ({esc(h.get("footnote_marker"))})</span>' if h.get("footnote_marker") else ""}</div>
<div class="hadith-text">«{esc(h.get("hadith_text") or "")}»</div><div class="hadith-foot">{f'<span>الراوي: <b>{esc(h["narrator"])}</b></span>' if h.get("narrator") else ""}{f'<span>المرجع المذكور: <b>{esc(h["source_reference_raw"])}</b></span>' if h.get("source_reference_raw") else ""}<a class="link-btn" href="{prefix}hadiths/{esc(h["hadith_id"])}/index.html">صفحة الحديث {icon("arrow-left", 13)}</a></div></article>''')
        body = self.page_head(prefix, [("الرئيسية", "index.html"), ("الأحاديث", None)], kicker="المنقول النبوي",
                              title='الأحاديث <span class="grad">المستخرجة نصياً</span>',
                              lead="نصوص الأحاديث كما وردت بين «» في سياق نبوي داخل الكتاب. <strong>لا يوجد تخريج خارجي متحقق ولا أحكام صحة أو ضعف</strong>؛ الحقول متروكة فارغة عمداً، والاستخراج آلي يحتاج مراجعة مختص.",
                              meta_html=f'<span class="stat-pill">{icon("scroll", 14)} <b>{fmt(len(self.hadiths))}</b> حديثاً</span><span class="stat-pill">{icon("shield", 14)} <b>0</b> تخريج خارجي متحقق</span>')
        body += f'''<section class="section"><div class="container">
<div class="notice notice-amber">{icon("alert", 18)}<div><strong>تنبيه منهجي:</strong> النصوص مستخرجة آلياً بقواعد <code>rule_based_v1</code>؛ قد يدخل فيها ما ليس حديثاً أو ينقص جزء من المتن. لا تُعتمد الأحكام الشرعية منها دون تخريج ومراجعة أهل الاختصاص.</div></div>
<div class="toolbar"><div class="field field-search">{icon("search", 18)}<input type="search" data-filter-input placeholder="ابحث في نصوص الأحاديث أو الرواة أو المراجع…" aria-label="بحث الأحاديث" autocomplete="off"></div></div>
<p class="fine" style="margin-bottom:.8rem">عرض <b data-filter-count>{fmt(len(self.hadiths))}</b> حديثاً</p>
<div class="list-stack" data-list>{"".join(cards)}</div><div class="empty" data-filter-empty hidden>لا توجد أحاديث مطابقة.</div></div></section>'''
        title = f"الأحاديث المستخرجة نصياً — موسوعة الطب النبوي ({fmt(len(self.hadiths))} حديثاً)"
        desc = "نصوص الأحاديث المستخرجة بين «» من كتاب الطب النبوي لابن قيم الجوزية مع الرواة والمراجع المذكورة، دون تخريج خارجي أو أحكام غير متحققة."
        ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "الأحاديث المستخرجة نصياً", "url": self.clean_url(path), "inLanguage": "ar", "isPartOf": {"@id": self.base + "/#website"}},
              self.crumbs_ld([("الرئيسية", self.base + "/"), ("الأحاديث", self.clean_url(path))])]
        self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="hadiths", active="hadiths", jsonld=ld))
        self.add_page(path, 0.8, "weekly")

    def build_hadith_pages(self) -> None:
        for i, h in enumerate(self.hadiths):
            hid = h["hadith_id"]
            path = f"hadiths/{hid}/index.html"
            prefix = self.prefix_for(path)
            p = self.passage_by_id.get(h["passage_id"])
            pm = self.passage_meta[self.pidx[p["passage_id"]]] if p else {"chapter": "", "section": ""}
            crumbs = [("الرئيسية", "index.html"), ("الأحاديث", "hadiths/index.html"), (f"{hid} · ص {h.get('page_number')}", None)]
            head = self.page_head(prefix, crumbs, kicker="حديث منقول في الكتاب",
                                  title=f"حديث نبوي — صفحة {esc(h.get('page_number') or '—')}",
                                  meta_html=f'<span class="stat-pill">{icon("file", 14)} ص <b>{esc(h.get("page_number") or "—")}</b></span>' + self.badge("badge-warn", "تخريج غير متحقق", "alert") + self.badge("badge-muted", "الحكم: غير محكوم"))
            eids = self.claim_entities.get("", [])
            related_eids = sorted({m["entity_id"] for m in self.mentions_by_pid.get(h["passage_id"], []) if m["entity_id"] in self.entity_by_id})[:10]
            rel_chips = "".join(f'<a class="rel-chip" href="{prefix}entities/{esc(eid)}/index.html">{icon(self.type_icon(self.entity_by_id[eid]["entity_type"]), 14)}<span>{esc(self.entity_by_id[eid]["name_ar"])}</span></a>' for eid in related_eids)
            body = head + f'''<div class="detail-wrap"><div class="container detail-layout"><div class="detail-main">
<section class="panel"><h2 class="panel-title">{icon("scroll", 16)} نص الحديث المستخرج</h2><div class="quote-block"><p>«{esc(h.get("hadith_text") or "")}»</p></div>
<div class="src-line">{self.badge("badge-warn", "استخرج آلياً — لم يُخرَّج خارجياً", "alert")}{self.badge("badge-muted", "ليس حكماً بصحة أو ضعف")}</div>
<div class="notice notice-amber" style="margin-top:.7rem">{icon("alert", 17)}<div>هذا النص مأخوذ من بين «» في سياق نبوي كما ورد في الكتاب؛ <strong>لا يعني إخراجه هنا ثبوت الحديث ولا صحته</strong>، ولا توجد أحكام أو تخريج خارجي متحقق في البيانات العامة.</div></div></section>
<section class="panel"><h2 class="panel-title">{icon("search", 16)} السياق في الكتاب</h2><div class="mention-text" style="font-size:1.14rem">{esc(h.get("isnad_or_context_raw") or "—")}</div></section>
<section class="panel"><h2 class="panel-title">{icon("info", 16)} بيانات الحديث</h2><div class="info-grid">
<div class="info-box"><small>معرّف الحديث</small><b class="mono">{esc(hid)}</b></div>
<div class="info-box"><small>الصفحة</small><b><a href="{prefix}passages/{esc(h["passage_id"])}/index.html">{esc(h.get("page_number") or "—")} · {esc(h["passage_id"])}</a></b></div>
<div class="info-box"><small>الراوي المستخرج</small><b>{esc(h.get("narrator") or "—")}</b></div>
<div class="info-box"><small>المرجع المذكور نصاً</small><b>{esc(h.get("source_reference_raw") or "—")}</b></div>
<div class="info-box"><small>رقم الحاشية</small><b class="mono">{esc(h.get("footnote_marker") or "—")}</b></div>
<div class="info-box"><small>حالة التخريج</small><b class="mono">{esc(h.get("takhrij_status") or "pending_external_verification")}</b></div>
<div class="info-box"><small>حالة التحقق</small><b class="mono">{esc(h.get("verification_status") or "not_verified_externally")}</b></div>
<div class="info-box"><small>حقول الحكم</small><b class="mono">grade = NULL</b></div>
</div></section>
<section class="panel"><h2 class="panel-title">{icon("network", 16)} عناصر وردت في المقطع</h2>{f'<div class="rel-grid">{rel_chips}</div>' if rel_chips else '<div class="empty-mini">لم تُرصد عناصر مرتبطة.</div>'}</section>
<nav class="pager" aria-label="التنقل بين الأحاديث">{f'<a href="{prefix}hadiths/{esc(self.hadiths[i-1]["hadith_id"])}/index.html"><small>{icon("chevron-right", 13)} الحديث السابق</small><b>{esc(self.hadiths[i-1]["hadith_id"])} · ص {esc(self.hadiths[i-1].get("page_number"))}</b></a>' if i > 0 else '<span></span>'}{f'<a class="next" href="{prefix}hadiths/{esc(self.hadiths[i+1]["hadith_id"])}/index.html"><small>الحديث التالي {icon("chevron-left", 13)}</small><b>{esc(self.hadiths[i+1]["hadith_id"])} · ص {esc(self.hadiths[i+1].get("page_number"))}</b></a>' if i + 1 < len(self.hadiths) else '<span></span>'}</nav>
</div><aside class="detail-aside"><div class="panel"><h2 class="panel-title">{icon("book", 16)} موضعه في الكتاب</h2><div class="aside-links"><a href="{prefix}passages/{esc(h["passage_id"])}/index.html">صفحة المقطع الكامل <span class="n">ص {esc(h.get("page_number") or "—")}</span></a>{f'<a href="{prefix}chapters/{esc(pm["chapter_id"])}/index.html">الفصل: {esc(snippet(pm["chapter"], 40))} <span class="n">{icon("arrow-left", 13)}</span></a>' if pm.get("chapter_id") else ""}</div></div>
<div class="panel"><h2 class="panel-title">{icon("info", 16)} ملاحظة</h2><p class="fine">حواشي المحقق التحريرية — التي قد تحمل أحكاماً أو تخريجاً — مفصولة عن المتن العام ومحفوظة محلياً فقط، ولا تُنشر في هذه الصفحة ولا تُدمج في حقول الحكم. <a href="{prefix}about/index.html" style="color:var(--brand)">المنهجية</a></p></div></aside></div></div>'''
            title = f"حديث نبوي — صفحة {h.get('page_number')} ({hid}) · موسوعة الطب النبوي"
            desc = snippet(f"نص حديث منقول في «الطب النبوي» ص {h.get('page_number')}: «{h.get('hadith_text') or ''}» — استخراج آلي بلا تخريج خارجي أو حكم.", 160)
            ld = [{"@context": "https://schema.org", "@type": "CreativeWork", "name": f"حديث نبوي منقول — صفحة {h.get('page_number')}", "text": h.get("hadith_text") or "",
                   "url": self.clean_url(path), "inLanguage": "ar", "isPartOf": {"@id": self.base + "/#website"},
                   "citation": snippet(h.get("source_reference_raw") or "", 120) or None},
                  self.crumbs_ld([("الرئيسية", self.base + "/"), ("الأحاديث", self.abs_asset("hadiths/")), (f"{hid}", self.clean_url(path))])]
            ld[0] = {k: v for k, v in ld[0].items() if v is not None}
            self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="hadith", active="hadiths", jsonld=ld, og_type="article"))
            self.add_page(path, 0.5, "monthly")

    def build_quran_index(self) -> None:
        path = "quran/index.html"
        prefix = self.prefix_for(path)
        cards = []
        for q in self.quran:
            qid = q["quran_ref_id"]
            label = f"{q.get('surah_name') or 'مرجع قرآني'}" + (f" {q.get('surah_number')}" if q.get("surah_number") else "") + (f": {q.get('ayah')}" if q.get("ayah") else "")
            qn = norm_search(" ".join([q.get("verse_text") or "", q.get("surah_name") or "", q.get("reference_raw") or "", "ص " + str(q.get("page_number") or "")]))
            cards.append(f'''<a class="quran-card" href="{prefix}quran/{esc(qid)}/index.html" data-item data-q="{esc(qn)}"><div class="quran-text">﴿ {esc(q.get("verse_text") or "")} ﴾</div><div class="quran-foot"><span class="surah-badge">{esc(label)}</span><span>{icon("file", 12)} ص {esc(q.get("page_number") or "—")}{(" · " + esc(q["reference_raw"])) if q.get("reference_raw") else ""}</span></div></a>''')
        body = self.page_head(prefix, [("الرئيسية", "index.html"), ("القرآن", None)], kicker="القرآن الكريم",
                              title='الآيات <span class="grad">والمراجع القرآنية</span>',
                              lead="مواضع الاستشهاد بالآيات في الكتاب مع السورة ورقم الآية عند توفرهما؛ الترقيم مستخرج آلياً ويحتاج مطابقة نهائية قبل الاستشهاد العلمي.",
                              meta_html=f'<span class="stat-pill">{icon("book-open", 14)} <b>{fmt(len(self.quran))}</b> مرجعاً</span><span class="stat-pill">{icon("check", 14)} <b>{fmt(sum(1 for q in self.quran if q.get("surah_number") and q.get("ayah")))}</b> بسورة وآية</span>')
        body += f'''<section class="section"><div class="container"><div class="toolbar"><div class="field field-search">{icon("search", 18)}<input type="search" data-filter-input placeholder="ابحث في نص الآيات أو أسماء السور…" aria-label="بحث المراجع القرآنية" autocomplete="off"></div></div>
<p class="fine" style="margin-bottom:.8rem">عرض <b data-filter-count>{fmt(len(self.quran))}</b> مرجعاً</p>
<div class="grid quran-grid" data-list>{"".join(cards)}</div><div class="empty" data-filter-empty hidden>لا توجد مراجع قرآنية مطابقة.</div></div></section>'''
        title = f"المراجع القرآنية — موسوعة الطب النبوي ({fmt(len(self.quran))} مرجعاً)"
        desc = "مواضع الاستشهاد بالآيات القرآنية في كتاب الطب النبوي لابن قيم الجوزية مع السورة ورقم الآية وروابط المقاطع."
        ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "المراجع القرآنية", "url": self.clean_url(path), "inLanguage": "ar", "isPartOf": {"@id": self.base + "/#website"}},
              self.crumbs_ld([("الرئيسية", self.base + "/"), ("القرآن", self.clean_url(path))])]
        self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="quran", active="quran", jsonld=ld))
        self.add_page(path, 0.7, "weekly")

    def build_quran_pages(self) -> None:
        for i, q in enumerate(self.quran):
            qid = q["quran_ref_id"]
            path = f"quran/{qid}/index.html"
            prefix = self.prefix_for(path)
            p = self.passage_by_id.get(q["passage_id"])
            pm = self.passage_meta[self.pidx[p["passage_id"]]] if p else {"chapter": "", "section": ""}
            label = f"{q.get('surah_name') or 'مرجع قرآني'}" + (f" {q.get('surah_number')}" if q.get("surah_number") else "") + (f": {q.get('ayah')}" if q.get("ayah") else "")
            crumbs = [("الرئيسية", "index.html"), ("القرآن", "quran/index.html"), (label, None)]
            head = self.page_head(prefix, crumbs, kicker="مرجع قرآني في الكتاب", title=esc(label),
                                  meta_html=f'<span class="stat-pill">{icon("file", 14)} ص <b>{esc(q.get("page_number") or "—")}</b></span>' + (self.badge("badge-ok", "السورة والآية مستخرجتان", "check") if q.get("surah_number") and q.get("ayah") else self.badge("badge-warn", "يحتاج مطابقة السورة/الآية", "alert")))
            eids = sorted({m["entity_id"] for m in self.mentions_by_pid.get(q["passage_id"], []) if m["entity_id"] in self.entity_by_id})[:10]
            rel_chips = "".join(f'<a class="rel-chip" href="{prefix}entities/{esc(eid)}/index.html">{icon(self.type_icon(self.entity_by_id[eid]["entity_type"]), 14)}<span>{esc(self.entity_by_id[eid]["name_ar"])}</span></a>' for eid in eids)
            body = head + f'''<div class="detail-wrap"><div class="container detail-layout"><div class="detail-main">
<section class="panel"><h2 class="panel-title">{icon("book-open", 16)} نص الآية كما ورد في الكتاب</h2><div class="quote-block" style="text-align:center"><p>﴿ {esc(q.get("verse_text") or "")} ﴾</p></div>
<div class="src-line"><span class="surah-badge">{esc(label)}</span>{f'<span class="page-pill">المرجع المذكور: {esc(q["reference_raw"])}</span>' if q.get("reference_raw") else ""}</div>
<div class="notice notice-info" style="margin-top:.7rem">{icon("info", 17)}<div>نص الآية مستخرج آلياً من متن الكتاب عبر OCR؛ قد تختلف بعض رسم الكلمات أو التشكيل عن المصحف. للمطابقة النهائية راجع المصحف المعتمد. الترقيم: <code>{esc(q.get("verification_status") or "—")}</code>.</div></div></section>
<section class="panel"><h2 class="panel-title">{icon("info", 16)} بيانات المرجع</h2><div class="info-grid">
<div class="info-box"><small>معرّف المرجع</small><b class="mono">{esc(qid)}</b></div>
<div class="info-box"><small>السورة</small><b>{esc(q.get("surah_name") or "—")}</b></div>
<div class="info-box"><small>رقم السورة</small><b class="mono">{esc(q.get("surah_number") or "—")}</b></div>
<div class="info-box"><small>رقم الآية</small><b class="mono">{esc(q.get("ayah") or "—")}</b></div>
<div class="info-box"><small>الصفحة / المقطع</small><b><a href="{prefix}passages/{esc(q["passage_id"])}/index.html">{esc(q.get("page_number") or "—")} · {esc(q["passage_id"])}</a></b></div>
<div class="info-box"><small>حالة الترقيم</small><b class="mono">{esc(q.get("verification_status") or "—")}</b></div>
</div></section>
<section class="panel"><h2 class="panel-title">{icon("network", 16)} عناصر وردت في المقطع</h2>{f'<div class="rel-grid">{rel_chips}</div>' if rel_chips else '<div class="empty-mini">لم تُرصد عناصر مرتبطة.</div>'}</section>
<nav class="pager" aria-label="التنقل بين المراجع القرآنية">{f'<a href="{prefix}quran/{esc(self.quran[i-1]["quran_ref_id"])}/index.html"><small>{icon("chevron-right", 13)} المرجع السابق</small><b>{esc(self.quran[i-1]["quran_ref_id"])} · ص {esc(self.quran[i-1].get("page_number"))}</b></a>' if i > 0 else '<span></span>'}{f'<a class="next" href="{prefix}quran/{esc(self.quran[i+1]["quran_ref_id"])}/index.html"><small>المرجع التالي {icon("chevron-left", 13)}</small><b>{esc(self.quran[i+1]["quran_ref_id"])} · ص {esc(self.quran[i+1].get("page_number"))}</b></a>' if i + 1 < len(self.quran) else '<span></span>'}</nav>
</div><aside class="detail-aside"><div class="panel"><h2 class="panel-title">{icon("book", 16)} موضعه في الكتاب</h2><div class="aside-links"><a href="{prefix}passages/{esc(q["passage_id"])}/index.html">صفحة المقطع الكامل <span class="n">ص {esc(q.get("page_number") or "—")}</span></a>{f'<a href="{prefix}chapters/{esc(pm["chapter_id"])}/index.html">الفصل: {esc(snippet(pm["chapter"], 40))} <span class="n">{icon("arrow-left", 13)}</span></a>' if pm.get("chapter_id") else ""}</div></div></aside></div></div>'''
            title = f"{label} — ص {q.get('page_number')} · {qid} · موسوعة الطب النبوي"
            desc = snippet(f"﴿ {q.get('verse_text') or ''} ﴾ [{label}] — موضع الاستشهاد بالآية في الطب النبوي ص {q.get('page_number')} ({qid}).", 160)
            ld = [{"@context": "https://schema.org", "@type": "Quotation", "text": q.get("verse_text") or "", "url": self.clean_url(path), "inLanguage": "ar",
                   "isPartOf": {"@id": self.base + "/#website"}, "citation": label},
                  self.crumbs_ld([("الرئيسية", self.base + "/"), ("القرآن", self.abs_asset("quran/")), (label, self.clean_url(path))])]
            self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="quran-ref", active="quran", jsonld=ld, og_type="article"))
            self.add_page(path, 0.5, "monthly")

    def build_recipes(self) -> None:
        path = "recipes/index.html"
        prefix = self.prefix_for(path)
        def recipe_card(r: dict[str, Any]) -> str:
            ings = "".join(f'<a class="r-chip" href="{prefix}entities/{esc(eid)}/index.html">{icon(self.type_icon(self.entity_by_id[eid]["entity_type"]), 13)}{esc(self.entity_by_id[eid]["name_ar"])}</a>' for eid in self.recipe_ings.get(r["recipe_id"], []) if eid in self.entity_by_id)
            return f'''<article class="recipe-card"><div class="recipe-top">{self.badge("badge-gold", RECIPE_KINDS.get(r.get("kind") or "", r.get("kind") or ""), "flask")}<span class="page-pill">{icon("file", 12)} ص {esc(r.get("page_number") or "—")}</span>{self.badge("badge-warn", "مرشح آلياً — يحتاج مراجعة", "alert")}</div>
<h3><a href="{prefix}recipes/{esc(r["recipe_id"])}/index.html">{esc(r.get("title") or "وصفة/رقية")}</a></h3><p class="recipe-text">{esc(snippet(r.get("text") or "", 360))}</p>{f'<div class="recipe-chips">{ings}</div>' if ings else ""}<p class="recipe-note">{esc(r.get("method_note") or "")}</p><a class="link-btn" href="{prefix}recipes/{esc(r["recipe_id"])}/index.html">صفحة الوصفة {icon("arrow-left", 13)}</a></article>'''
        body = self.page_head(prefix, [("الرئيسية", "index.html"), ("الوصفات والرقى", None)], kicker="طبقات المعرفة",
                              title='الوصفات <span class="grad">والرقى المرشحة</span>',
                              lead="صيغ رقية مكتوبة وردت في عناوين أقسام الكتاب، معروضة للاستكشاف البحثي فقط. ليست تعليمات علاجية ولا جرعات موصوفة ولا فتوى، وتحتاج مراجعة شرعية وطبية متخصصة.",
                              meta_html=f'<span class="stat-pill">{icon("flask", 14)} <b>{fmt(len(self.recipes))}</b> صيغة مرشحة</span>')
        body += f'''<section class="section"><div class="container"><div class="notice notice-amber">{icon("alert", 18)}<div><strong>تنبيه:</strong> هذه الصيغ مستخرجة آلياً من عناوين الأقسام/المتن ولم تُراجع بشرياً؛ لا تُستخدم كتعليمات علاجية أو رقية عملية دون الرجوع إلى أهل العلم والاختصاص.</div></div><div class="grid recipe-grid">{"".join(recipe_card(r) for r in self.recipes)}</div></div></section>'''
        title = f"الوصفات والرقى المرشحة — موسوعة الطب النبوي ({fmt(len(self.recipes))} صيغة)"
        desc = "صيغ رقية مكتوبة وردت في كتاب الطب النبوي لابن قيم الجوزية، معروضة للاستكشاف البحثي فقط وبلا أي أحكام أو تعليمات علاجية."
        ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "الوصفات والرقى المرشحة", "url": self.clean_url(path), "inLanguage": "ar", "isPartOf": {"@id": self.base + "/#website"}},
              self.crumbs_ld([("الرئيسية", self.base + "/"), ("الوصفات والرقى", self.clean_url(path))])]
        self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="recipes", active="", jsonld=ld))
        self.add_page(path, 0.5, "monthly")
        for i, r in enumerate(self.recipes):
            rid = r["recipe_id"]
            rpath = f"recipes/{rid}/index.html"
            rp = self.prefix_for(rpath)
            p = self.passage_by_id.get(r["passage_id"])
            head = self.page_head(rp, [("الرئيسية", "index.html"), ("الوصفات والرقى", "recipes/index.html"), (r.get("title") or rid, None)],
                                  kicker="وصفة/رقية مرشحة", title=esc(r.get("title") or "وصفة/رقية"),
                                  meta_html=self.badge("badge-gold", RECIPE_KINDS.get(r.get("kind") or "", r.get("kind") or ""), "flask") + f'<span class="stat-pill">{icon("file", 14)} ص <b>{esc(r.get("page_number") or "—")}</b></span>' + self.badge("badge-warn", "مرشح آلياً — يحتاج مراجعة", "alert"))
            ings = "".join(f'<a class="rel-chip" href="{rp}entities/{esc(eid)}/index.html">{icon(self.type_icon(self.entity_by_id[eid]["entity_type"]), 14)}<span>{esc(self.entity_by_id[eid]["name_ar"])}</span></a>' for eid in self.recipe_ings.get(rid, []) if eid in self.entity_by_id)
            body = head + f'''<div class="detail-wrap"><div class="container detail-layout"><div class="detail-main">
<section class="panel"><h2 class="panel-title">{icon("flask", 16)} نص الوصفة/الصيغة</h2><div class="quote-block"><p>{esc(r.get("text") or "")}</p></div>
<div class="notice notice-amber" style="margin-top:.7rem">{icon("alert", 17)}<div><strong>ليست تعليمات علاجية:</strong> النص مستخرج آلياً من الكتاب لأغراض البحث التاريخي؛ لا يوصي المشروع باستخدام أي صيغة أو مقدار، والمراجعة الشرعية والطبية المتخصصة ضرورية.</div></div></section>
<section class="panel"><h2 class="panel-title">{icon("info", 16)} بيانات الصيغة</h2><div class="info-grid">
<div class="info-box"><small>المعرّف</small><b class="mono">{esc(rid)}</b></div><div class="info-box"><small>النوع</small><b>{esc(RECIPE_KINDS.get(r.get("kind") or "", r.get("kind") or ""))}</b></div>
<div class="info-box"><small>القسم</small><b>{esc((p and self.passage_meta[self.pidx[p["passage_id"]]]["section"]) or "—")}</b></div>
<div class="info-box"><small>المقطع</small><b><a href="{rp}passages/{esc(r["passage_id"])}/index.html">{esc(r["passage_id"])}</a></b></div>
<div class="info-box"><small>طريقة الاستخراج</small><b class="mono">{esc(r.get("method_note") or "—")}</b></div>
<div class="info-box"><small>حالة المراجعة</small><b class="mono">{esc(r.get("verification_status") or "machine_extracted_unreviewed")}</b></div>
</div></section>
<section class="panel"><h2 class="panel-title">{icon("network", 16)} عناصر وردت في النص</h2>{f'<div class="rel-grid">{ings}</div>' if ings else '<div class="empty-mini">لم تُرصد عناصر مرتبطة.</div>'}</section>
<nav class="pager">{f'<a href="{rp}recipes/{esc(self.recipes[i-1]["recipe_id"])}/index.html"><small>{icon("chevron-right", 13)} الصيغة السابقة</small><b>{esc(self.recipes[i-1].get("title") or self.recipes[i-1]["recipe_id"])}</b></a>' if i > 0 else '<span></span>'}{f'<a class="next" href="{rp}recipes/{esc(self.recipes[i+1]["recipe_id"])}/index.html"><small>الصيغة التالية {icon("chevron-left", 13)}</small><b>{esc(self.recipes[i+1].get("title") or self.recipes[i+1]["recipe_id"])}</b></a>' if i + 1 < len(self.recipes) else '<span></span>'}</nav>
</div></div></div>'''
            title = f"{r.get('title') or 'وصفة/رقية'} — صيغة مرشحة · موسوعة الطب النبوي"
            desc = snippet(f"صيغة مرشحة من الطب النبوي (ص {r.get('page_number')}): {r.get('text') or ''} — للاستكشاف البحثي فقط وليست تعليمات علاجية.", 160)
            ld = [{"@context": "https://schema.org", "@type": "CreativeWork", "name": r.get("title") or rid, "text": r.get("text") or "", "url": self.clean_url(rpath), "inLanguage": "ar", "isPartOf": {"@id": self.base + "/#website"}},
                  self.crumbs_ld([("الرئيسية", self.base + "/"), ("الوصفات والرقى", self.abs_asset("recipes/")), (r.get("title") or rid, self.clean_url(rpath))])]
            self.write(rpath, self.layout(path=rpath, title=title, desc=desc, body=body, page="recipe", jsonld=ld, og_type="article"))
            self.add_page(rpath, 0.4, "monthly")

    def build_safety_index(self) -> None:
        path = "safety/index.html"
        prefix = self.prefix_for(path)
        items = []
        for s in self.safety:
            modern = s.get("note_source") == "project_curation"
            e = self.entity_by_id.get(s.get("entity_id") or "")
            q = norm_search(" ".join([s.get("note_text") or "", (e or {}).get("name_ar") or "", "ص " + str(s.get("page_number") or "")]))
            meta = (f'<span class="badge {"badge-danger" if modern else "badge-warn"}">{icon("shield-alert" if modern else "alert", 12)} {esc("تنبيه سلامة حديث (إعداد المشروع)" if modern else "إشارة تحذير أو ضرر من نص الكتاب")}</span>'
                    f'<span class="page-pill">{icon("file", 12)} ص {esc(s.get("page_number") or "—")}</span><span class="page-pill">حالة الدليل الحديث: {esc(s.get("modern_evidence_status") or "not_reviewed")}</span>')
            if e:
                meta += f'<a class="link-btn" href="{prefix}entities/{esc(e["entity_id"])}/index.html">{icon(self.type_icon(e["entity_type"]), 13)} {esc(e["name_ar"])}</a>'
            if s.get("passage_id") in self.passage_by_id:
                meta += f'<a class="link-btn" href="{prefix}passages/{esc(s["passage_id"])}/index.html">المقطع {icon("arrow-left", 13)}</a>'
            items.append(f'<article class="safety-card {"is-modern" if modern else ""}" id="{esc(s["note_id"])}" data-item data-keys="{esc(s.get("note_source") or "")}" data-q="{esc(q)}"><span class="s-ico">{icon("shield-alert" if modern else "alert", 17)}</span><div class="safety-body"><div class="safety-text">{esc(s.get("note_text") or "")}</div><div class="safety-meta">{meta}</div></div></article>')
        body = self.page_head(prefix, [("الرئيسية", "index.html"), ("ملاحظات السلامة", None)], kicker="طبقات المعرفة",
                              title='ملاحظات <span class="grad">السلامة</span>',
                              lead="إشارات التحذير والضرر الواردة في نص المؤلف، وتنبيهات سلامة حديثة منفصلة من إعداد المشروع. لا تغني هذه الصفحة عن استشارة طبيب أو صيدلي.",
                              meta_html=f'<span class="stat-pill">{icon("shield", 14)} <b>{fmt(len(self.safety))}</b> ملاحظة</span><span class="stat-pill">{icon("alert", 14)} <b>{fmt(self.stats["safetyBySource"].get("project_curation", 0))}</b> تنبيه حديث</span>')
        body += f'''<section class="section"><div class="container">
<div class="notice notice-emerald">{icon("info", 18)}<div>ملاحظات «من نص الكتاب» إشارات تحذير وردت في كلام المؤلف؛ أما التنبيهات الحديثة فهي من إعداد المشروع وحالة دليلها <code>not_reviewed</code> وليست منسوبة للمؤلف.</div></div>
<div class="toolbar"><div class="field field-search">{icon("search", 18)}<input type="search" data-filter-input placeholder="ابحث في ملاحظات السلامة…" aria-label="بحث ملاحظات السلامة" autocomplete="off"></div>
<select class="select" data-filter-select aria-label="تصفية حسب المصدر"><option value="">كل المصادر</option><option value="book_statement">من نص الكتاب</option><option value="project_curation">تنبيه حديث (إعداد المشروع)</option></select></div>
<p class="fine" style="margin-bottom:.8rem">عرض <b data-filter-count>{fmt(len(self.safety))}</b> ملاحظة</p>
<div class="list-stack" data-list>{"".join(items)}</div><div class="empty" data-filter-empty hidden>لا توجد ملاحظات مطابقة.</div></div></section>'''
        title = f"ملاحظات السلامة — موسوعة الطب النبوي ({fmt(len(self.safety))} ملاحظة)"
        desc = "ملاحظات السلامة والتحذيرات الواردة في نص كتاب الطب النبوي وتنبيهات حديثة منفصلة من إعداد المشروع."
        ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "ملاحظات السلامة", "url": self.clean_url(path), "inLanguage": "ar", "isPartOf": {"@id": self.base + "/#website"}},
              self.crumbs_ld([("الرئيسية", self.base + "/"), ("ملاحظات السلامة", self.clean_url(path))])]
        self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="safety", jsonld=ld))
        self.add_page(path, 0.6, "weekly")

    # ---- passage pages ----
    def build_passage_pages(self) -> None:
        total = len(self.passages)
        for i, p in enumerate(self.passages):
            pid = p["passage_id"]
            path = f"passages/{pid}/index.html"
            prefix = self.prefix_for(path)
            pm = self.passage_meta[i]
            ch = self.chapter_by_id.get(pm["chapter_id"])
            sec = self.section_by_id.get(pm["section_id"])
            crumbs = [("الرئيسية", "index.html"), ("الفصول", "chapters/index.html")]
            if ch:
                crumbs.append((snippet(ch["title"], 40), f"chapters/{ch['chapter_id']}/index.html"))
            crumbs.append((f"مقطع {pid}", None))
            head = self.page_head(prefix, crumbs, kicker=f"مقطع من المتن · ص {p['page_number']}",
                                  title=esc(sec["title"] if sec else (ch["title"] if ch else f"مقطع {pid}")),
                                  meta_html=f'<span class="stat-pill">{icon("file", 14)} ص <b>{esc(p["page_number"])}</b></span><span class="stat-pill">{icon("passage", 14)} <b>{fmt(p.get("n_words"))}</b> كلمة</span><span class="page-pill">{esc(pid)}</span>' + (self.badge("badge-muted", f"القسم {sec['section_id']}") if sec else ""))
            ents = []
            seen = set()
            for m in self.mentions_by_pid.get(pid, []):
                eid = m["entity_id"]
                if eid in self.entity_by_id and eid not in seen:
                    seen.add(eid); ents.append((eid, m.get("alias_matched") or ""))
            ent_chips = "".join(f'<a class="rel-chip" href="{prefix}entities/{esc(eid)}/index.html">{self.entity_img(prefix, eid, alt="") if self.thumb.get(eid) else icon(self.type_icon(self.entity_by_id[eid]["entity_type"]), 14)}<span>{esc(self.entity_by_id[eid]["name_ar"])}</span></a>' for eid, _ in ents)
            block = f'<section class="panel"><h2 class="panel-title">{icon("passage", 16)} نص المقطع</h2><div class="passage-text">{esc(p["text"])}</div><div class="src-line">{self.badge("badge-muted", "نص المؤلف ضمن ص 11–598")}{self.badge("badge-ok", "من الطبقة المنظّمة (بلا حواشي المحقق)", "check")}<button type="button" class="page-pill" data-copy="#passageCopy" data-copy-msg="تم نسخ نص المقطع">{icon("copy", 12)} نسخ النص</button></div><span id="passageCopy" hidden>{esc(p["text"])}</span></section>'
            h_html = ""
            hs = self.hadiths_by_pid.get(pid, [])
            if hs:
                h_html = f'<section class="panel"><h2 class="panel-title">{icon("scroll", 16)} أحاديث مستخرجة من المقطع ({fmt(len(hs))})</h2><div class="list-stack">' + "".join(f'<article class="hadith-card"><div class="hadith-top"><span class="page-pill">{icon("file", 12)} ص {esc(h.get("page_number"))}</span>{self.badge("badge-warn", "تخريج غير متحقق", "alert")}<a class="link-btn" href="{prefix}hadiths/{esc(h["hadith_id"])}/index.html">صفحة الحديث {icon("arrow-left", 13)}</a></div><div class="hadith-text">«{esc(h.get("hadith_text") or "")}»</div><div class="hadith-foot">{f"<span>الراوي: <b>{esc(h['narrator'])}</b></span>" if h.get("narrator") else ""}{f"<span>المرجع المذكور: <b>{esc(h['source_reference_raw'])}</b></span>" if h.get("source_reference_raw") else ""}</div></article>' for h in hs) + '</div></section>'
            q_html = ""
            qs = self.quran_by_pid.get(pid, [])
            if qs:
                q_html = f'<section class="panel"><h2 class="panel-title">{icon("book-open", 16)} مراجع قرآنية ({fmt(len(qs))})</h2><div class="list-stack">' + "".join(f'<article class="quran-card"><div class="quran-text">﴿ {esc(q.get("verse_text") or "")} ﴾</div><div class="quran-foot"><span class="surah-badge">{esc((q.get("surah_name") or "مرجع") + (f" {q.get('surah_number')}" if q.get("surah_number") else "") + (f": {q.get('ayah')}" if q.get("ayah") else ""))}</span><a class="link-btn" href="{prefix}quran/{esc(q["quran_ref_id"])}/index.html">صفحة المرجع {icon("arrow-left", 13)}</a></div></article>' for q in qs) + '</div></section>'
            c_html = ""
            cs = self.claims_by_pid.get(pid, [])
            if cs:
                c_html = f'<section class="panel" id="claims"><h2 class="panel-title">{icon("claim", 16)} جمل مصنّفة في المقطع ({fmt(len(cs))})</h2><p class="fine" style="margin-bottom:.6rem">تصنيف آلي بحسب قائل الجملة؛ راجع <a href="{prefix}about/index.html" style="color:var(--brand)">المنهجية</a>. كل جملة لها معرّف دائم يمكن الإشارة إليه عبر <code>#{esc(cs[0]["claim_id"])}</code>.</p><div class="list-stack">{"".join(self.claim_card(prefix, c, show_passage=False, anchor=True) for c in cs)}</div></section>'
            s_html = ""
            ss = self.safety_by_pid.get(pid, [])
            if ss:
                s_html = f'<section class="panel"><h2 class="panel-title">{icon("shield", 16)} ملاحظات سلامة ({fmt(len(ss))})</h2>{self.safety_list(prefix, ss, link_page=False)}</section>'
            r_html = ""
            rs = self.recipes_by_pid.get(pid, [])
            if rs:
                r_html = f'<section class="panel"><h2 class="panel-title">{icon("flask", 16)} وصفات/رقى مرشحة ({fmt(len(rs))})</h2><div class="list-stack">' + "".join(f'<article class="recipe-card"><div class="recipe-top">{self.badge("badge-gold", RECIPE_KINDS.get(r.get("kind") or "", r.get("kind") or ""), "flask")}{self.badge("badge-warn", "مرشح آلياً", "alert")}<a class="link-btn" href="{prefix}recipes/{esc(r["recipe_id"])}/index.html">صفحة الصيغة {icon("arrow-left", 13)}</a></div><div class="recipe-text">{esc(r.get("text") or "")}</div></article>' for r in rs) + '</div></section>'
            pager = '<nav class="pager" aria-label="التنقل بين المقاطع">' + (f'<a href="{prefix}passages/{esc(self.passages[i-1]["passage_id"])}/index.html"><small>{icon("chevron-right", 13)} المقطع السابق</small><b>{esc(self.passages[i-1]["passage_id"])} · ص {esc(self.passages[i-1]["page_number"])}</b></a>' if i > 0 else "<span></span>") + (f'<a class="next" href="{prefix}passages/{esc(self.passages[i+1]["passage_id"])}/index.html"><small>المقطع التالي {icon("chevron-left", 13)}</small><b>{esc(self.passages[i+1]["passage_id"])} · ص {esc(self.passages[i+1]["page_number"])}</b></a>' if i + 1 < total else "<span></span>") + "</nav>"
            side = f'''<div class="panel"><h2 class="panel-title">{icon("book", 16)} موضعه في الكتاب</h2><div class="aside-links">{f'<a href="{prefix}chapters/{esc(ch["chapter_id"])}/index.html">الفصل: {esc(snippet(ch["title"], 40))} <span class="n">{icon("arrow-left", 13)}</span></a>' if ch else ""}{f'<a href="{prefix}chapters/{esc(ch["chapter_id"])}/index.html#{esc(sec["section_id"])}">القسم: {esc(snippet(sec["title"], 40))} <span class="n">ص {esc(sec.get("page_start"))}</span></a>' if sec and ch else ""}<a href="{prefix}chapters/index.html">كل الفصول <span class="n">{fmt(len(self.chapters))}</span></a></div></div>
<div class="panel"><h2 class="panel-title">{icon("network", 16)} عناصر المقطع ({fmt(len(ents))})</h2>{f'<div class="rel-grid">{ent_chips}</div>' if ent_chips else '<div class="empty-mini">لم تُرصد عناصر.</div>'}</div>
<div class="panel"><h2 class="panel-title">{icon("layers", 16)} إحصاءات المقطع</h2><div class="stats-row"><span class="stat-pill">كلمات <b>{fmt(p.get("n_words"))}</b></span><span class="stat-pill">أحرف <b>{fmt(p.get("n_chars"))}</b></span><span class="stat-pill">جمل مصنفة <b>{fmt(len(cs))}</b></span><span class="stat-pill">أحاديث <b>{fmt(len(hs))}</b></span><span class="stat-pill">آيات <b>{fmt(len(qs))}</b></span></div></div>'''
            body = head + f'<div class="detail-wrap"><div class="container detail-layout"><div class="detail-main">{block}{h_html}{q_html}{c_html}{s_html}{r_html}{pager}</div><aside class="detail-aside">{side}</aside></div></div>'
            title = f"{snippet(sec['title'] if sec else (ch['title'] if ch else 'مقطع'), 50)} — ص {p['page_number']} · {pid} · موسوعة الطب النبوي"
            desc = snippet(f"مقطع {pid} من الطب النبوي ص {p['page_number']}: {p['text']}", 160)
            ld = [{"@context": "https://schema.org", "@type": "CreativeWork", "name": f"مقطع {pid} — صفحة {p['page_number']}", "text": snippet(p["text"], 400),
                   "url": self.clean_url(path), "inLanguage": "ar", "isPartOf": {"@id": self.base + "/#website"},
                   "position": p.get("order_index")},
                  self.crumbs_ld([("الرئيسية", self.base + "/"), ("الفصول", self.abs_asset("chapters/")), (f"{pid}", self.clean_url(path))])]
            self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="passage", jsonld=ld, og_type="article"))
            self.add_page(path, 0.45, "monthly")

    # ---- graph ----
    def build_graph(self) -> None:
        path = "graph/index.html"
        prefix = self.prefix_for(path)
        type_opts = "".join(f'<option value="{esc(t["type"])}">{esc(t["plural"])}</option>' for t in self.stats["byType"])
        body = self.page_head(prefix, [("الرئيسية", "index.html"), ("الشبكة", None)], kicker="استكشاف العلاقات",
                              title='شبكة <span class="grad">تلازم العناصر</span>',
                              lead="شبكة تفاعلية تربط العناصر التي ترد معاً في المقاطع نفسها. العلاقة إحصائية (تلازم في المقطع) وليست حكماً طبياً ولا سببية؛ حرّك المؤشر لرؤية التفاصيل واضغط أي عقدة لفتح صفحة العنصر.",
                              meta_html=f'<span class="stat-pill">{icon("network", 14)} <b>{fmt(self.counts["relations"])}</b> علاقة</span><span class="stat-pill">{icon("leaf", 14)} <b>{fmt(self.counts["entities"])}</b> عنصراً</span>')
        body += f'''<section class="section"><div class="container">
<div class="graph-shell">
  <div class="graph-toolbar"><div class="graph-controls">
    <label class="mini-field">النوع <select id="graphType" class="select select-sm"><option value="">كل الأنواع</option>{type_opts}</select></label>
    <label class="mini-field">حجم الشبكة <select id="graphSize" class="select select-sm"><option value="60">60 عقدة</option><option value="90" selected>90 عقدة</option><option value="130">130 عقدة</option></select></label>
    <button class="btn btn-soft btn-sm" id="graphReheat" type="button">{icon("refresh", 14)} إعادة الترتيب</button>
    <button class="btn btn-soft btn-sm" id="graphPause" type="button">إيقاف الحركة</button>
  </div><div class="graph-legend" id="graphLegend"></div></div>
  <div class="graph-canvas-wrap"><canvas id="graphCanvas" tabindex="0" aria-label="شبكة ترابط العناصر"></canvas><div class="graph-tip" id="graphTip" hidden></div><div class="graph-empty" id="graphEmpty" hidden>لا توجد علاقات كافية لهذا النوع.</div></div>
  <p class="graph-hint">حجم الدائرة = عدد الإشارات في المتن · سُمك الخط = قوة التلازم في المقاطع · العقد الذهبية أعلام وكتب. عدد العقد المعروض: <span id="graphCount"></span></p>
</div>
<div class="notice notice-info" style="margin-top:1rem">{icon("info", 18)}<div>الشبكة تُبنى من علاقات <code>co_mentioned</code> المستخرجة آلياً ضمن المقاطع العامة (ص 11–598). لا تعني العلاقة توصية أو منعاً للجمع بين عنصرين؛ راجع <a href="{prefix}about/index.html" style="color:var(--brand);font-weight:600">المنهجية والحدود</a>.</div></div>
</div></section>'''
        title = "شبكة ترابط العناصر — موسوعة الطب النبوي"
        desc = "شبكة تفاعلية لعلاقات التلازم بين عناصر موسوعة الطب النبوي المستخرجة آلياً من المقاطع، مع روابط لصفحات العناصر."
        ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": "شبكة ترابط العناصر", "url": self.clean_url(path), "inLanguage": "ar", "isPartOf": {"@id": self.base + "/#website"}},
              self.crumbs_ld([("الرئيسية", self.base + "/"), ("الشبكة", self.clean_url(path))])]
        self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="graph", jsonld=ld, extra_scripts=f'\n<script src="{prefix}assets/js/graph-data.js" defer></script>'))
        self.add_page(path, 0.6, "monthly")
        gd = {
            "nodes": [{"id": e["entity_id"], "name": e["name_ar"], "type": e["entity_type"], "mentions": e.get("mentions") or 0, "sci": e.get("scientific_name") or ""} for e in self.entities],
            "edges": [[a, b, w] for a, b, w, _, _ in self.edges],
            "typeMeta": {t: {"label": self.type_plural(t)} for t in self.type_counts},
        }
        self.write("assets/js/graph-data.js", "window.PMK_GRAPH=" + json.dumps(gd, ensure_ascii=False, separators=(",", ":")) + ";\n")

    # ---- search ----
    def build_search(self) -> None:
        path = "search/index.html"
        prefix = self.prefix_for(path)
        body = f'''<section class="search-hero"><div class="container">
{self.crumbs(prefix, [("الرئيسية", "index.html"), ("البحث", None)])}
<span class="kicker">بحث فوري في كل الموسوعة</span>
<h1>ابحث في <span class="grad">الموسوعة</span></h1>
<p>ابحث في العناصر والبطاقات والأحاديث والآيات والمقاطع والادعاءات والوصفات. البحث يتجاهل التشكيل والهمزات والتاء المربوطة والألف المقصورة، ويعمل مباشرة في المتصفح.</p>
<div class="search-box">{icon("search", 22)}<input id="searchInput" type="search" placeholder="اكتب كلمة… مثال: الحبة السوداء، الحجامة، العسل، الصبر" aria-label="البحث الشامل" autocomplete="off" dir="auto"><kbd>/</kbd></div>
<div class="search-filters" role="group" aria-label="تصفية النتائج"><button type="button" class="s-filter is-active" data-sfilter="all">الكل</button><button type="button" class="s-filter" data-sfilter="entity">العناصر</button><button type="button" class="s-filter" data-sfilter="card">البطاقات</button><button type="button" class="s-filter" data-sfilter="hadith">الأحاديث</button><button type="button" class="s-filter" data-sfilter="quran">القرآن</button><button type="button" class="s-filter" data-sfilter="passage">المقاطع</button><button type="button" class="s-filter" data-sfilter="claim">الادعاءات</button><button type="button" class="s-filter" data-sfilter="recipe">الوصفات</button></div>
</div></section>
<section class="section" style="padding-top:1.2rem"><div class="container"><div class="search-results" id="searchResults"><div class="search-hint"><p>اكتب كلمة للبحث الفوري. جرّب: الحبة السوداء، الحجامة، العسل، التلبينة، الحمى، السواك، القسط، الصبر.</p></div></div></div></section>'''
        title = "البحث الشامل — موسوعة الطب النبوي"
        desc = "ابحث فورياً في عناصر وبطاقات وأحاديث وآيات ومقاطع وادعاءات موسوعة الطب النبوي لابن قيم الجوزية."
        ld = [{"@context": "https://schema.org", "@type": "SearchResultsPage", "name": "البحث الشامل", "url": self.clean_url(path), "inLanguage": "ar", "isPartOf": {"@id": self.base + "/#website"}},
              self.crumbs_ld([("الرئيسية", self.base + "/"), ("البحث", self.clean_url(path))])]
        self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="search", jsonld=ld, extra_scripts=f'\n<script src="{prefix}assets/js/search-data.js" defer></script>'))
        self.add_page(path, 0.5, "monthly")
        # compact search index
        ent = []
        for e in self.entities:
            eid = e["entity_id"]
            c = self.card_by_eid.get(eid)
            ent.append([eid, e["name_ar"], self.type_label(e["entity_type"]), e.get("scientific_name") or "",
                        self.categories.get(e.get("category_id"), {}).get("name_ar") or "",
                        snippet((c or {}).get("summary_ar") or "", 180), eid if eid in self.thumb else "", self.aliases_by_eid.get(eid, [])[:6]])
        cards = [[c["card_id"], c["title"], c.get("category_name_ar") or "", snippet(c.get("summary_ar") or "", 260), c["entity_id"]] for c in self.cards]
        had = [[h["hadith_id"], h.get("page_number"), h.get("hadith_text") or ""] for h in self.hadiths]
        qur = [[q["quran_ref_id"], q.get("page_number"),
                (q.get("surah_name") or "مرجع قرآني") + (f" {q.get('surah_number')}" if q.get("surah_number") else "") + (f": {q.get('ayah')}" if q.get("ayah") else ""),
                q.get("verse_text") or "", q.get("reference_raw") or ""] for q in self.quran]
        pas = [[p["passage_id"], p["page_number"], p["text"]] for p in self.passages]
        clm = [[c["passage_id"], c.get("page_number"), CLAIM_LABELS.get(c["claim_type"], c["claim_type"]), c.get("claim_text") or ""] for c in self.claims]
        rec = [[r["recipe_id"], r.get("title") or "وصفة/رقية", r.get("text") or ""] for r in self.recipes]
        data = {"entities": ent, "cards": cards, "hadiths": had, "quran": qur, "passages": pas, "claims": clm, "recipes": rec}
        self.write("assets/js/search-data.js", "window.PMK_SEARCH=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")

    # ---- data / downloads ----
    def build_downloads(self) -> None:
        dl = OUT / "downloads"
        dl.mkdir(parents=True, exist_ok=True)
        entries: list[dict[str, Any]] = []

        def add_file(src: Path, name: str, title: str, desc: str, ic: str, group: str, meta: str = "") -> None:
            if not src.exists():
                return
            dst = dl / name
            if src.suffix.lower() in (".md", ".sql", ".txt", ".cff", ".json") and name != "pmkb_public.sqlite":
                # Normalise text downloads to LF so checkout EOL conversion can never change their size/hash.
                data = src.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
                dst.write_bytes(data)
            else:
                shutil.copyfile(src, dst)
            entries.append({"name": name, "title": title, "desc": desc, "icon": ic, "group": group, "href": f"downloads/{name}",
                            "size": dst.stat().st_size, "sha256": sha256_file(dst), "meta": meta})

        def add_zip(name: str, items: list[tuple[str, Path]], title: str, desc: str, ic: str, group: str, store: bool = False,
                    meta: str = "") -> None:
            dst = dl / name
            with zipfile.ZipFile(dst, "w") as zf:
                for arc, src in items:
                    if not src.exists():
                        continue
                    comp = zipfile.ZIP_STORED if (store and src.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")) else zipfile.ZIP_DEFLATED
                    zf.write(src, arcname=arc, compress_type=comp)
            entries.append({"name": name, "title": title, "desc": desc, "icon": ic, "group": group, "href": f"downloads/{name}",
                            "size": dst.stat().st_size, "sha256": sha256_file(dst), "meta": meta})

        add_file(PUB / "pmkb_public.sqlite", "pmkb_public.sqlite", "قاعدة SQLite العامة",
                 "القاعدة الكاملة للنطاق العام (ص 11–598): 35 جدولاً مع بحث FTS5 وجداول التحقق العلمي. جاهزة للاستعلام المباشر.", "database", "databases",
                 "SQLite 3 · FTS5")
        add_file(PUB / "schema.sql", "schema.sql", "مخطط قاعدة البيانات", "مخطط SQL الكامل لجداول القاعدة وفهارسها و FTS5.", "file", "docs", "SQL")
        add_zip("pmkb-public-jsonl.zip", [(f"jsonl/{p.name}", p) for p in sorted((PUB / "jsonl").glob("*.jsonl"))], "تصدير JSONL",
                "كل جداول التصدير العام بصيغة JSONL (سطر JSON لكل سجل) — الأنسب للبرمجة وخطوط RAG والتحليل.", "file", "datasets", meta="JSONL · 35 جدولاً")
        add_zip("pmkb-public-json.zip", [(f"json/{p.name}", p) for p in sorted((PUB / "json").glob("*.json"))], "تصدير JSON",
                "كل الجداول بصيغة JSON منسّقة (مصفوفة سجلات لكل جدول) للاستكشاف والتحميل السريع.", "file", "datasets", meta="JSON · 35 جدولاً")
        add_zip("pmkb-public-csv.zip", [(f"csv/{p.name}", p) for p in sorted((PUB / "csv").glob("*.csv"))], "تصدير CSV",
                "كل الجداول بصيغة CSV (UTF-8) لبرامج الجداول وأدوات التحليل.", "file", "datasets", meta="CSV · 35 جدولاً")
        add_zip("pmkb-public-parquet.zip", [(f"parquet/{p.name}", p) for p in sorted((PUB / "parquet").glob("*.parquet"))], "تصدير Parquet",
                "كل الجداول بصيغة Apache Parquet (Zstandard) لمستودعات البيانات ومحركات التحليل.", "layers", "datasets", meta="Parquet · 35 جدولاً")
        rag_dir = ROOT / "data" / "exports" / "rag"
        add_zip("pmkb-public-rag.zip", [("corpus_public.jsonl", rag_dir / "corpus_public.jsonl"), ("manifest.json", rag_dir / "manifest.json")],
                "مجموعة RAG العامة", "مقاطع جاهزة للفهرسة الدلالية مع الصفحة والفصل والأقسام والكيانات والادعاءات وأنواعها — لبناء أنظمة استرجاع وأسئلة وأجوبة.", "network", "ai", meta="JSONL + Manifest")
        tr_dir = ROOT / "data" / "exports" / "training"
        add_zip("pmkb-public-training.zip", [(p.name, p) for p in sorted(tr_dir.glob("*")) if p.is_file()],
                "مجموعة التدريب المستخرجة حتمياً", "أسئلة وأجوبة استخراجية مُشتقة حتمياً من سجلات الكتاب (بدون توليد حر): train / val / test وبطاقة مجموعة.", "layers", "ai", meta="JSONL + Dataset Card")
        ext_dir = ROOT / "data" / "images" / "external"
        img_items = [(f"images/{p.name}", p) for p in sorted(ext_dir.glob("*.jpg"))]
        for extra_name, extra_src in (("external_manifest.json", ROOT / "data" / "images" / "external_manifest.json"),
                                       ("ATTRIBUTION.md", ROOT / "ATTRIBUTION.md")):
            if extra_src.exists():
                img_items.append((extra_name, extra_src))
        add_zip("pmkb-public-images.zip", img_items, "الصور الحرة وتراخيصها",
                "الصور الخارجية التوضيحية (Wikimedia Commons و iNaturalist و Openverse) بتراخيص CC0/Public Domain/CC BY/CC BY-SA مع ملف النسب وبيانات المصادر.", "image", "media",
                store=True, meta="JPG + Manifest + Attribution")
        add_zip("pmkb-public-docs.zip", [("README.md", ROOT / "README.md"), ("README_EN.md", ROOT / "README_EN.md"), ("ATTRIBUTION.md", ROOT / "ATTRIBUTION.md"),
                                          ("LICENSE", ROOT / "LICENSE"), ("LICENSE-DATA", ROOT / "LICENSE-DATA"), ("CITATION.cff", ROOT / "CITATION.cff"),
                                          ("data/release_policy.json", ROOT / "data" / "release_policy.json"), ("docs/coverage-report.md", ROOT / "docs" / "coverage-report.md"),
                                          ("docs/verification-report.md", ROOT / "docs" / "verification-report.md"), ("docs/taxonomy-verification.md", ROOT / "docs" / "taxonomy-verification.md")],
                "الوثائق والتراخيص", "README بالعربية والإنجليزية، النسب، التراخيص، سياسة النشر، تقارير التغطية والتحقق.", "book", "docs", meta="Markdown + Licenses")
        # direct copies of key text files (not duplicates of zips)
        for src_rel, name, title, ic in (("ATTRIBUTION.md", "ATTRIBUTION.md", "نسب الصور والتراخيص", "file"),
                                         ("LICENSE-DATA", "LICENSE-DATA.txt", "ترخيص البيانات", "file"),
                                         ("LICENSE", "LICENSE.txt", "ترخيص الكود (MIT)", "file"),
                                         ("CITATION.cff", "CITATION.cff", "ملف الاستشهاد", "file"),
                                         ("docs/coverage-report.md", "coverage-report.md", "تقرير التغطية والجودة", "file"),
                                         ("docs/verification-report.md", "verification-report.md", "تقرير التحقق والمراجعة", "file")):
            src = ROOT / src_rel
            if src.exists():
                dst = dl / name
                dst.write_bytes(src.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n"))
                entries.append({"name": name, "title": title, "desc": "ملف مباشر من مستندات المشروع.", "icon": ic, "group": "docs", "href": f"downloads/{name}",
                                "size": dst.stat().st_size, "sha256": sha256_file(dst), "meta": "ملف نصي"})
        self.downloads = entries

    def build_data_page(self) -> None:
        path = "data/index.html"
        prefix = self.prefix_for(path)
        groups = [("databases", "قواعد البيانات", "database"), ("datasets", "التصديرات المنظمة", "layers"), ("ai", "الذكاء الاصطناعي والاسترجاع", "network"),
                  ("media", "الوسائط والصور", "image"), ("docs", "التوثيق والتراخيص", "file")]
        cards_html = ""
        for gkey, glabel, gicon in groups:
            its = [d for d in self.downloads if d["group"] == gkey]
            if not its:
                continue
            cards_html += f'<h2 class="panel-title" style="font-size:1rem;margin:1.4rem 0 .7rem">{icon(gicon, 18)} {esc(glabel)}</h2><div class="download-grid">'
            for d in its:
                dl_attr = " download" if d["name"].endswith((".sqlite", ".zip")) else ""
                cards_html += f'''<article class="dl-card"><div class="dl-card-head"><span class="file-ico">{icon(d["icon"], 18)}</span><div><h3>{esc(d["title"])}</h3><span class="dl-meta">{esc(d["meta"])} · {bytes_human(d["size"])}</span></div></div>
<p class="dl-card-desc">{esc(d["desc"])}</p><div class="dl-meta"><span>SHA-256: <code title="{esc(d["sha256"])}">{esc(d["sha256"][:16])}…</code></span></div>
<div class="dl-actions"><a class="btn btn-primary btn-sm" href="{prefix}{esc(d["href"])}"{dl_attr}>{icon("download", 14)} تنزيل</a><a class="btn btn-soft btn-sm" href="{prefix}{esc(d["href"])}" target="_blank" rel="noopener">{icon("external", 14)} فتح</a></div></article>'''
            cards_html += "</div>"
        c = self.counts
        snippets = self._usage_samples()
        tabs = "".join(f'<button type="button" class="code-tab{" is-active" if i == 0 else ""}" data-code-tab="{k}">{esc(lbl)}</button>' for i, (k, lbl, _) in enumerate(snippets))
        panels = "".join(f'<div data-code-panel="{k}"{"" if i == 0 else " hidden"}><div class="code-wrap"><button class="copy-btn" type="button" data-copy="#code-{k}" data-copy-msg="تم نسخ المثال">نسخ</button><pre class="code-block" id="code-{k}" dir="ltr">{esc(code)}</pre></div></div>' for i, (k, _, code) in enumerate(snippets))
        body = self.page_head(prefix, [("الرئيسية", "index.html"), ("البيانات والتحميل", None)], kicker="مركز البيانات",
                              title='حمّل <span class="grad">البيانات</span> واستخدمها',
                              lead="قاعدة SQLite وتصديرات JSON و JSONL و CSV و Parquet ومجموعة RAG ومجموعة تدريب وصوراً بتراخيصها. جميع الملفات هنا من النطاق العام فقط (صفحات 11–598) وقابلة للاستخدام على أي استضافة ثابتة.",
                              meta_html=f'<span class="stat-pill">{icon("database", 14)} <b>{fmt(c["tables"])}</b> جدولاً</span><span class="stat-pill">{icon("layers", 14)} <b>{fmt(len(self.downloads))}</b> ملفاً</span><span class="stat-pill">{icon("shield", 14)} الكود MIT · البيانات CC BY 4.0</span>')
        body += f'''<section class="section" id="downloads"><div class="container">
<div class="notice notice-emerald">{icon("info", 18)}<div><strong>النطاق:</strong> هذه الملفات مبنية من التصدير العام فقط (ص 11–598). لا تتضمن مقدمات الطبعة (1–10) ولا الفهرس (599–617) ولا حواشي المحقق التحريرية ولا صور المسح. <strong>النص التراثي</strong> للمؤلف في الملك العام، و<strong>البيانات المنظمة</strong> بإعداد المشروع تحت CC BY 4.0، و<strong>الصور</strong> بحسب ترخيص كل ملف.</div></div>
{cards_html}
<div class="panel" style="margin-top:1.2rem"><h2 class="panel-title">{icon("file", 18)} النسخة المصورة الأصلية (PDF)</h2><p class="small muted">المصدر الأصلي الذي بُني عليه المشروع: 617 صفحة سكان بلا طبقة نصية ({PDF_SIZE_MB} MB)، مرفقة كأصل في إصدار GitHub Releases كمرجع للمصدر. لا يشمله ترخيص CC BY 4.0 للبيانات المنظمة؛ حقوق الطبعة ومقدماتها وفهرسها وحواشيها وصور مسحها لجهة الطبعة. الملفات أعلاه (SQLite والتصديرات) هي النطاق العام النظيف (ص 11–598).</p><div class="cta-row"><a class="btn btn-soft btn-sm" href="{esc(self.pdf_url)}" target="_blank" rel="noopener">{icon("download", 14)} تنزيل PDF الأصلي ({PDF_SIZE_MB} MB)</a><a class="btn btn-soft btn-sm" href="{esc(self.repo)}/releases/latest" target="_blank" rel="noopener">{icon("external", 14)} صفحة الإصدار</a></div></div>
<div class="panel" style="margin-top:1.5rem"><h2 class="panel-title">{icon("terminal", 18)} نسخة الإصدار الكاملة</h2><p class="small muted">يمكنك أيضاً الحصول على جميع الملفات مع الكود والوثائق من صفحة الإصدارات على GitHub، أو استنساخ المستودع وتشغيل الموقع محلياً بأمر <code>python -m http.server 8000</code>.</p><div class="cta-row"><a class="btn btn-soft btn-sm" href="{esc(self.repo)}/releases/latest" target="_blank" rel="noopener">{icon("external", 14)} الإصدارات على GitHub</a><a class="btn btn-soft btn-sm" href="{esc(self.repo)}" target="_blank" rel="noopener">{GITHUB_SVG} المستودع الكامل</a></div></div>
</div></section>
<section class="section section-alt" id="usage"><div class="container">
<div class="section-head"><div><span class="kicker">أمثلة الاستخدام</span><h2>ابدأ في <span class="grad">دقائق</span></h2><p>أمثلة جاهزة للنسخ بلغات وأدوات متعددة. قاعدة SQLite واحدة تكفي للبدء، والتصديرات متاحة لمن لا يريد SQLite.</p></div><div class="section-count"><b>{fmt(c["entities"])}</b> عنصراً · <b>{fmt(c["claims"])}</b> جملة</div></div>
<div data-code-group><div class="code-tabs" role="tablist">{tabs}</div>{panels}</div>
</div></section>
<section class="section"><div class="container">
<div class="section-head"><div><span class="kicker">نموذج البيانات</span><h2>جداول <span class="grad">رئيسية</span></h2><p>المخطط الكامل في <a href="{prefix}downloads/schema.sql" style="color:var(--brand)">schema.sql</a>. كل جدول معرفي مرتبط بالصفحة والمقطع المصدر.</p></div><div class="section-count"><b>{fmt(c["tables"])}</b> جدولاً + <code>meta</code></div></div>
<div class="table-wrap"><table><thead><tr><th>الجدول</th><th>الغرض</th><th>ملاحظات النطاق العام</th></tr></thead><tbody>
<tr><td><code>passages</code></td><td>مقاطع متن المؤلف المنظّمة مع الصفحة والفصل والقسم</td><td>{fmt(c["passages"])} مقطعاً · ص 11–598 · بلا حواشي المحقق</td></tr>
<tr><td><code>entities</code></td><td>العناصر المعرفية الموحّدة (نبات، غذاء، مرض، عضو، طريقة، عَلَم…)</td><td>{fmt(c["entities"])} عنصراً · عدّادات محسوبة من النطاق العام فقط</td></tr>
<tr><td><code>knowledge_cards</code></td><td>بطاقات اقتباسية مع المصادر والصفحات</td><td>{fmt(c["cards"])} بطاقة</td></tr>
<tr><td><code>claims</code></td><td>جمل مصنّفة بحسب قائلها مع الصفحة والمقطع</td><td>{fmt(c["claims"])} جملة · <code>modern_evidence_status=not_reviewed</code></td></tr>
<tr><td><code>hadiths</code></td><td>أحاديث مستخرجة نصياً بلا أحكام</td><td>{fmt(c["hadiths"])} حديثاً · <code>grade*</code> فارغة</td></tr>
<tr><td><code>quran_references</code></td><td>مراجع قرآنية مع السورة والآية عند توفرهما</td><td>{fmt(c["quran"])} مرجعاً</td></tr>
<tr><td><code>taxonomy_verifications</code></td><td>تحقق خارجي من الأسماء اللاتينية/الكيميائية</td><td>{fmt(c["taxonomy"])} صفاً · GBIF + iNaturalist + PubChem</td></tr>
<tr><td><code>relations</code></td><td>علاقات تلازم بين العناصر على مستوى المقاطع</td><td>{fmt(c["relations"])} علاقة</td></tr>
<tr><td><code>images</code>, <code>entity_images</code></td><td>الصور الحرة وتراخيصها ونسبها وربطها بالعناصر</td><td>{fmt(c["images"])} صورة</td></tr>
<tr><td><code>safety_notes</code></td><td>إشارات التحذير من الكتاب وتنبيهات المشروع المنفصلة</td><td>{fmt(c["safety"])} ملاحظة</td></tr>
<tr><td><code>recipes</code>, <code>recipe_ingredients</code></td><td>وصفات/رقى مرشحة آلياً</td><td>{fmt(c["recipes"])} صيغة</td></tr>
<tr><td><code>search_docs</code>, <code>search_fts</code></td><td>فهرس بحث عربي مطبّع (FTS5)</td><td>جاهز للاستعلام بـ MATCH</td></tr>
</tbody></table></div>
</div></section>'''
        title = "البيانات والتحميل — موسوعة الطب النبوي"
        desc = "حمّل قاعدة SQLite وتصديرات JSON و JSONL و CSV و Parquet ومجموعة RAG ومجموعة التدريب والصور الحرة، مع أمثلة استخدام بلغات متعددة."
        ld = [self._dataset_ld(), self.crumbs_ld([("الرئيسية", self.base + "/"), ("البيانات والتحميل", self.clean_url(path))])]
        self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="data", jsonld=ld))
        self.add_page(path, 0.9, "weekly")

    def _usage_samples(self) -> list[tuple[str, str, str]]:
        sql = """-- 1) بحث عربي مطبّع عبر FTS5 (يتجاهل التشكيل والهمزات والتاء المربوطة)
SELECT kind, title, substr(body, 1, 160) AS snippet
FROM search_docs
WHERE doc_id IN (
  SELECT rowid FROM search_fts
  WHERE search_fts MATCH '"الحبه"* AND "السودا"*'
)
LIMIT 5;

-- 2) العناصر الأكثر ذكراً مع حالة التحقق العلمي
SELECT e.entity_id, e.name_ar, e.scientific_name, e.mentions,
       t.verification_status, t.accepted_name, t.family
FROM entities e
LEFT JOIN taxonomy_verifications t USING (entity_id)
ORDER BY e.mentions DESC
LIMIT 10;

-- 3) مقاطع ذكر العسل مع الصفحات
SELECT p.passage_id, p.page_number, substr(p.text, 1, 140) AS excerpt
FROM entity_mentions m
JOIN passages p ON p.passage_id = m.passage_id
WHERE m.entity_id = 'honey'
ORDER BY p.page_number
LIMIT 5;"""
        py = """import sqlite3

con = sqlite3.connect("data/exports/public/pmkb_public.sqlite")
con.row_factory = sqlite3.Row

# أكثر العناصر ذكراً مع الاسم العلمي وحالة التحقق الخارجي
rows = con.execute(\"\"\"
    SELECT e.name_ar, e.scientific_name, e.mentions,
           t.verification_status, t.accepted_name, t.family
    FROM entities e
    LEFT JOIN taxonomy_verifications t USING (entity_id)
    ORDER BY e.mentions DESC
    LIMIT 8
\"\"\").fetchall()
for r in rows:
    print(f"{r['name_ar']} — {r['scientific_name']} -> {r['accepted_name']} ({r['verification_status']})")

# بطاقة عنصر ومقاطعها المصدرية
card = con.execute(
    "SELECT card_id, summary_ar FROM knowledge_cards WHERE entity_id = ?",
    ("black_seed",),
).fetchone()
print(card["card_id"], card["summary_ar"][:160])

# مقاطع عنصر مع التظليل العددي للصفحات
for row in con.execute(\"\"\"
    SELECT p.page_number, substr(p.text, 1, 90) AS excerpt
    FROM entity_mentions m JOIN passages p ON p.passage_id = m.passage_id
    WHERE m.entity_id = 'honey' ORDER BY p.page_number LIMIT 5
\"\"\"):
    print(row["page_number"], row["excerpt"])"""
        js = """// Node.js >= 22.5 باستخدام node:sqlite المدمج (أو better-sqlite3)
import { DatabaseSync } from "node:sqlite";

const db = new DatabaseSync("data/exports/public/pmkb_public.sqlite", { readOnly: true });

const plants = db.prepare(`
  SELECT e.name_ar, e.scientific_name, e.mentions, t.accepted_name, t.family
  FROM entities e
  LEFT JOIN taxonomy_verifications t USING (entity_id)
  WHERE e.entity_type = 'plant'
  ORDER BY e.mentions DESC
  LIMIT 8
`).all();
console.table(plants);

const hadiths = db.prepare(`
  SELECT hadith_id, page_number, substr(hadith_text, 1, 80) AS text
  FROM hadiths ORDER BY page_number LIMIT 5
`).all();
console.log(hadiths);

const hits = db.prepare(`
  SELECT d.kind, d.title, substr(d.body, 1, 120) AS snippet
  FROM search_docs d
  WHERE d.doc_id IN (SELECT rowid FROM search_fts WHERE search_fts MATCH ?)
  LIMIT 5
`).all('"الحبه"*');
console.log(hits);"""
        android = """// Android (Kotlin): انسخ pmkb_public.sqlite إلى app/src/main/assets/
// ثم افتح القاعدة للقراءة فقط (أو استخدم Room مع ملف قاعدة مُعبَّأ مسبقاً)
val dbFile = getDatabasePath("pmkb_public.sqlite")
if (!dbFile.exists()) {
    assets.open("pmkb_public.sqlite").use { input ->
        dbFile.parentFile?.mkdirs()
        dbFile.outputStream().use { output -> input.copyTo(output) }
    }
}
val db = SQLiteDatabase.openDatabase(dbFile.path, null, SQLiteDatabase.OPEN_READONLY)
db.rawQuery(
    "SELECT name_ar, scientific_name, mentions FROM entities ORDER BY mentions DESC LIMIT 5",
    null
).use { c ->
    while (c.moveToNext()) {
        Log.d("PMKB", "${c.getString(0)} — ${c.getString(1)} (${c.getInt(2)})")
    }
}
db.close()"""
        rag = """import json

# corpus_public.jsonl: كل سطر مقطع جاهز للفهرسة الدلالية
# الحقول: chunk_id, page_number, chapter_title, section_title, text, entities, claim_types, ...
docs = [json.loads(line) for line in open("data/exports/rag/corpus_public.jsonl", encoding="utf-8")]
print(len(docs), "chunk(s)")
print(docs[0]["page_number"], docs[0]["text"][:120])

# مثال فهرسة اختياري (يتطلب sentence-transformers):
# from sentence_transformers import SentenceTransformer
# model = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
# vectors = model.encode([d["text"] for d in docs], normalize_embeddings=True)
# ثم استخدم فهرساً متجهاً (FAISS/Chroma) مع إرجاع source_ref لكل مقطع."""
        cli = """# 1) تثبيت الحزمة (من جذر المستودع)
pip install -e ".[core,exports]"

# 2) بحث عربي في القاعدة المحلية
python -m pmkb search "الحبة السوداء"

# 3) أمثلة جاهزة
python examples/python/query.py black_seed
node examples/node/query.mjs honey

# 4) فحوص القبول وتقرير التغطية
python -m pmkb validate

# 5) تشغيل هذا الموقع محلياً (يعمل أيضاً بفتح site/index.html مباشرة)
python -m http.server 8000
# ثم: http://localhost:8000/site/"""
        return [("sql", "SQL", sql), ("python", "Python", py), ("js", "Node.js", js), ("android", "Android (Kotlin)", android),
                ("rag", "RAG", rag), ("cli", "CLI", cli)]

    # ---- about ----
    def build_about(self) -> None:
        path = "about/index.html"
        prefix = self.prefix_for(path)
        c = self.counts
        cov = self.coverage or {}
        oc = cov.get("ocr", {})
        content = f'''<section class="page-head"><div class="container">{self.crumbs(prefix, [("الرئيسية", "index.html"), ("المنهجية والحدود", None)])}<span class="kicker">توثيق المشروع</span><h1>المنهجية <span class="grad">والحدود</span></h1><p class="lead">كيف بُنيت موسوعة الطب النبوي، وما الذي تحققنا منه، وما الذي بقي بحاجة إلى مراجعة بشرية خبيرة. هذه الصفحة تشرح السياسات العلمية والحقوقية التي تحكم البيانات المنشورة.</p></div></section>
<section class="section"><div class="container"><div class="prose">
<h2>1. ما هذا المشروع؟</h2>
<p>موسوعة رقمية مفتوحة المصدر تحوّل كتاب <strong>«الطب النبوي» لابن قيم الجوزية</strong> (ت 751هـ / 1350م) من نسخة مصوّرة (617 صفحة، بلا طبقة نصية) إلى ثلاث طبقات بيانات: نص خام ناتج OCR محلي، ثم نص منظّم إلى فصول وأقسام ومقاطع، ثم معرفة مختصرة (عناصر، بطاقات اقتباسية، ادعاءات مصنّفة، أحاديث، مراجع قرآنية، علاقات تلازم، ملاحظات سلامة). تُنشر الطبقات العامة فقط (صفحات 11–598) بصيغ SQLite و JSON و JSONL و CSV و Parquet ومجموعة RAG ومجموعة تدريب.</p>
<h2>2. المصدر والنطاق</h2>
<ul>
<li><strong>المصدر:</strong> «الطب النبوي لابن القيم الجوزية — مصور.pdf» (617 صفحة، SHA-256 موثق في <code>config/book.json</code>). <a href="{esc(self.pdf_url)}" target="_blank" rel="noopener">النسخة المصورة الأصلية (PDF، {PDF_SIZE_MB} MB)</a> مرفقة كأصل في GitHub Releases كمرجع للمصدر ولا يغطيها ترخيص البيانات. الكتاب الثاني المكتشف («مختصر الطب النبوي») كتاب مختلف ولم يُدمج.</li>
<li><strong>النطاق العام:</strong> صفحات 11–598 (متن المؤلف). <strong>مستبعد من البيانات المنظمة والموقع:</strong> صفحات 1–10 (مقدمات الطبعة/المحقق)، وصفحات 599–617 (الفهرس)، وحواشي المحقق التحريرية، وصور المسح.</li>
<li><strong>الصفحات التي لا نص فيها:</strong> ص40 (لوحة فوتوغرافية كاملة)، وص614–616 (بيضاء/باهتة)، وص238 و406 (شبح باهت غير مقروء، حبر أقل من 1%) — رُوجعت وقُبلت كـ«لا نص» ورُفض النص الهلوسي المسجل فيها.</li>
</ul>
<h2>3. OCR والمراجعة</h2>
<p>استُخدم محرك <strong>Nuqta-Arabic-OCR 0.8B</strong> (GGUF Q8_0 + mmproj f16، ترخيص Apache-2.0) محلياً عبر llama.cpp/CUDA بعد تقييم Tesseract 5.4 وPaddleOCR 2.10 ورفضهما. جرى في مراجعة 2026-12-24 فحص آلي مساعد لكل السجلات ومعاينة بصرية لصفحات المراجعة:</p>
<ul>
<li>أُعيد OCR للصفحات <strong>282 و333 و540</strong> (كان النموذج يكرر أرقاماً/رموزاً بلا معنى بسبب الصور الكبيرة) بعد تدرّج رمادي وموازنة تباين وقناع للوحة الزخرفية في ص282؛ فاستُعيد متنها الكامل ومعه الحاشية التي فصلتها مرحلة البنية.</li>
<li>قُبلت الصفحتان الشبحيتان <strong>238 و406</strong> كـ«لا نص» بدل إبقاء نص هلوسي، وأُزيلتا من المقاطع.</li>
<li>سُجّلت النتائج في <code>data/review/ocr_reviewed.json</code> و<code>data/review/ocr_review_text_audit.json</code> و<code>data/review/text_corrections.json</code> (تصحيح موثق لآية ص282 على النص المنظّم فقط؛ النص الخام لا يُعدّل).</li>
<li>هذه <strong>مراجعة آلية مساعدة</strong> وليست قراءة بشرية خبيرة كاملة للكتاب؛ تبقى الصفحات القصيرة طبيعياً (عناوين فصول وفواصل) موثقة كمراجَعة، ويُنصح بمراجعة بشرية للاستخدام الأكاديمي أو التجاري.</li>
</ul>
<h2>4. فصل حواشي المحقق</h2>
<p>الحواشي التحريرية للطبعة (التخريج والأحكام والتعريفات والتحقيقات) عمل المحقق/الطبعة وحقوقها غير محسومة. في مرحلة البنية تُفصل كتلة الحواشي في نهاية كل صفحة — بناءً على كثافة التشكيل وبداية الحاشية — فتبقى <strong>محلية فقط</strong> في <code>data/processed/footnotes_local.jsonl</code> ولا تدخل المقاطع العامة ({fmt(c["passages"])} مقطعاً) ولا أي تصدير عام. الحواشي المفصولة لا تُنشر ولا تُدمج في حقول أحكام الأحاديث.</p>
<h2>5. الاستخراج والتصنيف</h2>
<ul>
<li><strong>الادعاءات ({fmt(c["claims"])}):</strong> جمل مصنفة بقواعد شفافة <code>rule_based_v1</code> بحسب قائلها: كلام المؤلف، نقل عن الغير، حديث نبوي، آية قرآنية، تجربة منقولة، استنتاج المؤلف. الحالة <code>machine_extracted_unreviewed</code>، وحالة الدليل الحديث <code>not_reviewed</code> افتراضاً.</li>
<li><strong>الأحاديث ({fmt(c["hadiths"])}):</strong> نصوص بين «» في سياق نبوي، مع الراوي المستخرج والمرجع المذكور نصاً. <strong>لا يوجد تخريج خارجي متحقق ولا أحكام صحة/ضعف</strong>؛ حقول <code>grade*</code> فارغة عمداً. تلميحات حواشي المحقق محلية فقط وغير منشورة.</li>
<li><strong>المراجع القرآنية ({fmt(c["quran"])}):</strong> آيات مستخرجة بين ﴿﴾ مع السورة والآية عند توفرهما؛ الترقيم آلي ويحتاج مطابقة نهائية بالمصحف.</li>
<li><strong>البطاقات ({fmt(c["cards"])}) والوصفات ({fmt(c["recipes"])}) والعلاقات ({fmt(c["relations"])}):</strong> استخراجية/قواعدية ولم تُراجع بشرياً بالكامل. الوصفات المعروضة هي صيغ رقى مكتوبة وردت في عناوين الأقسام؛ ليست تعليمات علاجية.</li>
<li><strong>البحث:</strong> حقل بحث مطبّع منفصل يتجاهل التشكيل والهمزات والتاء المربوطة والألف المقصورة (FTS5).</li>
</ul>
<h2>6. التحقق الخارجي من الأسماء العلمية</h2>
<p>خضعت الأسماء اللاتينية/الكيميائية في المعجم (98 اسماً؛ منها {fmt(c["taxonomy"])} ضمن العناصر العامة) لتحقق خارجي عبر <strong>GBIF Backbone</strong> و<strong>iNaturalist</strong> و<strong>PubChem</strong>: 70 اسماً مقبولاً، و15 جنساً، و3 مرادفات، و2 مستخدمان مع تحفظ GBIF، و3 متعددو المرشحين، و5 هويات كيميائية. <strong>هذا التحقق يثبت وجود الاسم اللاتيني/الكيميائي وحالته، ولا يثبت أن الاسم العربي التاريخي في الكتاب يعادل النوع نفسه</strong>؛ تعيين الاسم العربي يبقى تقدير المشروع (<code>commonly_identified</code> / <code>genus_level</code> / <code>uncertain</code>).</p>
<h2>7. الصور والتراخيص</h2>
<p>الصور توضيحية مرشحة وليست تحققاً تصنيفياً: {fmt(c["images"])} صورة مرتبطة بعناصر التصدير العام (من أصل 240 صورة خارجية حرة الترخيص: ويكيميديا كومنز، iNaturalist، Openverse) بتراخيص CC0 أو Public Domain أو CC BY أو CC BY-SA فقط، مع حفظ المؤلف والترخيص ورابط المصدر. رُفضت التراخيص غير التجارية/غير المشتقة وملفات الويكي المحلية وصور الطبعة. قائمة النسب الكاملة في <a href="{prefix}attribution/index.html">صفحة النسب</a> و<code>ATTRIBUTION.md</code>.</p>
<h2>8. السلامة والاستخدام</h2>
<p>المشروع <strong>بحثي تراثي/تعليمي</strong> وليس استشارة طبية ولا تشخيصاً ولا علاجاً ولا فتوى. ملاحظات السلامة الواردة من نص الكتاب إشارات تحذير للمؤلف ({fmt(self.stats["safetyBySource"].get("book_statement", 0))} ملاحظة)، أما التنبيهات الحديثة (4 تنبيهات) فهي من إعداد المشروع ومنفصلة تماماً وحالة دليلها <code>not_reviewed</code>. لا يحتوي المشروع جرعات حديثة موصوفة ولا أحكاماً حديثية معتمدة.</p>
<h2>9. التراخيص والحقوق</h2>
<ul>
<li><strong>الكود:</strong> رخصة MIT (<code>LICENSE</code>) — استخدام تجاري وتعديل وتوزيع مع حفظ الإشعار.</li>
<li><strong>النص التراثي (متن المؤلف ص 11–598):</strong> الملك العام (المؤلف توفي 751هـ/1350م) و<strong>البيانات المنظمة</strong> التي أعدّها المشروع (العناصر، البطاقات، التصنيفات، التحقق، الفهارس) متاحة بموجب <strong>CC BY 4.0</strong> مع النسب للمشروع.</li>
<li><strong>الصور:</strong> لكل صورة ترخيصها الخاص كما في جدول <code>images</code> و<code>ATTRIBUTION.md</code>.</li>
<li><strong>مقدمات الطبعة والفهرس وحواشي المحقق وصور المسح:</strong> غير محسومة الحقوق — محلية فقط وغير منشورة.</li>
</ul>
<h2>10. الحدود المتبقية</h2>
<ul>
<li>لا يوجد تخريج خارجي متحقق لأي حديث، ولا أحكام صحة/ضعف منشورة.</li>
<li>الاستخراج الآلي (كيانات، ادعاءات، بطاقات، علاقات، وصفات) غير مراجع بشرياً بالكامل؛ وتوجد ادعاءات منخفضة الثقة موسومة بذلك.</li>
<li>التحقق من الأسماء العلمية يخص الاسم اللاتيني/الكيميائي لا التعيين التاريخي للاسم العربي.</li>
<li>الصور توضيحية مرشحة (منها 21 صورة لعناصر معجمية غير واردة في المتن تُنشر ضمن أرشيف الصور الكامل لا في صفحات العناصر).</li>
<li>المراجعة البشرية الخبيرة الكاملة للـ OCR وللتصنيفات مستحسنة قبل أي استخدام أكاديمي أو تجاري حرج.</li>
<li>حالة الدليل الحديث <code>not_reviewed</code> لجميع الادعاءات.</li>
</ul>
<h2>11. الاستشهاد</h2>
<p>راجع <a href="{esc(self.repo)}/blob/main/CITATION.cff" target="_blank" rel="noopener">CITATION.cff</a> و<a href="{esc(self.repo)}/blob/main/docs/coverage-report.md" target="_blank" rel="noopener">تقرير التغطية</a> و<a href="{esc(self.repo)}/blob/main/docs/verification-report.md" target="_blank" rel="noopener">تقرير التحقق والمراجعة</a>. آخر تحديث للبيانات: {esc(self.data_gen_date)} · إصدار الموقع: {esc(self.version)}.</p>
</div></div></section>'''
        body = content
        title = "المنهجية والحدود — موسوعة الطب النبوي"
        desc = "منهجية بناء موسوعة الطب النبوي: المصدر والنطاق، OCR والمراجعة، فصل حواشي المحقق، التحقق الخارجي من الأسماء العلمية، الصور والتراخيص، الحدود المتبقية."
        ld = [{"@context": "https://schema.org", "@type": "AboutPage", "name": "المنهجية والحدود", "url": self.clean_url(path), "inLanguage": "ar", "isPartOf": {"@id": self.base + "/#website"}},
              self.crumbs_ld([("الرئيسية", self.base + "/"), ("المنهجية والحدود", self.clean_url(path))])]
        self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="about", jsonld=ld))
        self.add_page(path, 0.7, "monthly")

    # ---- attribution ----
    def build_attribution(self) -> None:
        path = "attribution/index.html"
        prefix = self.prefix_for(path)
        rows = []
        for eid, t in self.thumb.items():
            e = self.entity_by_id.get(eid, {})
            rows.append(f'''<tr><td>{self.entity_img(prefix, eid, alt="")}</td><td><a href="{prefix}entities/{esc(eid)}/index.html" style="color:var(--brand);font-weight:600">{esc(e.get("name_ar") or eid)}</a><br><span class="muted">{esc(e.get("scientific_name") or "")}</span></td><td>{esc(t["author"])}</td><td>{f'<a href="{esc(t["licenseUrl"])}" target="_blank" rel="noopener">{esc(t["license"])}</a>' if t["licenseUrl"] else esc(t["license"])}</td><td class="ltr">{f'<a href="{esc(t["pageUrl"])}" target="_blank" rel="noopener">صفحة المصدر</a>' if t["pageUrl"] else "—"}</td></tr>''')
        src_counts = " · ".join(f"{k}: {v}" for k, v in self.stats["sourceCounts"].items())
        lic_counts = " · ".join(f"{k}: {v}" for k, v in sorted(self.stats["licenseCounts"].items(), key=lambda kv: -kv[1]))
        body = f'''<section class="page-head"><div class="container">{self.crumbs(prefix, [("الرئيسية", "index.html"), ("نسب الصور", None)])}<span class="kicker">توثيق التراخيص</span><h1>نسب <span class="grad">الصور وتراخيصها</span></h1><p class="lead">كل صورة معروضة على الموقع مأخوذة من مصادر حرة الترخيص (Wikimedia Commons و iNaturalist و Openverse) بتراخيص CC0 أو Public Domain أو CC BY أو CC BY-SA، مع حفظ المؤلف والترخيص ورابط المصدر. الصور توضيحية مرشحة وليست تحققاً تصنيفياً.</p><div class="page-meta"><span class="stat-pill">{icon("image", 14)} <b>{fmt(len(rows))}</b> صورة على الموقع</span><span class="stat-pill">{icon("download", 14)} الأرشيف الكامل: <b>240</b> صورة</span></div></div></section>
<section class="section"><div class="container">
<div class="notice notice-info">{icon("info", 18)}<div><strong>المصادر:</strong> {esc(src_counts)}. <strong>التراخيص:</strong> {esc(lic_counts)}. الأرشيف الكامل (240 صورة) يشمل 21 صورة إضافية لعناصر معجمية غير واردة في المتن العام، وهو متاح في <a href="{prefix}data/index.html">مركز التحميل</a> وفي <code>ATTRIBUTION.md</code> بالمستودع. حقوق الطبعة (صور المسح) غير منشورة.</div></div>
<div class="table-wrap"><table><thead><tr><th>الصورة</th><th>العنصر</th><th>المؤلف</th><th>الترخيص</th><th>المصدر</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
</div></section>'''
        title = "نسب الصور وتراخيصها — موسوعة الطب النبوي"
        desc = "قائمة نسب الصور التوضيحية الحرة الترخيص (Wikimedia Commons و iNaturalist و Openverse) المستخدمة في موسوعة الطب النبوي مع المؤلف والترخيص ورابط المصدر."
        ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": "نسب الصور وتراخيصها", "url": self.clean_url(path), "inLanguage": "ar", "isPartOf": {"@id": self.base + "/#website"}},
              self.crumbs_ld([("الرئيسية", self.base + "/"), ("نسب الصور", self.clean_url(path))])]
        self.write(path, self.layout(path=path, title=title, desc=desc, body=body, page="attribution", jsonld=ld))
        self.add_page(path, 0.4, "monthly")

    def build_404(self) -> None:
        body = f'''<section class="section" style="padding-top:calc(var(--header-h) + 80px)"><div class="container" style="text-align:center;max-width:680px">
<div style="display:inline-grid;place-items:center;width:86px;height:86px;border-radius:24px;background:var(--brand-soft);color:var(--brand);margin-bottom:1rem">{icon("search", 38)}</div>
<span class="kicker">الصفحة 404</span><h1 style="font-size:2.2rem;margin:.4rem 0 .7rem">الصفحة غير موجودة</h1>
<p class="lead" style="margin-bottom:1.2rem">الرابط الذي فتحته غير موجود أو تغيّر. يمكنك العودة إلى الصفحة الرئيسية، أو البحث في الموسوعة، أو استعراض العناصر.</p>
<div class="cta-row" style="justify-content:center"><a class="btn btn-primary" href="index.html">{icon("home", 17)} الصفحة الرئيسية</a><a class="btn btn-ghost" href="search/index.html">{icon("search", 17)} البحث الشامل</a><a class="btn btn-soft" href="entities/index.html">{icon("leaf", 17)} العناصر</a></div>
</div></section>'''
        # 404 is served by GitHub Pages at arbitrary URL depths, so link from the site's base path.
        base_path = urlparse(self.base).path.rstrip("/")  # "" for a custom root domain, "/repo" for project Pages
        body_abs = (body.replace('href="index.html"', f'href="{base_path}/index.html"')
                        .replace('href="search/index.html"', f'href="{base_path}/search/index.html"')
                        .replace('href="entities/index.html"', f'href="{base_path}/entities/index.html"'))
        ld_404 = [{"@context": "https://schema.org", "@type": "WebPage", "name": "الصفحة غير موجودة", "url": self.clean_url("404.html"),
                   "inLanguage": "ar", "isPartOf": {"@id": self.base + "/#website"}}]
        self.write("404.html", self.layout(path="404.html", title="الصفحة غير موجودة — موسوعة الطب النبوي", desc="الصفحة المطلوبة غير موجودة في موسوعة الطب النبوي. عد إلى الصفحة الرئيسية أو استخدم البحث الشامل.", body=body_abs, page="404", noindex=True, jsonld=ld_404))
        # not in sitemap

    # ---- sitemap, robots, manifest, llms.txt ----
    def write_meta_files(self) -> None:
        self.downloads = getattr(self, "downloads", [])
        # GitHub Pages custom domain (and any static host that reads CNAME); derived from base_url.
        host = urlparse(self.base).hostname or ""
        if host:
            self.write("CNAME", host + "\n")
        urls = []
        for p in self.pages:
            urls.append(f'  <url><loc>{html.escape(self.clean_url(p["path"]))}</loc><lastmod>{self.build_date}</lastmod>'
                        f'<changefreq>{p["changefreq"]}</changefreq><priority>{p["priority"]:.1f}</priority></url>')
        sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n"
        self.write("sitemap.xml", sitemap)
        self.write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {self.base}/sitemap.xml\n")
        manifest = {
            "name": "موسوعة الطب النبوي", "short_name": "الطب النبوي", "description": self.cfg.get("description"),
            "lang": "ar", "dir": "rtl", "start_url": "./index.html", "scope": "./", "display": "standalone",
            "background_color": "#f7f3ea", "theme_color": "#0e4a38",
            "icons": [{"src": "assets/brand/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                      {"src": "assets/brand/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
                      {"src": "assets/brand/favicon.svg", "sizes": "any", "type": "image/svg+xml"}],
            "shortcuts": [{"name": "العناصر", "url": "entities/index.html"}, {"name": "البحث", "url": "search/index.html"}, {"name": "التحميل", "url": "data/index.html"}],
        }
        self.write("manifest.webmanifest", json.dumps(manifest, ensure_ascii=False, indent=1))
        c = self.counts
        llms = f"""# موسوعة الطب النبوي — Prophetic Medicine Knowledge Base

> قاعدة معرفة عربية مفتوحة المصدر مبنية من كتاب «الطب النبوي» لابن قيم الجوزية (ص 11–598).
> النسخة: {self.version} · اللغة: العربية · الإصدار: {self.build_date}
> الكود: MIT · البيانات المنظمة: CC BY 4.0 · النص التراثي: الملك العام · الصور: بحسب كل ملف

## الصفحات الأساسية
- [الرئيسية]({self.base}/): نظرة عامة وإحصاءات وروابط.
- [العناصر]({self.base}/entities/): {c['entities']} عنصراً معرفياً (نباتات، أغذية، أمراض، أعضاء، طرق علاج، أعلام، كتب).
- [البطاقات]({self.base}/cards/): {c['cards']} بطاقة اقتباسية من متن الكتاب.
- [الفصول]({self.base}/chapters/): {c['chapters']} فصلاً و{c['sections']} قسماً و{c['passages']} مقطعاً.
- [الأحاديث]({self.base}/hadiths/): {c['hadiths']} نصاً حديثياً مستخرجاً (بلا تخريج خارجي أو أحكام).
- [القرآن]({self.base}/quran/): {c['quran']} مرجعاً قرآنياً.
- [ملاحظات السلامة]({self.base}/safety/): {c['safety']} ملاحظة.
- [الوصفات والرقى]({self.base}/recipes/): {c['recipes']} صيغة مرشحة.
- [شبكة الترابط]({self.base}/graph/): {c['relations']} علاقة تلازم.
- [البحث]({self.base}/search/): بحث فوري في كل المحتوى.
- [البيانات والتحميل]({self.base}/data/): SQLite و JSON/JSONL/CSV/Parquet و RAG و التدريب والصور.
- [المنهجية والحدود]({self.base}/about/): التوثيق العلمي والحقوقي الكامل.
- [نسب الصور]({self.base}/attribution/): 240 صورة حرة الترخيص.

## ملفات البيانات المباشرة
- SQLite: {self.base}/downloads/pmkb_public.sqlite
- JSONL: {self.base}/downloads/pmkb-public-jsonl.zip
- Parquet: {self.base}/downloads/pmkb-public-parquet.zip
- RAG: {self.base}/downloads/pmkb-public-rag.zip
- الصور: {self.base}/downloads/pmkb-public-images.zip
- sitemap: {self.base}/sitemap.xml

## حدود الاستخدام
- المشروع بحثي/تعليمي وليس استشارة طبية ولا تخريجاً شرعياً.
- الاستخراج آلي غير مراجع بشرياً بالكامل.
- التحقق من الأسماء العلمية يثبت الاسم اللاتيني/الكيميائي لا التعيين التاريخي للاسم العربي.
- حواشي المحقق غير منشورة ولا توجد أحكام صحة أو ضعف في البيانات العامة.
"""
        self.write("llms.txt", llms)
        site_manifest = {
            "generated_at": now_iso(), "base_url": self.base, "version": self.version, "counts": self.counts,
            "pages": len(self.pages), "images": self.image_count, "downloads": [
                {"name": d["name"], "size": d["size"], "sha256": d["sha256"]} for d in self.downloads],
            "files": {"search_data": (OUT / "assets" / "js" / "search-data.js").stat().st_size if (OUT / "assets" / "js" / "search-data.js").exists() else 0,
                      "graph_data": (OUT / "assets" / "js" / "graph-data.js").stat().st_size if (OUT / "assets" / "js" / "graph-data.js").exists() else 0},
            "notes": "Built from data/exports/public only. No emoji, no external CDN, no local-only footnote hints.",
        }
        self.write("manifest.json", json.dumps(site_manifest, ensure_ascii=False, indent=1))

    # ---- run ----
    def run(self) -> int:
        t0 = datetime.now(timezone.utc)
        if OUT.exists():
            shutil.rmtree(OUT)
        OUT.mkdir(parents=True, exist_ok=True)
        self.copy_static()
        self.prepare_images()
        self.build_downloads()
        self.build_home()
        self.build_entities_index()
        self.build_entity_pages()
        self.build_cards_index()
        self.build_card_pages()
        self.build_chapters_index()
        self.build_chapter_pages()
        self.build_hadiths_index()
        self.build_hadith_pages()
        self.build_quran_index()
        self.build_quran_pages()
        self.build_recipes()
        self.build_safety_index()
        self.build_passage_pages()
        self.build_graph()
        self.build_search()
        self.build_data_page()
        self.build_about()
        self.build_attribution()
        self.build_404()
        self.write_meta_files()
        html_files = list(OUT.rglob("*.html"))
        total_bytes = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
        print(json.dumps({
            "pages": len(self.pages), "html_files": len(html_files), "images": self.image_count,
            "downloads": len(self.downloads), "site_mb": round(total_bytes / 1e6, 1),
            "counts": self.counts, "seconds": round((datetime.now(timezone.utc) - t0).total_seconds(), 1),
        }, ensure_ascii=False))
        return 0


def main() -> int:
    return Site().run()


if __name__ == "__main__":
    raise SystemExit(main())
