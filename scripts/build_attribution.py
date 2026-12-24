#!/usr/bin/env python3
"""Generate ATTRIBUTION.md from data/images/manifest.json and config/sources/sources.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pmkb import config  # noqa: E402


def main() -> int:
    manifest = json.loads((ROOT / "data/images/manifest.json").read_text(encoding="utf-8"))
    imgs = [x for x in manifest.get("images", []) if x.get("publication_status") == "publishable"]
    local = [x for x in manifest.get("images", []) if x.get("publication_status") != "publishable"]
    sources = config.load_sources().get("sources", [])
    lines = ["# Attribution — النسب والتراخيص", "",
             "هذا الملف يُولَّد آلياً بواسطة `scripts/build_attribution.py`. لا تحرّره يدوياً.", "",
             "## 1. صور خارجية قابلة للنشر (Openverse / Wikimedia Commons بتراخيص حرة)", "",
             "كل صورة توضيحية مرشحة لعنصر في الكتاب؛ الهوية النباتية لم تُعتمد تصنيفياً من مختص. أبقِ النسبة والترخيص مع أي إعادة استخدام.", "",
             "| العنصر | الملف | المؤلف | الترخيص | المصدر (صفحة الملف) |", "|---|---|---|---|---|"]
    for im in sorted(imgs, key=lambda x: x.get("entity_id") or ""):
        lines.append(f"| {im.get('entity_id')} | `{im.get('file_path')}` | {im.get('author') or '—'} | {im.get('license')} ({im.get('license_url') or ''}) | {im.get('source_page_url') or '—'} |")
    lines += ["", "## 2. صور الطبعة (محلية — غير منشورة)", "",
              f"عدد الصور/القطع المحلية: **{len(local)}** (صور فوتوغرافية لصفحات الطبعة ومرشحات زخرفية). حقوقها غير محسومة، لذلك `publication_status != publishable` ومستبعدة من `data/exports/public/` وGit.", ""]
    lines += ["## 3. أدوات ومصادر خارجية مستخدمة", "", "| المعرّف | المصدر | الترخيص | الرابط |", "|---|---|---|---|"]
    for s in sources:
        lines.append(f"| {s['id']} | {s.get('title')} | {s.get('license')} | {s.get('url')} |")
    lines += ["", "## 4. نص الكتاب", "",
              "«الطب النبوي» لابن قيم الجوزية (ت 751هـ) في الملك العام. النسخة المصورة المستخدمة طبعة حديثة حقوق مقدمتها وحواشيها وصورها غير محسومة (راجع `LICENSE-DATA` و`data/release_policy.json`).", ""]
    (ROOT / "ATTRIBUTION.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"ATTRIBUTION.md written: {len(imgs)} publishable images, {len(local)} local images")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
