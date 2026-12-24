#!/usr/bin/env python3
"""Generate ATTRIBUTION.md from data/images/manifest.json and config/sources/sources.json."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pmkb import config  # noqa: E402


def main() -> int:
    manifest = json.loads((ROOT / "data/images/manifest.json").read_text(encoding="utf-8"))
    imgs = [x for x in manifest.get("images", []) if x.get("publication_status") == "publishable"]
    local = [x for x in manifest.get("images", []) if x.get("publication_status") != "publishable"]
    sources = config.load_sources().get("sources", [])
    by_src = Counter(x.get("source_type") for x in imgs)
    by_lic = Counter(x.get("license") for x in imgs)
    lines = ["# Attribution — النسب والتراخيص", "",
             "هذا الملف يُولَّد آلياً بواسطة `scripts/build_attribution.py`. لا تحرّره يدوياً.", "",
             "## 1. صور توضيحية خارجية قابلة للنشر (تراخيص حرة فقط)", "",
             f"**الإجمالي: {len(imgs)} صورة** (ويكيميديا كومنز: {by_src.get('wikimedia_commons', 0)} · iNaturalist: {by_src.get('inaturalist', 0)} · Openverse: {by_src.get('openverse', 0)}). "
             "كل صورة توضيحية مرشحة لعنصر في الكتاب، وليست صورة من الطبعة ولا تحققاً تصنيفياً للهوية. "
             "التراخيص المقبولة فقط: CC0 / Public Domain / CC BY / CC BY-SA؛ رُفضت NC وND وGFDL-only وملفات الويكي المحلية.",
             "",
             "توزيع التراخيص: " + " · ".join(f"{k}: {v}" for k, v in by_lic.most_common()),
             "",
             "| العنصر | الملف | المؤلف | الترخيص | المصدر (صفحة الملف) |",
             "|---|---|---|---|---|"]
    for im in sorted(imgs, key=lambda x: x.get("entity_id") or ""):
        author = (im.get("author") or "—").replace("|", "/")[:120]
        lic = f"{im.get('license') or '—'} ({im.get('license_url') or '—'})".replace("|", "/")
        lines.append(f"| {im.get('entity_id')} | `{im.get('file_path')}` | {author} | {lic} | {im.get('source_page_url') or '—'} |")
    try:
        pub_imgs = int(json.loads((ROOT / "data/exports/public/manifest.json").read_text(encoding="utf-8"))
                       ["table_counts"]["images"])
    except Exception:  # noqa: BLE001
        pub_imgs = sum(1 for x in imgs if x.get("entity_id"))
    extra_imgs = max(0, len(imgs) - pub_imgs)
    lines += ["", f"> صفحة العرض `site/` تستخدم نسخاً مصغّرة (≤760px) من {pub_imgs} صورة مرتبطة بعناصر التصدير العام، مع نسبة المؤلف والترخيص ورابط المصدر داخل صفحة كل عنصر وجدول `site/attribution/index.html`. الصور الـ{extra_imgs} الإضافية (لعُنصر معجمي بلا إشارة نصية مطابقة أو غير مدرج في النطاق العام) تبقى ضمن الأرشيف الكامل `pmkb-public-images.zip` وهذا الملف.",
              "> ترخيص البيانات المنظمة بإعداد المشروع: CC BY 4.0؛ النص التراثي: الملك العام؛ الصور: بحسب كل ملف كما في الجدول أعلاه.",
              "", "## 2. صور الطبعة (محلية — غير منشورة)", "",
              f"عدد الصور/القطع المحلية: **{len(local)}** (صورة فوتوغرافية كاملة لصفحة الطبعة ص 40 + مرشحات قصّ زخرفية). "
              "حقوقها غير محسومة، لذلك `publication_status != publishable` ومستبعدة من `data/exports/public/` وGit.", ""]
    lines += ["## 3. خطوط صفحة العرض (SIL OFL 1.1)", "",
              "| الخط | المؤلف | الترخيص | المصدر |", "|---|---|---|---|",
              "| Amiri (Regular/Bold) | Khaled Hosny / Amiri Project Authors | SIL OFL 1.1 | https://github.com/aliftype/amiri |",
              "| IBM Plex Sans Arabic (Regular/SemiBold) | IBM Corp. | SIL OFL 1.1 | https://github.com/IBM/plex |",
              "| Noto Naskh Arabic (subset: honorific ligatures U+FD40–FD45, U+FDFF) | The Noto Project Authors | SIL OFL 1.1 | https://github.com/notofonts/arabic |", "",
              "التفاصيل في `site/assets/fonts/LICENSE-NOTICE.md`؛ الخطوط ليست جزءاً من البيانات.", ""]
    lines += ["## 4. أدوات ومصادر خارجية مستخدمة", "", "| المعرّف | المصدر | الترخيص | الرابط |", "|---|---|---|---|"]
    for s in sources:
        lines.append(f"| {s['id']} | {s.get('title')} | {s.get('license')} | {s.get('url')} |")
    lines += ["", "## 5. نص الكتاب", "",
              "«الطب النبوي» لابن قيم الجوزية (ت 751هـ) في الملك العام. النسخة المصورة المستخدمة طبعة حديثة حقوق مقدمتها وحواشيها وصورها غير محسومة (راجع `LICENSE-DATA` و`data/release_policy.json` و`THIRD_PARTY_NOTICES.md`).", ""]
    (ROOT / "ATTRIBUTION.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"ATTRIBUTION.md written: {len(imgs)} publishable images, {len(local)} local images, {len(sources)} sources")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
