"""Project configuration and path helpers for the Prophetic Medicine Knowledge Base."""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

VERSION = "0.2.0"
PROJECT_NAME = "Prophetic-Medicine-Knowledge-Base"


def project_root() -> Path:
    env = os.environ.get("PMKB_ROOT")
    if env:
        return Path(env).resolve()
    return Path(__file__).resolve().parents[2]


ROOT = project_root()


def path(*parts: str) -> Path:
    return ROOT.joinpath(*parts)


@lru_cache(maxsize=None)
def _load(rel: str) -> dict[str, Any]:
    p = ROOT / rel
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def load_book() -> dict[str, Any]:
    return _load("config/book.json")


def load_pipeline() -> dict[str, Any]:
    return _load("config/pipeline/pipeline.json")


def load_taxonomy() -> dict[str, Any]:
    return _load("config/taxonomy/taxonomy.json")


def load_lexicon() -> dict[str, Any]:
    return _load("config/taxonomy/lexicon.json")


def load_sources() -> dict[str, Any]:
    p = ROOT / "config" / "sources" / "sources.json"
    if p.exists():
        return _load("config/sources/sources.json")
    return {"sources": []}


def resolve_book_pdf(book: dict[str, Any] | None = None) -> Path:
    """Resolve the input PDF path from config/book.json.

    Priority: env PMKB_PDF > configured relative path > data/input discovery.
    """
    book = book or load_book()["book"]
    env = os.environ.get("PMKB_PDF")
    if env:
        return Path(env).resolve()
    rel = book.get("source_pdf", {}).get("path")
    if rel:
        p = (ROOT / "config" / rel).resolve()
        if p.exists():
            return p
    # fallback: look in data/input and parent folder for matching names
    candidates: list[Path] = []
    for folder in (ROOT / "data" / "input", ROOT.parent):
        if folder.exists():
            candidates += sorted(folder.glob("*.pdf"))
    exact = [c for c in candidates if book["title_ar"] in c.name and "مصور" in c.name]
    if exact:
        return exact[0]
    any_title = [c for c in candidates if book["title_ar"] in c.name]
    if any_title:
        return any_title[0]
    raise FileNotFoundError(
        "لم يُعثر على ملف PDF للكتاب. ضع الملف في data/input/ أو عدّل config/book.json "
        "أو عيّن المتغير PMKB_PDF."
    )


def rel_to_root(p: Path | str) -> str:
    try:
        return str(Path(p).resolve().relative_to(ROOT)).replace("\\", "/")
    except Exception:
        return str(p)


def ensure_dirs() -> None:
    for rel in (
        "data/raw/ocr", "data/processed", "data/knowledge", "data/database", "data/exports",
        "data/images/book", "data/images/external", "data/images/review", "data/embeddings",
        "data/review", "data/input",
    ):
        (ROOT / rel).mkdir(parents=True, exist_ok=True)
