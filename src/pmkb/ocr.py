"""Stage 2: OCR engines (Nuqta-Arabic-OCR via llama.cpp server; Tesseract fallback; text layer).

Each page is written independently to data/raw/ocr/pNNNN.json so the run is resumable and
a page can be reprocessed without touching others.
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import config
from .normalize import arabic_ratio, clean_ocr_text, count_arabic_words

NUQTA_PROMPT = (
    "Transcribe the Arabic text in this image exactly as written. "
    "Include only the diacritics (tashkeel) that are visible in the image."
)
NUQTA_PROMPT_MARKDOWN = (
    "Convert this document to Markdown: headings, paragraphs, lists and tables in reading order. "
    "Include only the diacritics visible in the image."
)
THINK_RE = re.compile(r" thinking.*?</think>", re.DOTALL | re.IGNORECASE)
# A VLM can fall into a repetition loop on photo-heavy pages ("١٠٠٠٠٠٠…" or a single glyph
# repeated dozens of times). Such output is never valid page text; it triggers a
# preprocessed retry (grayscale + autocontrast, plus documented mask regions if configured).
DEGENERATE_RE = re.compile(r"[0-9٠-٩]{12,}|([^\s])\1{29,}")


def is_degenerate_ocr_text(text: str) -> bool:
    return bool(text) and bool(DEGENERATE_RE.search(text))


def preprocess_ocr_image(img, mask_regions: list[list[float]] | None = None):
    """Grayscale + autocontrast retry image; optional normalized [x0,y0,x1,y1] masks.

    This is a retry-only helper for pages where the raw OCR looped on a large photo. The raw
    first-pass output is not mutated in place: the retry replaces the page record only when
    it yields non-degenerate text, and the record notes which preprocessing was used.
    """
    from PIL import ImageDraw, ImageOps

    out = ImageOps.autocontrast(ImageOps.grayscale(img)).convert("RGB")
    if mask_regions:
        draw = ImageDraw.Draw(out)
        w, h = out.size
        for x0, y0, x1, y1 in mask_regions:
            draw.rectangle([int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)], fill=(255, 255, 255))
    return out


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ocr_path(page_number: int) -> Path:
    return config.path("data", "raw", "ocr", f"p{page_number:04d}.json")


def parse_pages_arg(spec: str | None, total: int) -> list[int] | None:
    """Parse '1-5,13,491' into a sorted list of valid page numbers."""
    if not spec:
        return None
    pages: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            for n in range(int(a), int(b) + 1):
                if 1 <= n <= total:
                    pages.add(n)
        else:
            n = int(part)
            if 1 <= n <= total:
                pages.add(n)
    return sorted(pages)


def _load_pdf(pdf_path: Path):
    import pymupdf
    return pymupdf.open(pdf_path)


def render_page_image(doc, page_number: int, max_pixels: int = 2_400_000, render_dpi: int = 200):
    """Return a PIL RGB image for a page, preferring the embedded scan at native resolution."""
    from PIL import Image

    pg = doc[page_number - 1]
    imgs = pg.get_images(full=True)
    img = None
    if len(imgs) == 1:
        # choose the largest embedded image on the page
        best = max(imgs, key=lambda im: (im[2] or 0) * (im[3] or 0))
        try:
            base = doc.extract_image(best[0])
            img = Image.open(io.BytesIO(base["image"])).convert("RGB")
        except Exception:
            img = None
    if img is None:
        pix = pg.get_pixmap(dpi=render_dpi)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    w, h = img.size
    # Nuqta recommended input size: page-shaped images to ~2.4 MP, never above 2.4 MP
    if w * h > max_pixels or (max(w, h) <= 2 * min(w, h) and min(w, h) >= 450 and w * h < max_pixels * 0.96):
        k = (max_pixels / (w * h)) ** 0.5
        img = img.resize((max(32, int(w * k)), max(32, int(h * k))), Image.LANCZOS)
    return img


def _find_free_port(preferred: int = 8091) -> int:
    for port in range(preferred, preferred + 30):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("no free port for llama-server")


class NuqtaServer:
    """Manages a local llama-server process exposing Nuqta-Arabic-OCR-0.8B."""

    def __init__(self, cfg: dict[str, Any] | None = None, port: int | None = None):
        self.cfg = cfg or config.load_pipeline()["ocr"]["nuqta"]
        self.root = config.ROOT
        self.exe = (self.root / self.cfg["server_exe"]).resolve()
        self.model = (self.root / self.cfg["model"]).resolve()
        self.mmproj = (self.root / self.cfg["mmproj"]).resolve()
        self.port = port or self.cfg.get("port", 8091)
        self.proc: subprocess.Popen | None = None
        self.log_path = config.path("data", "raw", "ocr", "_llama_server.log")
        self._lock = threading.Lock()

    def is_healthy(self) -> bool:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=3) as r:
                return r.status == 200
        except Exception:
            return False

    def start(self, timeout: int = 180) -> None:
        if self.is_healthy():
            return
        for p in (self.exe, self.model, self.mmproj):
            if not p.exists():
                raise FileNotFoundError(f"Nuqta OCR asset missing: {p}")
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        args = [
            str(self.exe), "-m", str(self.model), "--mmproj", str(self.mmproj),
            "-c", str(self.cfg.get("ctx", 32768)), "--image-max-tokens", str(self.cfg.get("image_max_tokens", 4096)),
            "--parallel", str(self.cfg.get("parallel", 4)),
            "--host", "127.0.0.1", "--port", str(self.port),
            "--temp", "0", "-ngl", str(self.cfg.get("gpu_layers", 99)),
            "--no-webui",
        ]
        logf = open(self.log_path, "ab")
        creationflags = 0
        if os.name == "nt":
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.proc = subprocess.Popen(args, stdout=logf, stderr=subprocess.STDOUT,
                                     cwd=str(self.exe.parent), creationflags=creationflags)
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.proc.poll() is not None:
                tail = self.log_path.read_text(encoding="utf-8", errors="replace")[-1500:]
                raise RuntimeError(f"llama-server exited early ({self.proc.returncode}):\n{tail}")
            if self.is_healthy():
                return
            time.sleep(1.0)
        raise TimeoutError("llama-server did not become healthy in time")

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=15)
            except Exception:
                self.proc.kill()

    def transcribe(self, img, prompt: str = NUQTA_PROMPT, timeout: int = 300) -> str:
        from PIL import Image

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=92)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        body = {
            "model": "nuqta",
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                    {"type": "text", "text": prompt},
                ],
            }],
            "temperature": 0.0,
            "top_k": 1,
            "repeat_penalty": 1.0,
            "max_tokens": int(self.cfg.get("max_tokens", 4096)),
            "stream": False,
            "cache_prompt": False,
        }
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        return strip_thinking(content)


def strip_thinking(text: str) -> str:
    if not text:
        return ""
    text = THINK_RE.sub("", text)
    if "</think>" in text:
        text = text.split("</think>", 1)[1]
    if text.lstrip().startswith("</think>"):
        text = text.lstrip()[len("</think>"):]
    return text.strip()


def _record_path(page_number: int) -> Path:
    return ocr_path(page_number)


def read_ocr(page_number: int) -> dict[str, Any] | None:
    p = ocr_path(page_number)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def _finalize_record(page: int, engine: str, text: str, elapsed: float, model: str,
                     error: str | None = None, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    cleaned = clean_ocr_text(text)
    rec = {
        "page_number": page,
        "engine": engine,
        "model": model,
        "text": cleaned,
        "raw_text_length": len(text or ""),
        "text_chars": len(cleaned),
        "arabic_words": count_arabic_words(cleaned),
        "arabic_ratio": round(arabic_ratio(cleaned), 4),
        "elapsed_s": round(elapsed, 2),
        "error": error,
        "created_at": now_iso(),
    }
    if extra:
        rec.update(extra)
    return rec


def _write_record(rec: dict[str, Any]) -> None:
    p = ocr_path(rec["page_number"])
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


def _run_nuqta(pdf_path: Path, page_numbers: list[int], cfg: dict[str, Any],
               force: bool, workers: int, retry_failed: int, log_fh) -> dict[str, int]:
    ncfg = cfg["ocr"]["nuqta"]
    server = NuqtaServer(ncfg)
    server.start()
    doc = _load_pdf(pdf_path)
    stats = {"done": 0, "skipped": 0, "failed": 0}
    lock = threading.Lock()
    doc_lock = threading.Lock()
    t0 = time.time()
    todo: list[int] = []
    for page in page_numbers:
        existing = read_ocr(page)
        if existing and not force and existing.get("engine") == "nuqta" and not existing.get("error") and existing.get("text"):
            stats["skipped"] += 1
        else:
            todo.append(page)

    pp = cfg["ocr"].get("nuqta", {}).get("preprocess") or {}
    masks_by_page = pp.get("mask_regions") or {}
    retry_auto = bool(pp.get("auto_contrast_on_degenerate", True))

    def work(page: int) -> dict[str, Any]:
        page_t0 = time.time()
        err = "unknown"
        extra: dict[str, Any] = {}
        for attempt in range(1, 1 + max(0, retry_failed) + 1):
            try:
                with doc_lock:
                    img = render_page_image(doc, page)
                text = server.transcribe(img, prompt=NUQTA_PROMPT)
                if text and is_degenerate_ocr_text(text) and retry_auto:
                    # Retry once on a contrast-normalised copy, masking documented photo/plate regions.
                    masks = masks_by_page.get(str(page))
                    proc = preprocess_ocr_image(img, masks)
                    alt = server.transcribe(proc, prompt=NUQTA_PROMPT)
                    if alt and not is_degenerate_ocr_text(alt):
                        extra["preprocess"] = "grayscale_autocontrast" + ("+mask" if masks else "")
                        text = alt
                if text:
                    rec = _finalize_record(page, "nuqta", text, time.time() - page_t0,
                                           ncfg.get("model_name", "nuqta-0.8b-Q8_0"),
                                           extra={"attempts": attempt, "device": "cuda" if int(ncfg.get("gpu_layers", 0)) else "cpu", **extra})
                    rec["status"] = "done"
                else:
                    err = "empty OCR text"
                    rec = _finalize_record(page, "nuqta", "", time.time() - page_t0, ncfg.get("model_name", ""),
                                           error=err, extra={"attempts": attempt})
                    rec["status"] = "failed"
                    time.sleep(1.0)
                    continue
            except Exception as e:  # noqa: BLE001
                err = f"{type(e).__name__}: {e}"
                rec = _finalize_record(page, "nuqta", "", time.time() - page_t0, ncfg.get("model_name", ""),
                                       error=err, extra={"attempts": attempt})
                rec["status"] = "failed"
                time.sleep(1.0)
                continue
            break
        return rec

    try:
        with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
            futs = {ex.submit(work, p): p for p in todo}
            done_n = stats["skipped"]
            for fut in as_completed(futs):
                rec = fut.result()
                status = rec.pop("status", "failed")
                stats["done" if status == "done" else "failed"] += 1
                done_n += 1
                _write_record(rec)
                with lock:
                    log_fh.write(json.dumps({
                        "ts": now_iso(), "page": rec["page_number"], "engine": rec["engine"], "status": status,
                        "elapsed_s": rec["elapsed_s"], "chars": rec["text_chars"], "error": rec["error"],
                    }, ensure_ascii=False) + "\n")
                    log_fh.flush()
                print(f"[ocr:{done_n}/{len(page_numbers)}] p{rec['page_number']} {status} chars={rec['text_chars']} "
                      f"t={rec['elapsed_s']}s (elapsed {time.time() - t0:.0f}s)", flush=True)
    finally:
        try:
            doc.close()
        except Exception:
            pass
        if not cfg["ocr"].get("keep_server"):
            server.stop()
    return stats


def _run_tesseract(pdf_path: Path, page_numbers: list[int], cfg: dict[str, Any],
                   force: bool, log_fh) -> dict[str, int]:
    tcfg = cfg["ocr"]["tesseract"]
    tess = tcfg["binary"]
    tessdata = str((config.ROOT / tcfg["tessdata_dir"]).resolve())
    tmpdir = config.path("data", "raw", "ocr", "_tmp")
    tmpdir.mkdir(parents=True, exist_ok=True)
    doc = _load_pdf(pdf_path)
    stats = {"done": 0, "skipped": 0, "failed": 0}
    for page in page_numbers:
        existing = read_ocr(page)
        if existing and not force and not existing.get("error") and existing.get("text") and existing.get("engine") == "tesseract":
            stats["skipped"] += 1
            continue
        t0 = time.time()
        try:
            img = render_page_image(doc, page, max_pixels=99_000_000)
            if tcfg.get("upscale", 1.0) != 1.0:
                img = img.resize((int(img.width * tcfg["upscale"]), int(img.height * tcfg["upscale"])))
            png = tmpdir / f"p{page:04d}.png"
            img.save(png)
            base = tmpdir / f"p{page:04d}"
            cmd = [tess, str(png), str(base), "-l", tcfg["lang"], "--tessdata-dir", tessdata,
                   "--psm", str(tcfg["psm"]), "--oem", str(tcfg["oem"])]
            for c in tcfg.get("config", []):
                cmd += ["-c", c]
            cmd += ["txt", "tsv"]
            subprocess.run(cmd, capture_output=True, check=False, timeout=300)
            txt = (base.with_suffix(".txt")).read_text(encoding="utf-8", errors="replace") if base.with_suffix(".txt").exists() else ""
            confs = []
            tsv = base.with_suffix(".tsv")
            if tsv.exists():
                lines = tsv.read_text(encoding="utf-8", errors="replace").splitlines()[1:]
                for ln in lines:
                    cols = ln.split("\t")
                    if len(cols) >= 11 and cols[11].strip():
                        try:
                            confs.append(float(cols[10]))
                        except ValueError:
                            pass
            rec = _finalize_record(page, "tesseract", txt, time.time() - t0, f"tesseract-{tcfg['lang']}",
                                   extra={"mean_conf": round(sum(confs) / len(confs), 2) if confs else None,
                                          "word_count": len(confs)})
            if not rec["text"]:
                rec["error"] = "empty OCR text"
                stats["failed"] += 1
                status = "failed"
            else:
                stats["done"] += 1
                status = "done"
        except Exception as e:  # noqa: BLE001
            rec = _finalize_record(page, "tesseract", "", time.time() - t0, "tesseract", error=f"{type(e).__name__}: {e}")
            stats["failed"] += 1
            status = "failed"
        _write_record(rec)
        log_fh.write(json.dumps({"ts": now_iso(), "page": page, "engine": "tesseract", "status": status,
                                 "elapsed_s": rec["elapsed_s"], "chars": rec["text_chars"], "error": rec["error"]},
                                ensure_ascii=False) + "\n")
        log_fh.flush()
        print(f"[ocr:{page}] {status} chars={rec['text_chars']} t={rec['elapsed_s']}s", flush=True)
    doc.close()
    return stats


def _run_text_layer(pdf_path: Path, page_numbers: list[int], force: bool) -> dict[str, int]:
    doc = _load_pdf(pdf_path)
    stats = {"done": 0, "skipped": 0, "failed": 0}
    for page in page_numbers:
        existing = read_ocr(page)
        if existing and not force and existing.get("text") and existing.get("engine") == "text_layer":
            stats["skipped"] += 1
            continue
        t0 = time.time()
        text = doc[page - 1].get_text("text") or ""
        rec = _finalize_record(page, "text_layer", text, time.time() - t0, "pymupdf-text-layer",
                               error=None if text.strip() else "no text layer on page")
        _write_record(rec)
        if text.strip():
            stats["done"] += 1
        else:
            stats["failed"] += 1
    doc.close()
    return stats


def run_ocr(pages: list[int] | None = None, force: bool = False, engine: str | None = None,
            workers: int | None = None) -> dict[str, int]:
    cfg = config.load_pipeline()
    book = config.load_book()["book"]
    pdf_path = config.resolve_book_pdf()
    insp_path = config.path("data", "raw", "inspection.json")
    if insp_path.exists():
        insp = json.loads(insp_path.read_text(encoding="utf-8"))
        total = insp["page_count"]
        page_types = {p["page_number"]: p["page_type"] for p in insp["pages"]}
    else:
        from .pdf_inspect import inspect_pdf
        insp = inspect_pdf(pdf_path)
        total = insp["page_count"]
        page_types = {p["page_number"]: p["page_type"] for p in insp["pages"]}

    engine = engine or cfg["ocr"]["engine"]
    targets = pages or list(range(1, total + 1))
    targets = [p for p in targets if 1 <= p <= total]
    config.ensure_dirs()
    log_path = config.path("data", "raw", "ocr", "_run_log.jsonl")
    with open(log_path, "a", encoding="utf-8") as log_fh:
        log_fh.write(json.dumps({"ts": now_iso(), "event": "start", "engine": engine, "pages": len(targets),
                                 "force": force}, ensure_ascii=False) + "\n")
        # pages with a real text layer are extracted directly when engine=auto-like
        if engine == "text" or (engine == "auto"):
            stats = _run_text_layer(pdf_path, targets, force)
        elif engine == "nuqta":
            auto_text = [p for p in targets if page_types.get(p, "").startswith("text_layer")]
            ocr_pages = [p for p in targets if p not in auto_text]
            st1 = _run_nuqta(pdf_path, ocr_pages, cfg, force, workers or 1, cfg["ocr"].get("retry_failed", 1), log_fh) if ocr_pages else {"done": 0, "skipped": 0, "failed": 0}
            st2 = _run_text_layer(pdf_path, auto_text, force) if auto_text else {"done": 0, "skipped": 0, "failed": 0}
            stats = {k: st1[k] + st2[k] for k in st1}
        elif engine == "tesseract":
            stats = _run_tesseract(pdf_path, targets, cfg, force, log_fh)
        else:
            raise ValueError(f"unknown OCR engine: {engine}")
        log_fh.write(json.dumps({"ts": now_iso(), "event": "finish", "engine": engine, **stats}, ensure_ascii=False) + "\n")
    write_ocr_summary()
    return stats


def write_ocr_summary() -> dict[str, Any]:
    cfg = config.load_pipeline()
    total = json.loads(config.path("data", "raw", "inspection.json").read_text(encoding="utf-8"))["page_count"] if config.path("data", "raw", "inspection.json").exists() else 0
    recs = []
    missing = []
    for p in range(1, total + 1):
        r = read_ocr(p)
        if r is None:
            missing.append(p)
        else:
            recs.append({k: r.get(k) for k in ("page_number", "engine", "model", "text_chars", "arabic_words", "arabic_ratio", "elapsed_s", "error")})
    engines: dict[str, int] = {}
    for r in recs:
        engines[r["engine"] or "none"] = engines.get(r["engine"] or "none", 0) + 1
    summary = {
        "generated_at": now_iso(), "total_pages": total, "pages_with_ocr_record": len(recs),
        "pages_missing": missing, "pages_failed": [r["page_number"] for r in recs if r.get("error")],
        "engines": engines,
        "total_text_chars": sum(r["text_chars"] or 0 for r in recs),
        "total_elapsed_s": round(sum(r["elapsed_s"] or 0 for r in recs), 1),
        "mean_chars_per_page": round(sum(r["text_chars"] or 0 for r in recs) / max(1, len(recs)), 1),
    }
    config.path("data", "raw", "ocr", "_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return summary
