"""Stage 6-7: document structure (chapters/sections from embedded TOC + heading checks)
and passage segmentation.

Layers preserved:
  raw    : data/raw/ocr/pNNNN.json (untouched engine output, light control-char cleanup)
  clean  : passage text in data/processed/passages.jsonl (blank-line paragraphs, page headers
           stripped conservatively); the page-level clean text stays in data/processed/pages_text.json
  search : normalized `text_search` field used for indexing only
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import config
from .normalize import (
    normalize_arabic_search, normalize_digits, strip_tashkeel, word_tokens,
)

PURE_NUMBER_RE = re.compile(r"^[\d٠-٩۰-۹\s\-–—]+$")
FOOTNOTE_RE = re.compile(r"^[\(\[]?\d{1,3}[\)\]]?[\.\-]?\s*")

# ---- edition-footnote separation (layer 2) ------------------------------------------------
# Printed footnotes of the modern edition are editorial matter (takhrij, gradings, glosses,
# cross-references). The OCR text blob ends each page with its footnote block — lightly or
# not at all vocalised, unlike the heavily vocalised matn. The block starts at the first
# small "(n)" marker whose tail is unvocalised and/or starts with a note-style word.
TASHKEEL_MARKS_RE = re.compile(r"[\u064B-\u0652\u0670]")
FOOTNOTE_MARKER_RE = re.compile(r"\(\s*([0-9٠-٩]{1,2})\s*\)")
NOTE_START_RE = re.compile(
    r"^\s*(?:صحيح|ضعيف|حسن|موضوع|منكر|متروك|شاذ|باطل|أخرجه|أخرج|رواه|روى|ذكره|انظر|عزاه|عزا|"
    r"أورده|أشار|ولم أقف|لم أقف|الحديث|حديث|في «|نحوه|مثله|أصله|تقدم|كذا|أيضاً|أيضا|قال|"
    r"قوله|لفظه|معناه|المراد|الظاهر|هو|هي|توفي|طبيب|نبات|البيت|القلبة|الفالج|السلعة|الطلسم|"
    r"الجمار|المقشر|الجام|=)"
)
NOTE_FALLBACK_SIGNAL_RE = re.compile(r"أخرجه|أخرج|انظر|رواه|الحديث|حديث|صحيح|ضعيف|توفي|«|\(\s*[0-9٠-٩]")
SENTENCE_BOUNDARY_RE = re.compile(r"[.!؟?؛]\s+")
RUNNING_HEADER_RE = re.compile(r"^\s*الطب\s+النبوي(?:\s+[0-9٠-٩]{1,3})?\s*")
PAGE_NUMBER_TAIL_RE = re.compile(r"\s+([0-9٠-٩]{1,4})\s*$")


def _tashkeel_density(s: str) -> float:
    return len(TASHKEEL_MARKS_RE.findall(s)) / max(1, len(s))


def split_edition_footnotes(text: str) -> tuple[str, str, str]:
    """Split a page's OCR text into (matn_body, edition_footnotes, method)."""
    t = (text or "").strip()
    if len(t) < 120:
        return t, "", "none"
    for m in FOOTNOTE_MARKER_RE.finditer(t):
        if m.start() < 0.22 * len(t):
            continue
        tail = t[m.start():]
        after = tail[m.end() - m.start():]
        if len(tail) < 18:
            continue
        dshort, d1, dall = _tashkeel_density(tail[:80]), _tashkeel_density(tail[:180]), _tashkeel_density(tail)
        starts_note = bool(NOTE_START_RE.match(after[:60]))
        # Note blocks may embed a vocalised hadith/Quran quotation later; judge the opening only then.
        if (d1 < 0.075 and dall < 0.075) or (starts_note and dshort < 0.09 and d1 < 0.22):
            return t[:m.start()].rstrip(), tail.strip(), "marker"
    # Fallback for unmarked notes (e.g. p. 550): first sentence boundary in the second half
    # where the vocalised body gives way to an unvocalised, citation-like tail.
    for m in SENTENCE_BOUNDARY_RE.finditer(t):
        if m.start() < 0.35 * len(t):
            continue
        prev, tail = t[max(0, m.start() - 180):m.start()], t[m.end():]
        if (len(tail) >= 50 and _tashkeel_density(tail) < 0.035
                and _tashkeel_density(prev) > 0.12
                and NOTE_FALLBACK_SIGNAL_RE.search(tail[:160])):
            return t[:m.start()].rstrip(), tail.strip(), "fallback"
    return t, "", "none"


def _strip_running_elements(text: str, page_number: int) -> str:
    """Drop the running header ('الطب النبوي') and the trailing page number token."""
    t = RUNNING_HEADER_RE.sub("", (text or "").strip(), count=1).strip()
    m = PAGE_NUMBER_TAIL_RE.search(t)
    if m:
        from .normalize import normalize_digits
        try:
            n = int(normalize_digits(m.group(1)))
            if abs(n - page_number) <= 3:
                t = t[:m.start()].rstrip()
        except ValueError:
            pass
    return t


def _load_reviewed_no_text() -> dict[int, dict[str, Any]]:
    """Pages reviewed and accepted as 'no reliable text' (empty/faded/ghost scans)."""
    p = config.path("data", "review", "ocr_reviewed.json")
    if not p.exists():
        return {}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    accepted = {"accepted_no_text", "rejected_hallucination"}
    return {int(it["page"]): it for it in d.get("items", []) if it.get("decision") in accepted}


def _load_text_corrections() -> dict[int, list[dict[str, Any]]]:
    """Documented layer-2 corrections (reviewed OCR fixes); raw OCR stays untouched."""
    p = config.path("data", "review", "text_corrections.json")
    if not p.exists():
        return {}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    out: dict[int, list[dict[str, Any]]] = {}
    for c in d.get("corrections", []):
        out.setdefault(int(c["page"]), []).append(c)
    return out


def _apply_text_corrections(text: str, corrections: list[dict[str, Any]]) -> str:
    for c in corrections:
        kind = c.get("type")
        if kind == "replace_before":
            idx = text.find(c["marker"])
            if idx >= 0:
                text = c["replacement"] + text[idx:]
        elif kind == "replace_exact":
            text = text.replace(c["old"], c["new"])
    return text


def _load_pages_raw(total: int) -> dict[int, dict[str, Any]]:
    pages: dict[int, dict[str, Any]] = {}
    for p in range(1, total + 1):
        f = config.path("data", "raw", "ocr", f"p{p:04d}.json")
        if f.exists():
            pages[p] = json.loads(f.read_text(encoding="utf-8"))
    return pages


def _clean_page_for_structure(raw_text: str) -> str:
    """Conservative page-level cleanup: drop standalone page-number lines only."""
    lines = []
    for ln in (raw_text or "").split("\n"):
        s = ln.strip()
        if not s:
            lines.append("")
            continue
        if PURE_NUMBER_RE.match(s) and len(normalize_digits(s).strip()) <= 4:
            continue
        lines.append(s)
    # collapse blank lines
    out: list[str] = []
    prev_blank = False
    for ln in lines:
        blank = ln == ""
        if blank and prev_blank:
            continue
        out.append(ln)
        prev_blank = blank
    return "\n".join(out).strip()


def _detect_printed_page(raw_text: str) -> int | None:
    lines = [l.strip() for l in (raw_text or "").split("\n") if l.strip()]
    for ln in lines[:2] + lines[-3:]:
        s = normalize_digits(ln).strip(" .-–—()[]")
        if re.fullmatch(r"\d{1,4}", s):
            n = int(s)
            if 1 <= n <= 2000:
                return n
    return None


def build_tree(toc: list[dict[str, Any]], total_pages: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split embedded TOC into chapters (level<=2) and sections (level>=3)."""
    chapters: list[dict[str, Any]] = []
    sections: list[dict[str, Any]] = []
    stack: list[dict[str, Any]] = []  # open TOC nodes with their target list/id
    chapter_stack: list[dict[str, Any]] = []
    last_chapter: dict[str, Any] | None = None

    # compute page_end for every node: next node with a strictly larger start page
    def compute_ends(nodes: list[dict[str, Any]], key: str) -> None:
        for i, n in enumerate(nodes):
            end = total_pages
            for m in nodes[i + 1:]:
                if m["page_start"] > n["page_start"]:
                    end = m["page_start"] - 1
                    break
            n["page_end"] = max(n["page_start"], min(end, total_pages))

    ch_n = sec_n = 0
    for idx, t in enumerate(toc):
        lvl, title, page = t["level"], (t["title"] or "").strip(), int(t["page_number"])
        if not title:
            continue
        node = {"level": lvl, "title": title, "page_start": page, "toc_index": idx}
        if lvl <= 2:
            # close sections/chapter stack
            stack.clear()
            ch_n += 1
            ch = {
                "chapter_id": f"ch-{ch_n:03d}", "chapter_number": ch_n, "level": lvl, "title": title,
                "title_search": normalize_arabic_search(title), "page_start": page, "page_end": total_pages,
                "parent_chapter_id": None, "toc_index": idx,
            }
            if lvl == 1:
                chapter_stack = [ch]
            else:
                while chapter_stack and chapter_stack[-1]["level"] >= lvl:
                    chapter_stack.pop()
                if chapter_stack:
                    ch["parent_chapter_id"] = chapter_stack[-1]["chapter_id"]
                chapter_stack.append(ch)
            chapters.append(ch)
            last_chapter = ch
            continue
        sec_n += 1
        sec = {
            "section_id": f"sec-{sec_n:03d}", "section_number": sec_n, "level": lvl, "title": title,
            "title_search": normalize_arabic_search(title), "page_start": page, "page_end": total_pages,
            "chapter_id": last_chapter["chapter_id"] if last_chapter else None,
            "parent_section_id": None, "toc_index": idx,
        }
        while stack and stack[-1]["level"] >= lvl:
            stack.pop()
        if stack:
            sec["parent_section_id"] = stack[-1]["section_id"]
        stack.append(sec)
        sections.append(sec)
    compute_ends(chapters, "chapter_id")
    compute_ends(sections, "section_id")
    # don't let a chapter's page_end extend beyond its parent chapter? keep as is (useful for ranges)
    return chapters, sections


def verify_headings(chapters: list[dict[str, Any]], sections: list[dict[str, Any]],
                    page_clean: dict[int, str], min_score: float) -> None:
    from difflib import SequenceMatcher

    def score(title: str, page: int) -> float:
        txt = page_clean.get(page, "")
        if not txt:
            return 0.0
        norm_page = normalize_arabic_search(txt)
        toks = [normalize_arabic_search(w) for w in word_tokens(title)]
        toks = [w for w in toks if len(w) >= 2]
        if not toks:
            return 0.0
        hits = sum(1 for w in toks if re.search(r"(?<!\w)" + re.escape(w), norm_page))
        frac = hits / len(toks)
        # fuzzy fallback on the whole title against the first 400 normalized chars
        sim = SequenceMatcher(None, normalize_arabic_search(title), norm_page[: max(60, len(title) * 2)]).ratio()
        return round(max(frac, sim * 0.8), 3)

    for nodes in (chapters, sections):
        for n in nodes:
            s = score(n["title"], n["page_start"])
            n["heading_match_score"] = s
            n["heading_verified"] = bool(s >= min_score)


def assign_page_context(chapters: list[dict[str, Any]], sections: list[dict[str, Any]],
                        total_pages: int) -> dict[int, dict[str, Any]]:
    """For each page, pick active chapter/section using TOC order (nodes sorted by toc_index)."""
    nodes = [("chapter", c) for c in chapters] + [("section", s) for s in sections]
    nodes.sort(key=lambda x: x[1]["toc_index"])
    ctx: dict[int, dict[str, Any]] = {}
    active_ch = chapters[0]["chapter_id"] if chapters else None
    active_sec: str | None = None
    i = 0
    for p in range(1, total_pages + 1):
        while i < len(nodes) and nodes[i][1]["page_start"] <= p:
            kind, n = nodes[i]
            if kind == "chapter":
                active_ch = n["chapter_id"]
                active_sec = None
            else:
                active_sec = n["section_id"]
            i += 1
        ctx[p] = {"chapter_id": active_ch, "section_id": active_sec}
    return ctx


def segment_page_text(text: str, min_chars: int, max_chars: int) -> list[dict[str, Any]]:
    """Split cleaned page text into paragraphs and group them into passages."""
    paragraphs: list[str] = []
    cur: list[str] = []
    for ln in text.split("\n"):
        if ln.strip() == "":
            if cur:
                paragraphs.append(" ".join(x.strip() for x in cur).strip())
                cur = []
        else:
            cur.append(ln)
    if cur:
        paragraphs.append(" ".join(x.strip() for x in cur).strip())
    paragraphs = [p for p in paragraphs if p and len(p) >= 2]
    if not paragraphs:
        return []
    # split overly long paragraphs on sentence boundaries
    chunks: list[str] = []
    for para in paragraphs:
        if len(para) <= max_chars:
            chunks.append(para)
            continue
        sents = re.split(r"(?<=[.!؟?؛])\s+", para)
        buf = ""
        for s in sents:
            if len(buf) + len(s) + 1 > max_chars and buf:
                chunks.append(buf.strip())
                buf = s
            else:
                buf = (buf + " " + s).strip()
        if buf.strip():
            chunks.append(buf.strip())
    passages: list[dict[str, Any]] = []
    cur_parts: list[str] = []
    cur_len = 0
    start_idx = 0
    for idx, ch in enumerate(chunks):
        if cur_parts and cur_len + len(ch) > max_chars:
            passages.append({"text": "\n".join(cur_parts), "paragraph_start": start_idx, "paragraph_end": idx - 1})
            cur_parts, cur_len, start_idx = [], 0, idx
        cur_parts.append(ch)
        cur_len += len(ch) + 1
        if cur_len >= min_chars and cur_len >= max_chars * 0.45:
            passages.append({"text": "\n".join(cur_parts), "paragraph_start": start_idx, "paragraph_end": idx})
            cur_parts, cur_len, start_idx = [], 0, idx + 1
    if cur_parts:
        passages.append({"text": "\n".join(cur_parts), "paragraph_start": start_idx, "paragraph_end": len(chunks) - 1})
    return passages


def build_structure() -> dict[str, Any]:
    cfg = config.load_pipeline()
    q = cfg["quality"]
    seg = cfg["segmentation"]
    book = config.load_book()
    book_id = book["book"]["id"]
    insp = json.loads(config.path("data", "raw", "inspection.json").read_text(encoding="utf-8"))
    total = insp["page_count"]
    public_lo, public_hi = cfg["release"]["public_pages"]

    chapters, sections = build_tree(insp["toc"], total)
    raw = _load_pages_raw(total)

    no_text_review = _load_reviewed_no_text()
    corrections = _load_text_corrections()
    pages_full: dict[int, str] = {}
    pages_text: dict[int, str] = {}
    footnotes_rows: list[dict[str, Any]] = []
    printed_pages: dict[int, int | None] = {}
    for p in range(1, total + 1):
        raw_text = (raw.get(p) or {}).get("text") or ""
        printed_pages[p] = _detect_printed_page(raw_text)
        if p in no_text_review:
            # Reviewed as no reliable text (photo plate / blank / faded ghost scan).
            pages_full[p] = ""
            pages_text[p] = ""
            continue
        clean = _clean_page_for_structure(raw_text)
        if p in corrections:
            clean = _apply_text_corrections(clean, corrections[p])
        clean = _strip_running_elements(clean, p)
        body, foot, method = split_edition_footnotes(clean)
        body = _strip_running_elements(body, p)
        pages_full[p] = clean
        pages_text[p] = body
        if foot:
            footnotes_rows.append({"page_number": p, "method": method, "text": foot, "chars": len(foot)})

    verify_headings(chapters, sections, pages_text, q["heading_match_fuzzy_min"])
    ctx = assign_page_context(chapters, sections, total)

    passages: list[dict[str, Any]] = []
    seq = 0
    pages_meta: list[dict[str, Any]] = []
    for p in range(1, total + 1):
        text = pages_text[p]
        pieces = segment_page_text(text, q["min_passage_chars"], q["max_passage_chars"]) if text else []
        n_before = seq
        for piece in pieces:
            seq += 1
            ptext = piece["text"]
            passages.append({
                "passage_id": f"psg-{seq:05d}",
                "book_id": book_id,
                "page_number": p,
                "printed_page_number": printed_pages.get(p),
                "chapter_id": ctx[p]["chapter_id"],
                "section_id": ctx[p]["section_id"],
                "order_index": seq,
                "text": ptext,
                "text_search": normalize_arabic_search(ptext),
                "n_chars": len(ptext),
                "n_words": len(word_tokens(ptext)),
                "paragraph_start": piece["paragraph_start"],
                "paragraph_end": piece["paragraph_end"],
                "has_tashkeel": bool(re.search("[\u064b-\u0652]", ptext)),
                "release_status": "public" if public_lo <= p <= public_hi else "edition_restricted",
            })
        pages_meta.append({
            "page_number": p, "printed_page_number": printed_pages.get(p),
            "chapter_id": ctx[p]["chapter_id"], "section_id": ctx[p]["section_id"],
            "text_chars_clean": len(text), "passage_count": seq - n_before,
        })

    structure = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "book_id": book_id, "page_count": total,
        "chapter_count": len(chapters), "section_count": len(sections),
        "passage_count": len(passages),
        "passages_public": sum(1 for x in passages if x["release_status"] == "public"),
        "passages_restricted": sum(1 for x in passages if x["release_status"] != "public"),
        "pages_with_footnotes_separated": len(footnotes_rows),
        "footnotes_chars_separated_local_only": sum(x["chars"] for x in footnotes_rows),
        "reviewed_no_text_pages": sorted(no_text_review),
        "text_corrections_pages": sorted(corrections),
        "footnote_policy": "حواشي المحقق/الطبعة مفصولة عن متن المؤلف في الطبقة المنظّمة؛ تحفظ محلياً في data/processed/footnotes_local.jsonl ولا تدخل المقاطع العامة ولا التصدير العام.",
        "chapters": chapters, "sections": sections, "pages": pages_meta,
    }
    proc = config.path("data", "processed")
    proc.mkdir(parents=True, exist_ok=True)
    (proc / "structure.json").write_text(json.dumps(structure, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(proc / "passages.jsonl", "w", encoding="utf-8") as fh:
        for x in passages:
            fh.write(json.dumps(x, ensure_ascii=False) + "\n")
    with open(proc / "pages_text.jsonl", "w", encoding="utf-8") as fh:
        for p in range(1, total + 1):
            fh.write(json.dumps({"page_number": p, "text_clean": pages_text[p],
                                 "text_full_clean_local": pages_full[p],
                                 "printed_page_number": printed_pages.get(p)}, ensure_ascii=False) + "\n")
    with open(proc / "footnotes_local.jsonl", "w", encoding="utf-8") as fh:
        for x in footnotes_rows:
            fh.write(json.dumps(x, ensure_ascii=False) + "\n")
    low = [{"id": n.get("chapter_id") or n.get("section_id"), "title": n["title"], "page": n["page_start"],
            "heading_match_score": n["heading_match_score"]}
           for n in chapters + sections if not n["heading_verified"]]
    (config.path("data", "review", "heading_verification.json")).write_text(
        json.dumps({"threshold": q["heading_match_fuzzy_min"], "total": len(chapters) + len(sections),
                    "unverified_count": len(low), "items": low}, ensure_ascii=False, indent=1), encoding="utf-8")
    return structure
