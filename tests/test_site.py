"""Acceptance tests for the static, SEO-first showcase site (`site/`).

The site is built from data/exports/public only. These tests run against the tracked site files
and public exports, so they also work in a clean CI checkout without the local working DB.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import zipfile
from pathlib import Path
from urllib.parse import unquote

import pytest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
PUB = ROOT / "data" / "exports" / "public"
pytestmark = pytest.mark.skipif(not (SITE / "manifest.json").exists() or not PUB.exists(),
                                reason="site not built (run: python scripts/build_site.py)")
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u2B00-\u2BFF]")
BASE_URL = json.loads((ROOT / "config/site.json").read_text(encoding="utf-8"))["base_url"].rstrip("/")


def jl(path: Path) -> list[dict]:
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def html_files() -> list[Path]:
    return sorted(SITE.rglob("*.html"))


def test_site_files_present_and_self_contained():
    required = [
        "index.html", "404.html", "CNAME", ".nojekyll", "robots.txt", "sitemap.xml", "manifest.webmanifest", "llms.txt",
        "assets/css/site.css", "assets/js/site.js", "assets/js/search-data.js", "assets/js/graph-data.js",
        "assets/brand/logo-mark.svg", "assets/brand/logo-mark.png", "assets/brand/favicon.svg", "assets/brand/favicon.ico",
        "assets/brand/icon-512.png", "assets/brand/icon-192.png", "assets/brand/apple-touch-icon.png", "assets/brand/og-image.png",
        "assets/fonts/amiri-400.woff2", "assets/fonts/amiri-700.woff2", "assets/fonts/plex-arabic-400.woff2",
        "assets/fonts/plex-arabic-600.woff2", "assets/fonts/pmkb-honorifics.woff2", "assets/fonts/LICENSE-NOTICE.md",
        "downloads/pmkb_public.sqlite", "downloads/pmkb-public-jsonl.zip", "downloads/pmkb-public-parquet.zip",
        "downloads/pmkb-public-rag.zip", "downloads/pmkb-public-images.zip",
        "entities/index.html", "cards/index.html", "chapters/index.html", "hadiths/index.html", "quran/index.html",
        "safety/index.html", "recipes/index.html", "graph/index.html", "search/index.html", "data/index.html",
        "about/index.html", "attribution/index.html",
    ]
    chapter = f"chapters/{jl(PUB / 'jsonl/chapters.jsonl')[0]['chapter_id']}/index.html"
    hadith = f"hadiths/{jl(PUB / 'jsonl/hadiths.jsonl')[0]['hadith_id']}/index.html"
    quran = f"quran/{jl(PUB / 'jsonl/quran_references.jsonl')[0]['quran_ref_id']}/index.html"
    recipe = f"recipes/{jl(PUB / 'jsonl/recipes.jsonl')[0]['recipe_id']}/index.html"
    for rel in required + ["entities/black_seed/index.html", "cards/card-0001/index.html", chapter, hadith, quran, recipe]:
        assert (SITE / rel).exists(), f"missing site asset: {rel}"
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert 'lang="ar"' in html and 'dir="rtl"' in html
    assert "assets/css/site.css" in html and "assets/js/site.js" in html
    # no external CDN scripts/styles; everything is local
    assert not re.search(r'<(?:script[^>]+src|link[^>]+rel="stylesheet"[^>]+href)="(?:https?:)?//', html, re.I)


def test_site_manifest_matches_public_export_and_counts():
    manifest = json.loads((SITE / "manifest.json").read_text(encoding="utf-8"))
    counts = manifest["counts"]
    tc = json.loads((PUB / "manifest.json").read_text(encoding="utf-8"))["table_counts"]
    assert counts["entities"] == tc["entities"] == 233
    assert counts["cards"] == tc["knowledge_cards"] == 233
    assert counts["passages"] == tc["passages"] == 636
    assert counts["hadiths"] == tc["hadiths"] == 337
    assert counts["quran"] == tc["quran_references"] == 132
    assert counts["claims"] == tc["claims"] == 4319
    assert counts["safety"] == tc["safety_notes"] == 410
    assert counts["recipes"] == tc["recipes"] == 4
    assert counts["images"] == tc["images"] == 219
    assert counts["taxonomy"] == tc["taxonomy_verifications"] == 86
    assert counts["chapters"] == tc["chapters"] == 18
    assert counts["sections"] == tc["sections"] == 284
    assert counts["relations"] == tc["relations"] == 4575
    assert counts["tables"] == len([t for t in tc if t != "meta"]) == 35
    assert manifest["pages"] == 1606
    assert manifest["images"] == 219 and manifest["version"] == "0.3.0"
    assert manifest["base_url"] == BASE_URL
    # one HTML page per registered page + 404
    assert len(html_files()) == manifest["pages"] + 1
    # registered pages exist and are unique
    sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>([^<]+)</loc>", sitemap)
    assert len(locs) == manifest["pages"]
    assert len(set(locs)) == len(locs)
    assert all(u.startswith(BASE_URL + "/") for u in locs)
    assert f"{BASE_URL}/entities/black_seed/" in locs
    assert any(u.startswith(f"{BASE_URL}/passages/") for u in locs)
    assert f"{BASE_URL}/search/" in locs
    assert f"{BASE_URL}/404" not in sitemap
    # downloads listed in manifest exist with matching sha256
    for d in manifest["downloads"]:
        p = SITE / "downloads" / d["name"]
        assert p.exists(), d["name"]
        assert p.stat().st_size == d["size"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == d["sha256"]


def test_every_page_has_seo_metadata_and_valid_jsonld():
    seen_titles: dict[str, str] = {}
    checked = 0
    for p in html_files():
        rel = str(p.relative_to(SITE)).replace("\\", "/")
        html = p.read_text(encoding="utf-8")
        assert "<title>" in html and re.search(r"<title>[^<]{8,}</title>", html), rel
        title = re.search(r"<title>([^<]+)</title>", html).group(1)
        desc = re.search(r'<meta name="description" content="([^"]+)"', html)
        assert desc and (len(desc.group(1)) >= 40 or rel == "404.html"), rel
        canon = re.search(r'<link rel="canonical" href="([^"]+)"', html)
        assert canon and canon.group(1).startswith(BASE_URL + "/"), rel
        assert '<meta property="og:title"' in html and '<meta property="og:image" content="https' in html, rel
        assert '<meta name="twitter:card" content="summary_large_image">' in html, rel
        assert html.count("<h1") == 1, f"{rel}: expected exactly one h1"
        lds = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        assert lds, f"{rel}: missing JSON-LD"
        for raw in lds:
            obj = json.loads(raw)
            assert isinstance(obj, dict) and "@type" in obj and "@context" in obj
        if rel != "404.html":
            assert title not in seen_titles, f"duplicate title: {title} ({rel} vs {seen_titles.get(title)})"
            seen_titles[title] = rel
        checked += 1
    assert checked == 1607


def test_no_emoji_and_no_local_or_edition_leaks():
    # House style: zero emoji in the site, READMEs and user-facing docs.
    for p in list(html_files()) + [SITE / "assets/css/site.css", SITE / "assets/js/site.js",
                                   SITE / "assets/js/search-data.js", SITE / "assets/js/graph-data.js",
                                   ROOT / "README.md", ROOT / "README_EN.md", ROOT / "docs/verification-report.md",
                                   ROOT / "site_src/brand/logo-mark.svg"]:
        text = p.read_text(encoding="utf-8")
        assert not EMOJI_RE.search(text), f"emoji found in {p.relative_to(ROOT)}"
    # Local-only / restricted material must never appear in public site files.
    leaks = ["takhrij_hints", "edition_restricted", "data/knowledge", "data/raw", "data/database",
             "data/exports/all", "takhrij_hints_local", "editor_footnote"]
    for p in list(html_files()) + [SITE / "assets/js/search-data.js", SITE / "assets/js/graph-data.js",
                                   SITE / "assets/js/site.js", SITE / "assets/css/site.css",
                                   SITE / "llms.txt", SITE / "sitemap.xml"]:
        text = p.read_text(encoding="utf-8")
        for term in leaks:
            assert term not in text, f"{term} leaked in {p.relative_to(ROOT)}"
    # Separated edition footnotes (actual footnote text) must not appear in the public site.
    sample_footnotes = ["أخرجه البخاري في «التاريخ الكبير»", "الفوائد المجموعة", "حديث موضوع - أخرجه أبو يعلى"]
    everything = "\n".join(p.read_text(encoding="utf-8") for p in html_files())
    for s in sample_footnotes:
        assert s not in everything, f"edition footnote text leaked into site: {s}"


def test_internal_links_resolve_and_assets_exist():
    link_re = re.compile(r'(?:href|src)="([^"]+)"')
    missing = []
    for p in html_files():
        if p.name == "404.html":
            continue
        html = p.read_text(encoding="utf-8")
        for m in link_re.finditer(html):
            u = m.group(1)
            if u.startswith(("http://", "https://", "mailto:", "data:", "javascript:", "#")) or not u:
                continue
            base = unquote(u.split("#")[0].split("?")[0])
            if not base:
                continue
            target = (p.parent / base).resolve()
            if not target.exists():
                missing.append((str(p.relative_to(SITE)), u))
    assert not missing, f"{len(missing)} broken internal links, e.g. {missing[:8]}"


def test_entity_pages_are_rendered_with_verification_and_mentions():
    html = (SITE / "entities/black_seed/index.html").read_text(encoding="utf-8")
    assert "الحبة السوداء" in html and "Nigella sativa" in html
    assert "اسم مقبول متحقق" in html and "GBIF 5371700" in html and "iNaturalist 122834" in html
    assert "https://www.gbif.org/species/5371700" in html
    assert "9" in html and "ص 427" in html and "card-0001" in html
    assert '"@type":"DefinedTerm"' in html and '"@type":"BreadcrumbList"' in html
    assert "صورة توضيحية مرشحة" in html and "Roger Culos" in html and "CC BY-SA" in html
    # all entity pages exist, have an h1 and entity JSON-LD
    for e in jl(PUB / "jsonl/entities.jsonl"):
        page = SITE / "entities" / e["entity_id"] / "index.html"
        assert page.exists(), e["entity_id"]
        t = page.read_text(encoding="utf-8")
        assert f"<h1>{e['name_ar']}</h1>" in t or e["name_ar"] in t
        assert '"@type":"DefinedTerm"' in t


def test_detail_pages_for_cards_hadiths_quran_chapters_recipes_passages():
    # card
    t = (SITE / "cards/card-0001/index.html").read_text(encoding="utf-8")
    assert "حَبَّةُ السَّوْدَاءِ" in t and "مصدر الخلاصة" in t and "passages/" in t
    # hadith: 337 pages, explicit no-grading wording
    assert len(list((SITE / "hadiths").glob("hdt-*/index.html"))) == 337
    t = (SITE / "hadiths/hdt-00001/index.html").read_text(encoding="utf-8")
    assert "تخريج غير متحقق" in t and "ليس حكماً بصحة أو ضعف" in t and "grade = NULL" in t
    # quran
    q0 = jl(PUB / "jsonl/quran_references.jsonl")[0]
    assert len(list((SITE / "quran").glob("qrn-*/index.html"))) == 132
    t = (SITE / "quran" / q0["quran_ref_id"] / "index.html").read_text(encoding="utf-8")
    assert "﴿" in t and '"@type":"Quotation"' in t
    # chapters
    assert len(list((SITE / "chapters").glob("ch-*/index.html"))) == 18
    # recipes: 4 formulas with clear non-medical notice
    r0 = jl(PUB / "jsonl/recipes.jsonl")[0]
    assert len(list((SITE / "recipes").glob("rcp-*/index.html"))) == 4
    t = (SITE / "recipes" / r0["recipe_id"] / "index.html").read_text(encoding="utf-8")
    assert "ليست تعليمات علاجية" in t
    # passages: 636 pages, anchors for claims, clean body without inline edition footnote
    assert len(list((SITE / "passages").glob("psg-*/index.html"))) == 636
    p53 = [p for p in jl(PUB / "jsonl/passages.jsonl") if p["page_number"] == 53 and "الْعَسَلَ" in p["text"]][0]
    t = (SITE / "passages" / p53["passage_id"] / "index.html").read_text(encoding="utf-8")
    assert "انظر (ص٣١٣)" not in t and "أخرجه البخاري" not in t
    assert "الْبَلَاءِ" in t and 'id="claims"' in t
    assert any(cid in t for cid in re.findall(r"clm-\d+", t))


def test_data_page_search_and_graph_assets():
    data_html = (SITE / "data/index.html").read_text(encoding="utf-8")
    assert '"@type":"Dataset"' in data_html
    for needle in ["pmkb_public.sqlite", "pmkb-public-jsonl.zip", "pmkb-public-parquet.zip", "pmkb-public-rag.zip",
                   "pmkb-public-images.zip", "Android (Kotlin)", "Node.js", "Python", "RAG", "SHA-256"]:
        assert needle in data_html, needle
    js = (SITE / "assets/js/search-data.js").read_text(encoding="utf-8")
    assert js.startswith("window.PMK_SEARCH=")
    data = json.loads(js[len("window.PMK_SEARCH="):].strip().rstrip(";"))
    assert len(data["entities"]) == 233 and len(data["cards"]) == 233 and len(data["hadiths"]) == 337
    assert len(data["quran"]) == 132 and len(data["passages"]) == 636 and len(data["claims"]) == 4319
    assert len(data["recipes"]) == 4
    gjs = (SITE / "assets/js/graph-data.js").read_text(encoding="utf-8")
    gd = json.loads(gjs[len("window.PMK_GRAPH="):].strip().rstrip(";"))
    assert len(gd["nodes"]) == 233 and len(gd["edges"]) > 1000
    assert all(len(e) == 3 and isinstance(e[0], str) for e in gd["edges"][:10])


def test_downloads_are_real_archives_and_public_sqlite_is_aligned():
    dl = SITE / "downloads"
    con = sqlite3.connect(str(dl / "pmkb_public.sqlite"))
    try:
        assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        for table, n in {"entities": 233, "knowledge_cards": 233, "passages": 636, "hadiths": 337,
                         "quran_references": 132, "claims": 4319, "safety_notes": 410, "recipes": 4,
                         "images": 219, "taxonomy_verifications": 86, "relations": 4575, "takhrij_hints": 0}.items():
            assert con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == n, table
        # no mention/page outside the public scope
        assert con.execute("SELECT COUNT(*) FROM passages WHERE page_number NOT BETWEEN 11 AND 598").fetchone()[0] == 0
        assert con.execute("SELECT COUNT(*) FROM entity_mentions WHERE page_number NOT BETWEEN 11 AND 598").fetchone()[0] == 0
        # public entity counters equal public mentions
        mismatch = con.execute(
            "SELECT COUNT(*) FROM entities e WHERE e.mentions != (SELECT COUNT(*) FROM entity_mentions m WHERE m.entity_id=e.entity_id) "
            "OR e.passage_count != (SELECT COUNT(DISTINCT m.passage_id) FROM entity_mentions m WHERE m.entity_id=e.entity_id)").fetchone()[0]
        assert mismatch == 0
        assert con.execute("SELECT mentions FROM entities WHERE entity_id='black_seed'").fetchone()[0] == 9
        assert con.execute("SELECT COUNT(*) FROM entities WHERE entity_id IN ('zad_almaad','al_hawi','chickpea','sesame_oil')").fetchone()[0] == 0
        # hadith grades stay NULL; hints empty
        assert con.execute("SELECT COUNT(*) FROM hadiths WHERE grade IS NOT NULL OR grade_by IS NOT NULL OR grade_source IS NOT NULL OR external_url IS NOT NULL").fetchone()[0] == 0
        # public passages contain no footnote-like blocks
        for (text,) in con.execute("SELECT text FROM passages"):
            assert "أخرجه" not in text and not re.search(r"\((?:١|٢|٣)\)\s*(?:صحيح|ضعيف|حسن|موضوع)\s*[-–]", text)
    finally:
        con.close()
    with zipfile.ZipFile(dl / "pmkb-public-jsonl.zip") as z:
        names = z.namelist()
        assert "jsonl/entities.jsonl" in names and "jsonl/passages.jsonl" in names and "jsonl/hadiths.jsonl" in names
        ent = [json.loads(x) for x in z.read("jsonl/entities.jsonl").decode("utf-8").splitlines() if x.strip()]
        assert len(ent) == 233
    with zipfile.ZipFile(dl / "pmkb-public-images.zip") as z:
        names = z.namelist()
        jpgs = [n for n in names if n.lower().endswith(".jpg")]
        assert len(jpgs) == 240, f"expected 240 licensed images, got {len(jpgs)}"
        assert "external_manifest.json" in names and "ATTRIBUTION.md" in names
    with zipfile.ZipFile(dl / "pmkb-public-parquet.zip") as z:
        assert "parquet/entities.parquet" in z.namelist()
    with zipfile.ZipFile(dl / "pmkb-public-rag.zip") as z:
        assert "corpus_public.jsonl" in z.namelist() and "manifest.json" in z.namelist()
    with zipfile.ZipFile(dl / "pmkb-public-training.zip") as z:
        assert "qa_all.jsonl" in z.namelist() and "DATASET_CARD.md" in z.namelist()


def test_custom_domain_cname_and_site_domain_seo():
    from urllib.parse import urlparse
    host = urlparse(BASE_URL).hostname
    assert (SITE / "CNAME").read_text(encoding="utf-8").strip() == host, "CNAME must match the base_url host"
    assert not urlparse(BASE_URL).path.strip("/"), "custom-domain site lives at the domain root"
    robots = (SITE / "robots.txt").read_text(encoding="utf-8")
    assert f"Sitemap: {BASE_URL}/sitemap.xml" in robots
    sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
    assert all(u.split("/")[2] == host for u in re.findall(r"<loc>([^<]+)</loc>", sitemap))
    assert "github.io" not in sitemap
    llms = (SITE / "llms.txt").read_text(encoding="utf-8")
    assert f"({BASE_URL}/" in llms and "github.io" not in llms
    # 404 on a root custom domain must link to root-absolute paths (never to /<host>/...)
    nf = (SITE / "404.html").read_text(encoding="utf-8")
    assert 'href="/index.html"' in nf and f'href="/{host}' not in nf
    # logo is served as a cached image asset, never inlined into pages; icons stay small
    assert (SITE / "assets/brand/logo-mark.png").stat().st_size < 200_000
    assert (SITE / "assets/brand/icon-512.png").stat().st_size < 120_000
    assert (SITE / "assets/brand/favicon.svg").stat().st_size < 20_000
    for p in html_files():
        text = p.read_text(encoding="utf-8")
        # the original 673 KB logo SVG (a raster wrapped in <image>) must never be inlined into pages
        assert "data:image/png;base64,iVBOR" not in text, f"raster logo inlined into {p.relative_to(SITE)}"
        assert "xlink:href=\"data:image" not in text, f"logo SVG inlined into {p.relative_to(SITE)}"
    assert (SITE / "index.html").stat().st_size < 120_000
    assert (SITE / "cards/index.html").stat().st_size < 600_000
    assert "PMKB Honorifics" in (SITE / "assets/css/site.css").read_text(encoding="utf-8")
    # the original scan PDF (too large for git) is linked from the data/about pages and READMEs via Releases
    pdf = "al-tibb-al-nabawi-original-scan.pdf"
    assert pdf in (SITE / "data/index.html").read_text(encoding="utf-8")
    assert pdf in (SITE / "about/index.html").read_text(encoding="utf-8")
    assert pdf in (ROOT / "README.md").read_text(encoding="utf-8") and pdf in (ROOT / "README_EN.md").read_text(encoding="utf-8")


def test_social_and_brand_assets_correct_size():
    from PIL import Image
    assert Image.open(SITE / "assets/brand/og-image.png").size == (1200, 630)
    assert Image.open(ROOT / "docs/assets/social-preview.png").size == (1280, 640)
    assert Image.open(SITE / "assets/brand/icon-512.png").size == (512, 512)
    assert Image.open(SITE / "assets/brand/icon-192.png").size == (192, 192)
    assert Image.open(SITE / "assets/brand/apple-touch-icon.png").size == (180, 180)
    assert (SITE / "assets/brand/favicon.ico").exists()
    assert (ROOT / "docs/assets/banner.png").exists()
    assert (ROOT / "docs/assets/architecture.png").exists()
    assert (ROOT / "docs/assets/features.png").exists()
    assert (ROOT / "docs/assets/site-preview.png").exists()
