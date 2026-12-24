#!/usr/bin/env python3
"""Generate brand assets, badges and README graphics (no emoji, no external services).

Uses the locally installed Chrome/Chromium headless to rasterise HTML templates with the
project's own fonts (Amiri + IBM Plex Sans Arabic, SIL OFL 1.1). Outputs:
  site_src/brand/{favicon.svg,icon-512.png,icon-192.png,apple-touch-icon.png,favicon-32.png,favicon.ico,
                  logo-lockup.png,og-image.png}
  docs/assets/{banner.png,logo.png,architecture.png,features.png,verification.png,social-preview.png}
  docs/assets/badges/*.svg
Run before scripts/build_site.py (so site/assets/brand gets the PNG/SVG files).
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "site_src"
BRAND = SRC / "brand"
FONTS = SRC / "fonts"
DOCS_ASSETS = ROOT / "docs" / "assets"
BADGES = DOCS_ASSETS / "badges"
TMP = ROOT / "build_tmp" / "brand"

_SITE_CFG = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8")) if (ROOT / "config" / "site.json").exists() else {}
BASE_URL = (_SITE_CFG.get("base_url") or "https://tibb-nabawi.i8x.net").rstrip("/")
SITE_HOST = BASE_URL.split("://", 1)[-1].rstrip("/")
REPO_SLUG = (_SITE_CFG.get("repo_url") or "https://github.com/rn0x/prophetic-medicine-kb").split("github.com/", 1)[-1].strip("/")

CHROME_CANDIDATES = [
    os.environ.get("CHROME_BIN", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def find_chrome() -> str:
    for c in CHROME_CANDIDATES:
        if c and Path(c).exists():
            return c
    raise RuntimeError("Chrome/Chromium not found; set CHROME_BIN")


CHROME = find_chrome()


def font_url(name: str) -> str:
    return (FONTS / name).resolve().as_uri()


def font_css() -> str:
    return f"""
@font-face {{ font-family: "Amiri"; src: url("{font_url('amiri-700.woff2')}") format("woff2"); font-weight: 700; }}
@font-face {{ font-family: "Amiri"; src: url("{font_url('amiri-400.woff2')}") format("woff2"); font-weight: 400; }}
@font-face {{ font-family: "Plex"; src: url("{font_url('plex-arabic-600.woff2')}") format("woff2"); font-weight: 600; }}
@font-face {{ font-family: "Plex"; src: url("{font_url('plex-arabic-400.woff2')}") format("woff2"); font-weight: 400; }}
@font-face {{ font-family: "PMKB Honorifics"; src: url("{font_url('pmkb-honorifics.woff2')}") format("woff2"); font-weight: 400 700; unicode-range: U+FD40-FD45, U+FDFF; }}
* {{ box-sizing: border-box; }} html, body {{ margin: 0; padding: 0; }}
body {{ font-family: "Plex", "PMKB Honorifics", "Segoe UI", Tahoma, sans-serif; direction: rtl; }}
.display {{ font-family: "Amiri", "PMKB Honorifics", serif; }}
"""


def shot(html: str, out: Path, width: int, height: int, transparent: bool = False, scale: int = 1) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = TMP / (out.stem + "_" + str(width) + ".html")
    tmp.write_text(html, encoding="utf-8")
    args = [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-sandbox",
            f"--window-size={width},{height}", f"--force-device-scale-factor={scale}",
            "--virtual-time-budget=4000", f"--screenshot={out}"]
    if transparent:
        args.append("--default-background-color=00000000")
    args.append(tmp.resolve().as_uri())
    subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    if not out.exists() or out.stat().st_size < 80:
        raise RuntimeError(f"failed to render {out}")
    print(f"rendered {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


def _svg_mark_png_source() -> Path:
    """Pixel source for the logo mark: extract an embedded raster (data:image/png;base64,...)
    from logo-mark.svg when present (keeps the supplied artwork pixel-exact), else rasterise the SVG."""
    svg_path = BRAND / "logo-mark.svg"
    txt = svg_path.read_text(encoding="utf-8")
    m = re.search(r"data:image/(?:png|jpe?g);base64,([A-Za-z0-9+/=\s]+)", txt)
    out = TMP / "logo-mark-source.png"
    if m:
        raw = base64.b64decode(re.sub(r"\s+", "", m.group(1)))
        Image.open(io.BytesIO(raw)).convert("RGBA").save(out)
    else:
        png_from_svg(svg_path, out, 1024)
    return out


def _trimmed_mark():
    """Square transparent crop of the logo mark (trimmed transparent margins)."""
    im = Image.open(_svg_mark_png_source()).convert("RGBA")
    bbox = im.getchannel("A").getbbox() or im.getbbox()
    if bbox:
        im = im.crop(bbox)
    side = max(im.size)
    sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2), im)
    return sq


def _mark_canvas(size: int, pad: float = 0.0, bg: tuple[int, int, int, int] | None = None):
    mark = _trimmed_mark()
    canvas = Image.new("RGBA", (size, size), bg or (0, 0, 0, 0))
    inner = max(1, int(round(size * (1 - 2 * pad))))
    mark = mark.resize((inner, inner), Image.LANCZOS)
    off = (size - inner) // 2
    canvas.alpha_composite(mark, (off, off))
    return canvas


def _mark_data_uri(size: int, pad: float = 0.0) -> str:
    buf = io.BytesIO()
    _mark_canvas(size, pad).save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _save_mark_png(out: Path, size: int, pad: float = 0.0, bg: tuple[int, int, int, int] | None = None) -> None:
    _mark_canvas(size, pad, bg).save(out, "PNG", optimize=True)


def make_icons() -> None:
    # Web mark + favicons (transparent); app icons on a soft cream tile (safe zone respected for maskable)
    _save_mark_png(BRAND / "logo-mark.png", 512, pad=0.02)
    _save_mark_png(BRAND / "favicon-32.png", 32, pad=0.02)
    _save_mark_png(BRAND / "favicon-16.png", 16, pad=0.0)
    for name, size in (("icon-512.png", 512), ("icon-192.png", 192), ("apple-touch-icon.png", 180)):
        _save_mark_png(BRAND / name, size, pad=0.13, bg=(247, 243, 234, 255))
    # compact SVG favicon: embeds a 64px PNG instead of the full 1254px artwork
    fav = _mark_data_uri(64, pad=0.02)
    (BRAND / "favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64" role="img" aria-label="موسوعة الطب النبوي">'
        f'<title>موسوعة الطب النبوي</title><image width="64" height="64" href="{fav}"/></svg>\n', encoding="utf-8")
    try:
        ico = Image.open(BRAND / "favicon-32.png").convert("RGBA")
        ico.save(BRAND / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
        print("wrote favicon.ico")
    except Exception as exc:  # noqa: BLE001
        print("favicon.ico skipped:", exc)
    print("wrote logo-mark.png, favicon.svg and app icons from the supplied logo")


def lockup_html(dark: bool = False) -> str:
    mark = f'<img src="{_mark_data_uri(360)}" alt="" width="208" height="208" style="display:block;width:208px;height:208px;object-fit:contain">'
    fg = "#f4efe3" if dark else "#15251d"
    sub = "#d9c7a3" if dark else "#6b766e"
    return f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{font_css()}
html,body{{background:transparent}} .wrap{{width:1120px;height:260px;display:flex;align-items:center;gap:38px;padding:0 16px}}
.mark{{width:208px;height:208px;flex:0 0 auto}} .mark img{{display:block;width:208px;height:208px;object-fit:contain}}
.t{{display:flex;flex-direction:column;gap:6px}} .ar{{font-family:"Amiri","PMKB Honorifics";font-weight:700;font-size:104px;line-height:1.05;color:{fg};white-space:nowrap}}
.en{{font-weight:600;font-size:29px;letter-spacing:.02em;color:{sub};direction:ltr;text-align:right}}
.tag{{font-size:22px;color:{sub};margin-top:4px}}</style></head><body>
<div class="wrap"><div class="mark">{mark}</div><div class="t"><div class="ar">موسوعة الطب النبوي</div><div class="en">PROPHETIC MEDICINE KNOWLEDGE BASE</div><div class="tag">قاعدة معرفة رقمية مفتوحة المصدر · ابن قيم الجوزية</div></div></div>
</body></html>"""


def make_lockups() -> None:
    shot(lockup_html(False), BRAND / "logo-lockup.png", 1120, 260, transparent=True)
    shot(lockup_html(True), DOCS_ASSETS / "logo-dark.png", 1120, 260, transparent=True)
    shutil.copyfile(BRAND / "logo-lockup.png", DOCS_ASSETS / "logo.png")


def data() -> dict:
    m = ROOT / "site" / "manifest.json"
    if m.exists():
        return json.loads(m.read_text(encoding="utf-8"))
    cov = ROOT / "data" / "review" / "coverage.json"
    c = json.loads(cov.read_text(encoding="utf-8")) if cov.exists() else {}
    return {"counts": {"entities": c.get("entities", {}).get("matched_in_text", 233), "cards": c.get("knowledge", {}).get("cards_public", 230),
                       "passages": c.get("structure", {}).get("passages_public", 636), "hadiths": c.get("knowledge", {}).get("hadiths", 337),
                       "quran": 132, "claims": c.get("knowledge", {}).get("claims", 4383), "images": 219, "taxonomy": 86,
                       "safety": 410, "relations": c.get("knowledge", {}).get("relations", 5055)}}


def make_og() -> None:
    c = data()["counts"]
    mark = f'<img src="{_mark_data_uri(320)}" alt="" width="104" height="104" style="display:block;width:104px;height:104px;object-fit:contain">'
    stats = [("233" if not c.get("entities") else c["entities"], "عنصراً معرفياً"), ("230" if not c.get("cards") else c["cards"], "بطاقة اقتباسية"),
             (c.get("passages", 636), "مقطعاً من المتن"), (c.get("hadiths", 337), "حديثاً منقولاً"), (c.get("taxonomy", 86), "اسم علمي متحقق")]
    stats_html = "".join(f'<div class="s"><b>{v}</b><span>{l}</span></div>' for v, l in stats)
    html = f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{font_css()}
body{{width:1200px;height:630px;background:radial-gradient(60% 70% at 88% 10%, #1e6e56 0%, transparent 60%), radial-gradient(50% 60% at 6% 90%, #263f31 0%, transparent 60%), #0c211b;color:#f5efe2;position:relative;overflow:hidden}}
.pat{{position:absolute;inset:0;opacity:.5;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='96' height='96' viewBox='0 0 96 96'%3E%3Cg fill='none' stroke='%23e3bd78' stroke-opacity='.16' stroke-width='1'%3E%3Cpath d='M48 8l9 22 22-9-9 22 22 9-22 9 9 22-22-9-9 22-9-22-22 9 9-22-22-9 22-9-9-22 22 9z'/%3E%3Ccircle cx='48' cy='48' r='10'/%3E%3C/g%3E%3C/svg%3E");mask-image:linear-gradient(90deg,#000,transparent 70%)}}
.top{{position:absolute;top:54px;right:64px;display:flex;align-items:center;gap:24px}}
.top svg{{width:104px;height:104px}} .top .eyebrow{{font-size:21px;color:#e3bd78;letter-spacing:.02em;margin-bottom:4px}}
.top h1{{font-family:"Amiri";font-weight:700;font-size:76px;margin:0;line-height:1.05}}
.top .en{{font-size:18px;letter-spacing:.14em;color:#b9c9bf;direction:ltr;text-align:right;margin-top:4px}}
.mid{{position:absolute;top:250px;right:64px;left:64px}}
.mid p{{margin:0;font-size:29px;line-height:1.7;color:#e9e2d2;max-width:960px}}
.chips{{display:flex;gap:10px;margin-top:22px;flex-wrap:wrap}}
.chip{{font-size:19px;padding:7px 16px;border-radius:999px;border:1px solid rgba(227,189,120,.38);background:rgba(227,189,120,.08);color:#f0d391}}
.bottom{{position:absolute;left:64px;right:64px;bottom:50px;display:flex;align-items:flex-end;justify-content:space-between}}
.stats{{display:flex;gap:14px}} .s{{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.13);border-radius:16px;padding:13px 20px;min-width:128px}}
.s b{{display:block;font-size:34px;font-weight:600;color:#f5efe2;line-height:1.2}} .s span{{font-size:16px;color:#b9c9bf}}
.url{{font-size:16px;color:#e3bd78;direction:ltr;letter-spacing:0;white-space:nowrap}}
</style></head><body><div class="pat"></div>
<div class="top"><div style="width:104px;height:104px">{mark}</div><div><div class="eyebrow">موسوعة رقمية مفتوحة المصدر · الإصدار v0.3.0</div><h1>موسوعة الطب النبوي</h1><div class="en">PROPHETIC MEDICINE KNOWLEDGE BASE · IBN QAYYIM AL-JAWZIYYA</div></div></div>
<div class="mid"><p>من النسخة المصوّرة لكتاب «الطب النبوي» إلى قاعدة معرفة عربية: عناصر وبطاقات وأحاديث ومراجع قرآنية وصور موثقة الترخيص — بيانات مفتوحة للبحث والتحليل والذكاء الاصطناعي.</p>
<div class="chips"><span class="chip">{c.get("passages", 636)} مقطعاً من متن المؤلف</span><span class="chip">OCR عربي محلي</span><span class="chip">تحقق خارجي من الأسماء العلمية</span><span class="chip">SQLite · JSON · Parquet · RAG</span></div></div>
<div class="bottom"><div class="stats">{stats_html}</div><div class="url">{SITE_HOST}</div></div>
</body></html>"""
    shot(html, BRAND / "og-image.png", 1200, 630)
    # GitHub recommends 1280x640 for repository social previews: scale and centre-crop the 1200x630 card.
    og = Image.open(BRAND / "og-image.png").convert("RGB")
    w = 1280
    h = round(og.height * w / og.width)
    og = og.resize((w, h), Image.LANCZOS)
    top = max(0, (h - 640) // 2)
    og.crop((0, top, w, top + 640)).save(DOCS_ASSETS / "social-preview.png", "PNG", optimize=True)


def make_banner() -> None:
    c = data()["counts"]
    mark = f'<img src="{_mark_data_uri(320)}" alt="" width="150" height="150" style="display:block;width:150px;height:150px;object-fit:contain">'
    html = f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{font_css()}
body{{width:1280px;height:420px;background:radial-gradient(55% 80% at 90% 10%, #1c6a53, transparent 60%), radial-gradient(40% 60% at 0% 100%, #24412f, transparent 60%), #0c211b;color:#f5efe2;position:relative;overflow:hidden}}
.pat{{position:absolute;inset:0;opacity:.55;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='96' height='96' viewBox='0 0 96 96'%3E%3Cg fill='none' stroke='%23e3bd78' stroke-opacity='.13' stroke-width='1'%3E%3Cpath d='M48 8l9 22 22-9-9 22 22 9-22 9 9 22-22-9-9 22-9-22-22 9 9-22-22-9 22-9-9-22 22 9z'/%3E%3Ccircle cx='48' cy='48' r='10'/%3E%3C/g%3E%3C/svg%3E");mask-image:linear-gradient(270deg,#000,transparent 62%)}}
.wrap{{position:relative;height:100%;display:flex;align-items:center;justify-content:space-between;padding:0 64px}}
.right{{display:flex;align-items:center;gap:30px}} .mark{{width:150px;height:150px}} .mark img{{display:block;width:150px;height:150px;object-fit:contain}}
h1{{font-family:"Amiri";font-weight:700;font-size:86px;line-height:1.05;margin:0}} .eyebrow{{font-size:21px;color:#e3bd78;margin-bottom:8px}}
.en{{font-size:19px;letter-spacing:.15em;color:#b9c9bf;direction:ltr;text-align:right;margin-top:8px}} .sub{{font-size:24px;color:#e9e2d2;margin-top:10px}}
.left{{display:flex;flex-direction:column;gap:10px;min-width:300px}}
.row{{display:flex;align-items:center;justify-content:space-between;gap:16px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.13);border-radius:14px;padding:10px 16px;font-size:19px}}
.row b{{font-size:23px;color:#f0d391;font-weight:600}} .row span{{color:#d7e2da}}
.url{{margin-top:6px;font-size:18px;color:#e3bd78;direction:ltr;text-align:left;letter-spacing:.02em}}
</style></head><body><div class="pat"></div><div class="wrap">
<div class="right"><div class="mark">{mark}</div><div><div class="eyebrow">موسوعة رقمية عربية مفتوحة المصدر · الإصدار v0.3.0</div><h1>موسوعة الطب النبوي</h1><div class="en">PROPHETIC MEDICINE KNOWLEDGE BASE</div><div class="sub">«الطب النبوي» لابن قيم الجوزية · من النسخة المصوّرة إلى قاعدة معرفة قابلة للبحث والتحليل</div></div></div>
<div class="left"><div class="row"><span>عناصر معرفية</span><b>{c.get("entities", 233)}</b></div><div class="row"><span>بطاقات اقتباسية</span><b>{c.get("cards", 230)}</b></div><div class="row"><span>مقاطع من متن المؤلف</span><b>{c.get("passages", 636)}</b></div><div class="row"><span>حديثاً منقولاً بلا أحكام</span><b>{c.get("hadiths", 337)}</b></div><div class="row"><span>صورة حرة الترخيص</span><b>{c.get("images", 219)}</b></div><div class="url">github.com/rn0x/prophetic-medicine-kb</div></div>
</div></body></html>"""
    shot(html, DOCS_ASSETS / "banner.png", 1280, 420)


def icon_svg(name: str, size: int = 28, color: str = "#f0d391") -> str:
    sys.path.insert(0, str(ROOT / "scripts"))
    from site_icons import icon
    return icon(name, size).replace("<svg ", f'<svg style="color:{color}" ', 1)


def make_architecture() -> None:
    c = data()["counts"]
    layers = [
        ("01", "النص الخام (OCR)", "Nuqta-Arabic-OCR 0.8B محلياً · 617 صفحة", "file", ["ص 11–598 عام", "مقدمات وفهرس محلية", "صور مسح محلية"]),
        ("02", "النص المنظّم", f"{c.get('chapters', 18)} فصلاً · {c.get('sections', 284)} قسماً · {c.get('passages', 636)} مقطعاً", "layers", ["متن المؤلف فقط", "حواشي المحقق مفصولة", "بحث مطبّع FTS5"]),
        ("03", "المعرفة المختصرة", f"{c.get('entities', 233)} عنصراً · {c.get('cards', 230)} بطاقة · {c.get('claims', 4383)} جملة", "spark", ["تصنيف حسب القائل", "تحقق أسماء علمية", "مراجعة بشرية مستحسنة"]),
    ]
    lh = "".join(f"""<div class="layer"><div class="ln">{no}</div><div class="li">{icon_svg(ic, 30)}</div><h3>{title}</h3><div class="lm">{metric}</div><ul>{''.join(f'<li>{x}</li>' for x in bullets)}</ul></div>""" for no, title, metric, ic, bullets in layers)
    steps = [("file", "PDF مصوّر", "617 صفحة"), ("search", "OCR محلي", "Nuqta 0.8B"), ("layers", "بنية ومقاطع", "TOC + OCR"),
             ("spark", "استخراج وتصنيف", "rule_based_v1"), ("shield", "تحقق خارجي", "GBIF · iNat · PubChem"), ("database", "قاعدة وتصديرات", "SQLite · JSON · Parquet")]
    sh = "".join(f'<div class="step"><div class="si">{icon_svg(ic, 26, "#0e4a38")}</div><b>{t}</b><small>{s}</small></div>' + ('<div class="arr">←</div>' if i < len(steps) - 1 else "") for i, (ic, t, s) in enumerate(steps))
    html = f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{font_css()}
body{{width:1400px;height:820px;background:#f7f3ea;color:#15251d;padding:46px 56px;position:relative;overflow:hidden}}
.pat{{position:absolute;inset:0;opacity:.6;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='96' height='96' viewBox='0 0 96 96'%3E%3Cg fill='none' stroke='%230e4a38' stroke-opacity='.07' stroke-width='1'%3E%3Cpath d='M48 8l9 22 22-9-9 22 22 9-22 9 9 22-22-9-9 22-9-22-22 9 9-22-22-9 22-9-9-22 22 9z'/%3E%3Ccircle cx='48' cy='48' r='10'/%3E%3C/g%3E%3C/svg%3E");mask-image:linear-gradient(180deg,#000,transparent 60%)}}
.head{{position:relative;display:flex;align-items:center;gap:16px;margin-bottom:22px}} .k{{font-size:20px;color:#9c6f22;font-weight:600}}
h1{{font-family:"Amiri";font-size:58px;font-weight:700;margin:0}} .hs{{font-size:22px;color:#66736b;margin-right:auto}}
.layers{{position:relative;display:grid;grid-template-columns:1fr 1fr 1fr;gap:20px;margin-bottom:24px}}
.layer{{background:#fffdf8;border:1px solid rgba(21,37,29,.12);border-radius:24px;padding:22px 24px;box-shadow:0 14px 34px -20px rgba(20,45,34,.35);position:relative}}
.ln{{position:absolute;top:20px;left:22px;font-size:16px;color:#b9a577;font-weight:600;letter-spacing:.08em}}
.li{{width:52px;height:52px;border-radius:15px;background:rgba(14,74,56,.09);display:grid;place-items:center;margin-bottom:10px}}
.li svg{{color:#0e4a38!important}} h3{{font-family:"Amiri";font-size:34px;margin:0 0 4px}} .lm{{font-size:17px;color:#9c6f22;font-weight:600;margin-bottom:10px}}
ul{{margin:0;padding:0;list-style:none}} li{{font-size:17px;color:#4c5c53;padding:4px 0;position:relative;padding-right:20px}} li:before{{content:"";position:absolute;right:2px;top:13px;width:7px;height:7px;border-radius:50%;background:#d2ac61}}
.pipe{{position:relative;background:#fffdf8;border:1px solid rgba(21,37,29,.12);border-radius:24px;padding:20px 22px;display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:20px;box-shadow:0 14px 34px -20px rgba(20,45,34,.3)}}
.step{{text-align:center;flex:1}} .si{{width:46px;height:46px;border-radius:13px;background:rgba(14,74,56,.09);display:grid;place-items:center;margin:0 auto 6px}} .si svg{{color:#0e4a38!important}}
.step b{{display:block;font-size:18px}} .step small{{display:block;font-size:14px;color:#66736b;margin-top:2px}} .arr{{color:#c79a3f;font-size:26px;font-weight:600}}
.out{{position:relative;display:grid;grid-template-columns:repeat(4,1fr);gap:16px}}
.o{{background:#0e4a38;color:#f5efe2;border-radius:18px;padding:14px 18px;display:flex;align-items:center;gap:12px}} .o b{{display:block;font-size:19px}} .o small{{display:block;font-size:14px;color:#c6d5cb}} .o svg{{color:#e3bd78!important}}
</style></head><body><div class="pat"></div>
<div class="head"><div><div class="k">كيف تعمل الموسوعة؟</div><h1>ثلاث طبقات وبيانات مفتوحة</h1></div><div class="hs">مخطط معماري مبسّط · الإصدار v0.3.0</div></div>
<div class="layers">{lh}</div>
<div class="pipe">{sh}</div>
<div class="out"><div class="o">{icon_svg("database", 26)}<div><b>SQLite + FTS5</b><small>{c.get("tables", 35)} جدولاً · ص 11–598</small></div></div><div class="o">{icon_svg("layers", 26)}<div><b>JSON · JSONL · CSV · Parquet</b><small>تصديرات متطابقة النطاق</small></div></div><div class="o">{icon_svg("network", 26)}<div><b>RAG · مجموعة تدريب</b><small>مستخرجة حتمياً مع الإسناد</small></div></div><div class="o">{icon_svg("image", 26)}<div><b>{c.get("images", 219)} صورة حرة</b><small>CC0 · PD · CC BY · CC BY-SA</small></div></div></div>
</body></html>"""
    shot(html, DOCS_ASSETS / "architecture.png", 1400, 820)


def make_features() -> None:
    c = data()["counts"]
    feats = [
        ("leaf", "استكشاف العناصر", f"{c.get('entities', 233)} عنصراً بصفحات دائمة: صور موثقة الترخيص، بطاقة اقتباسية، مقاطع الكتاب، وعلاقات التلازم."),
        ("spark", "تحقق خارجي من الأسماء العلمية", "98 اسماً لاتينياً/كيميائياً عبر GBIF و iNaturalist و PubChem — مع فصل واضح بين صحة الاسم اللاتيني وتعيين الاسم العربي التاريخي."),
        ("layers", "ثلاث طبقات لا تُخلط", "نص خام (OCR) ← نص منظّم للمؤلف ← معرفة مختصرة استخراجية. حواشي المحقق التحريرية مفصولة ومحلية فقط."),
        ("scroll", "أحاديث بلا اختلاق", f"{c.get('hadiths', 337)} نصاً بين «» بلا تخريج خارجي أو أحكام؛ حقول grade* فارغة عمداً والمراجعة موثقة."),
        ("book-open", "مراجع قرآنية وفصول", f"{c.get('quran', 132)} مرجعاً قرآنياً و{c.get('chapters', 18)} فصلاً و{c.get('passages', 636)} مقطعاً ببحث عربي يطبع الهمزات والتشكيل."),
        ("network", "جاهز للذكاء الاصطناعي", "قاعدة SQLite مع FTS5، وتصديرات JSON/CSV/Parquet، ومجموعة RAG ومجموعة تدريب مستخرجة حتمياً مع الإسناد."),
    ]
    fh = "".join(f"""<div class="f"><div class="fi">{icon_svg(ic, 30)}</div><h3>{t}</h3><p>{p}</p></div>""" for ic, t, p in feats)
    html = f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{font_css()}
body{{width:1400px;height:820px;background:#f7f3ea;color:#15251d;padding:46px 56px;position:relative;overflow:hidden}}
.pat{{position:absolute;inset:0;opacity:.55;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='96' height='96' viewBox='0 0 96 96'%3E%3Cg fill='none' stroke='%230e4a38' stroke-opacity='.07' stroke-width='1'%3E%3Cpath d='M48 8l9 22 22-9-9 22 22 9-22 9 9 22-22-9-9 22-9-22-22 9 9-22-22-9 22-9-9-22 22 9z'/%3E%3Ccircle cx='48' cy='48' r='10'/%3E%3C/g%3E%3C/svg%3E");mask-image:linear-gradient(180deg,#000,transparent 55%)}}
.k{{position:relative;font-size:20px;color:#9c6f22;font-weight:600}} h1{{position:relative;font-family:"Amiri";font-size:58px;margin:2px 0 22px}}
.grid{{position:relative;display:grid;grid-template-columns:repeat(3,1fr);gap:20px}}
.f{{background:#fffdf8;border:1px solid rgba(21,37,29,.12);border-radius:24px;padding:22px 24px;box-shadow:0 14px 34px -22px rgba(20,45,34,.32);min-height:218px}}
.fi{{width:52px;height:52px;border-radius:15px;background:rgba(14,74,56,.09);display:grid;place-items:center;margin-bottom:10px}} .fi svg{{color:#0e4a38!important}}
h3{{font-family:"Amiri";font-size:31px;margin:0 0 6px}} p{{margin:0;font-size:17px;line-height:1.85;color:#4c5c53}}
.bar{{position:relative;margin-top:22px;background:#0e4a38;color:#f5efe2;border-radius:18px;padding:14px 22px;display:flex;justify-content:space-between;align-items:center;font-size:18px}}
.bar b{{color:#f0d391;font-weight:600}} .bar span{{color:#d7e2da}}
</style></head><body><div class="pat"></div><div class="k">ماذا يقدّم المشروع؟</div><h1>موسوعة الطب النبوي الرقمية</h1>
<div class="grid">{fh}</div>
<div class="bar"><span><b>MIT</b> للكود · <b>CC BY 4.0</b> للبيانات المنظمة · <b>الملك العام</b> للنص التراثي · الصور بحسب كل ملف</span><span>{SITE_HOST}</span></div>
</body></html>"""
    shot(html, DOCS_ASSETS / "features.png", 1400, 820)


def make_verification() -> None:
    cov = {}
    covp = ROOT / "data" / "review" / "coverage.json"
    if covp.exists():
        cov = json.loads(covp.read_text(encoding="utf-8"))
    rep = {}
    repp = ROOT / "data" / "review" / "validation_report.json"
    if repp.exists():
        rep = json.loads(repp.read_text(encoding="utf-8"))
    tv = cov.get("taxonomy_verification", {})
    kh = cov.get("takhrij_hints_local", {})
    aud = {}
    audp = ROOT / "data" / "review" / "ocr_review_text_audit.json"
    if audp.exists():
        aud = json.loads(audp.read_text(encoding="utf-8")).get("by_classification", {})
    cards = [
        ("spark", "تحقق من الأسماء العلمية", f"{tv.get('verified_or_resolved', 98)} / {tv.get('verification_rows', 98)}", "GBIF + iNaturalist + PubChem · مع فصل التعيين التاريخي"),
        ("check", "فحوص القبول الآلية", f"{rep.get('checks_passed', 27)} / {rep.get('checks_total', 27)}", "نطاق عام، مصادر، تراخيص، فصل الحواشي، صحة البيانات"),
        ("search", "مراجعة OCR ومعالجته", "3 صفحات", "أُعيد OCR لـ 282 و333 و540 بمعالجة مسبقة · قُبلت 238 و406 كـ«لا نص»"),
        ("shield", "فصل حواشي المحقق", "382 صفحة", f"{kh.get('hints_total', 620)} تلميحاً محلياً غير منشور · 0 في التصدير العام"),
    ]
    ch = "".join(f"""<div class="c"><div class="ci">{icon_svg(ic, 30)}</div><div class="ct">{t}</div><div class="cv">{v}</div><div class="cd">{d}</div></div>""" for ic, t, v, d in cards)
    html = f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{font_css()}
body{{width:1400px;height:600px;background:#0c211b;color:#f5efe2;padding:46px 56px;position:relative;overflow:hidden}}
.pat{{position:absolute;inset:0;opacity:.5;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='96' height='96' viewBox='0 0 96 96'%3E%3Cg fill='none' stroke='%23e3bd78' stroke-opacity='.12' stroke-width='1'%3E%3Cpath d='M48 8l9 22 22-9-9 22 22 9-22 9 9 22-22-9-9 22-9-22-22 9 9-22-22-9 22-9-9-22 22 9z'/%3E%3Ccircle cx='48' cy='48' r='10'/%3E%3C/g%3E%3C/svg%3E");mask-image:linear-gradient(180deg,#000,transparent 70%)}}
.k{{position:relative;font-size:20px;color:#e3bd78;font-weight:600}} h1{{position:relative;font-family:"Amiri";font-size:56px;margin:2px 0 24px}}
.grid{{position:relative;display:grid;grid-template-columns:repeat(4,1fr);gap:18px}}
.c{{background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.13);border-radius:22px;padding:22px 22px;min-height:250px}}
.ci{{width:52px;height:52px;border-radius:15px;background:rgba(227,189,120,.13);display:grid;place-items:center;margin-bottom:12px}} .ci svg{{color:#f0d391!important}}
.ct{{font-size:19px;color:#d7e2da;margin-bottom:4px}} .cv{{font-family:"Amiri";font-size:44px;font-weight:700;color:#f0d391;line-height:1.2;margin-bottom:8px}} .cd{{font-size:15px;line-height:1.8;color:#b9c9bf}}
.foot{{position:relative;margin-top:20px;font-size:15px;color:#9fb3a7}} .foot b{{color:#e3bd78;font-weight:600}}
</style></head><body><div class="pat"></div><div class="k">شفافية ومراجعة</div><h1>ما تحققنا منه وما بقي حدوداً معلنة</h1>
<div class="grid">{ch}</div>
<div class="foot"><b>مراجعة آلية مساعدة</b> (OpenCode agent · 2026-12-24) — ليست بديلاً عن قراءة بشرية خبيرة. لا تخريج خارجي متحقق لأي حديث، ولا أحكام منشورة، و<span style="color:#f0d391">حالة الدليل الحديث not_reviewed للجميع</span>.</div>
</body></html>"""
    shot(html, DOCS_ASSETS / "verification.png", 1400, 600)


def make_badges() -> None:
    BADGES.mkdir(parents=True, exist_ok=True)
    c = data()["counts"]
    rep = {}
    repp = ROOT / "data" / "review" / "validation_report.json"
    if repp.exists():
        rep = json.loads(repp.read_text(encoding="utf-8"))
    badges = [
        ("version", "version", "v0.3.0", "#0e4a38"),
        ("license-code", "code license", "MIT", "#25627f"),
        ("license-data", "data license", "CC BY 4.0", "#9c6f22"),
        ("validation", "validation", f"{rep.get('checks_passed', 26)}/{rep.get('checks_total', 26)} passed", "#1c7a52"),
        ("pages", "public pages", f"588 · {c.get('passages', 636)} passages", "#334155"),
        ("ocr", "OCR", "Nuqta 0.8B · local", "#5f4693"),
        ("database", "SQLite", f"FTS5 · {c.get('tables', 35)} tables", "#0f766e"),
        ("images", "images", f"{c.get('images', 219)} CC · 240 total", "#8c2f39"),
        ("site", "site", "static · no CDN", "#475569"),
        ("python", "python", "3.10+", "#b45309"),
    ]
    for key, label, value, color in badges:
        lw = max(56, 13 + len(label) * 7.2 + 12)
        vw = max(64, 15 + len(value) * 7.4 + 14)
        w = lw + vw
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="22" role="img" aria-label="{label}: {value}">
  <linearGradient id="g" x2="0" y2="100%"><stop offset="0" stop-color="#ffffff" stop-opacity=".14"/><stop offset="1" stop-color="#000000" stop-opacity=".12"/></linearGradient>
  <clipPath id="r"><rect width="{w:.0f}" height="22" rx="4" fill="#fff"/></clipPath>
  <g clip-path="url(#r)"><rect width="{lw:.0f}" height="22" fill="#4b5563"/><rect x="{lw:.0f}" width="{vw:.0f}" height="22" fill="{color}"/><rect width="{w:.0f}" height="22" fill="url(#g)"/></g>
  <g fill="#fff" text-anchor="middle" font-family="Verdana,DejaVu Sans,Geneva,sans-serif" font-size="11">
    <text x="{lw/2:.1f}" y="15" fill-opacity=".92">{label}</text>
    <text x="{lw + vw/2:.1f}" y="15" font-weight="700">{value}</text>
  </g>
</svg>'''
        (BADGES / f"{key}.svg").write_text(svg, encoding="utf-8")
    print("wrote", len(badges), "badges")


def export_icons() -> None:
    """Standalone SVG icons (professional line set, no emoji) used inline in README headings."""
    from site_icons import _PATHS
    out = DOCS_ASSETS / "icons"
    out.mkdir(parents=True, exist_ok=True)
    for name, body in _PATHS.items():
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" fill="none" '
               'stroke="#0e4a38" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' + body + "</svg>\n")
        (out / f"{name}.svg").write_text(svg, encoding="utf-8")
    print("wrote", len(_PATHS), "icons to docs/assets/icons")


def main() -> int:
    TMP.mkdir(parents=True, exist_ok=True)
    DOCS_ASSETS.mkdir(parents=True, exist_ok=True)
    make_icons()
    make_lockups()
    make_og()
    make_banner()
    make_architecture()
    make_features()
    make_verification()
    make_badges()
    export_icons()
    print("brand assets done at", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
