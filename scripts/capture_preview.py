#!/usr/bin/env python3
"""Capture the README/social preview screenshot of the built static site (light theme)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def main() -> int:
    from playwright.sync_api import sync_playwright
    from build_brand import find_chrome

    out = ROOT / "docs" / "assets" / "site-preview.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    base = (ROOT / "site" / "index.html").resolve().as_uri() + "?theme=light"
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=find_chrome(), headless=True, args=["--disable-gpu"])
        ctx = browser.new_context(viewport={"width": 1440, "height": 1000}, locale="ar-SA", color_scheme="light", device_scale_factor=1)
        page = ctx.new_page()
        page.goto(base, wait_until="load")
        page.wait_for_timeout(600)
        try:
            page.evaluate("document.fonts.ready")
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(300)
        page.screenshot(path=str(out), full_page=False)
        browser.close()
    print("wrote", out.relative_to(ROOT), out.stat().st_size // 1024, "KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
