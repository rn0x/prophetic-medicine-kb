"""Full post-OCR pipeline runner (each stage remains individually runnable via CLI)."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

from . import config


def run_all(skip_images: bool = False) -> dict[str, Any]:
    from .db import build_database
    from .export import export_all
    from .extract import run_extraction
    from .images import run_image_analysis
    from .knowledge import build_cards
    from .quality import assess_all
    from .rag import build_rag
    from .structure import build_structure
    from .training import build_training_set
    from .validate import run_validation

    timings: dict[str, float] = {}
    results: dict[str, Any] = {}

    def step(name: str, fn):
        t0 = time.time()
        out = fn()
        timings[name] = round(time.time() - t0, 2)
        results[name] = out if isinstance(out, (dict, list)) else {"ok": True}
        print(f"[pipeline] {name} done in {timings[name]}s", flush=True)
        return out

    step("quality_assess", assess_all)
    step("structure", build_structure)
    step("extract", run_extraction)
    step("knowledge", build_cards)
    if not skip_images:
        try:
            step("images", lambda: run_image_analysis(max_candidates=60))
        except Exception as e:  # noqa: BLE001
            results["images_error"] = str(e)
    step("build_db", build_database)
    step("export_all", lambda: export_all(public_only=False))
    step("export_public", lambda: export_all(public_only=True))
    step("rag", build_rag)
    step("training", build_training_set)
    report = step("validate", lambda: run_validation(strict=False))
    out = {"finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "timings_s": timings,
           "validation_ok": bool(report.get("ok")), "validation_summary": report.get("summary", {})}
    config.path("data", "review", "pipeline_run.json").write_text(__import__("json").dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out
