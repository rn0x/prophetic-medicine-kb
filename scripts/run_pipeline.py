#!/usr/bin/env python3
"""Run the full post-OCR pipeline (same as `python -m pmkb run-all`)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pmkb.pipeline import run_all  # noqa: E402

if __name__ == "__main__":
    out = run_all(skip_images="--skip-images" in sys.argv)
    print(json.dumps(out, ensure_ascii=False, indent=1))
