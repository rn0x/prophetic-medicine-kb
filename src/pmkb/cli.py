"""Command-line interface: python -m pmkb <command> [options]."""
from __future__ import annotations

import argparse
import json
import sys


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pmkb", description="Prophetic Medicine Knowledge Base toolkit (Arabic)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("inspect", help="فحص PDF: الصفحات، الفهرس المدمج، الصور")

    o = sub.add_parser("ocr", help="تشغيل OCR على الصفحات (Nuqta / Tesseract / text layer)")
    o.add_argument("--pages", help="نطاق صفحات مثل 1-20,56,491 (افتراضي: الكل)")
    o.add_argument("--force", action="store_true", help="إعادة المعالجة حتى لو وُجد ناتج سابق")
    o.add_argument("--engine", choices=["nuqta", "tesseract", "text"], help="محرك OCR")
    o.add_argument("--workers", type=int, default=1)

    sub.add_parser("ocr-status", help="ملخص حالة OCR")
    sub.add_parser("quality-assess", help="تقييم جودة OCR وبناء قائمة المراجعة")
    sub.add_parser("structure", help="بناء الفصول والأقسام والمقاطع من OCR + الفهرس")
    sub.add_parser("extract", help="استخراج الكيانات والادعاءات والأحاديث والآيات")
    sub.add_parser("images", help="استخراج/تحليل الصور من صفحات الكتاب (مرشحات)")
    i = sub.choices["images"]
    i.add_argument("--pages", help="نطاق صفحات للتحليل")
    i.add_argument("--max-candidates", type=int, default=60)

    sub.add_parser("knowledge", help="إنشاء بطاقات المعرفة")
    b = sub.add_parser("build-db", help="بناء قاعدة البيانات SQLite")
    b.add_argument("--db", default="data/database/pmkb.sqlite")
    b.add_argument("--public-only", action="store_true", help="بناء نسخة النطاق العام فقط (ص 11-598)")
    e = sub.add_parser("export", help="تصدير JSON/JSONL/CSV/Parquet")
    e.add_argument("--formats", default="json,jsonl,csv,parquet")
    e.add_argument("--public-only", action="store_true", help="تصدير المحتوى العام فقط (يستبعد مقدمات الطبعة والصور غير المرخصة)")
    sub.add_parser("rag", help="بناء مجموعة RAG-ready")
    sub.add_parser("training-set", help="بناء مجموعة التدريب المستخرجة من النص")
    sub.add_parser("validate", help="فحص جودة البيانات وقاعدة البيانات وبناء تقرير التغطية")
    sub.add_parser("report", help="طباعة تقرير التغطية")
    sub.add_parser("search", help="بحث عربي في قاعدة البيانات")
    s = sub.choices["search"]
    s.add_argument("query")
    s.add_argument("--kind", default="all", choices=["all", "entities", "passages", "hadiths", "cards"])
    s.add_argument("--limit", type=int, default=10)
    sub.add_parser("run-all", help="تشغيل السلسلة الكاملة (بعد OCR)")
    return p


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)

    if args.cmd == "inspect":
        from .pdf_inspect import inspect_pdf, summary
        res = inspect_pdf()
        print(summary(res))
    elif args.cmd == "ocr":
        from .ocr import parse_pages_arg, run_ocr
        pages = parse_pages_arg(args.pages, 100000)
        stats = run_ocr(pages=pages, force=args.force, engine=args.engine, workers=args.workers)
        print("OCR stats:", stats)
    elif args.cmd == "ocr-status":
        from .ocr import write_ocr_summary
        print(json.dumps(write_ocr_summary(), ensure_ascii=False, indent=1))
    elif args.cmd == "quality-assess":
        from .quality import assess_all
        s = assess_all()
        print(json.dumps({k: v for k, v in s.items() if k != "pages"}, ensure_ascii=False, indent=1))
    elif args.cmd == "structure":
        from .structure import build_structure
        s = build_structure()
        print(json.dumps({k: v for k, v in s.items() if k not in ("passages", "sections", "chapters", "pages")}, ensure_ascii=False, indent=1))
    elif args.cmd == "extract":
        from .extract import run_extraction
        s = run_extraction()
        print(json.dumps({k: v for k, v in s.items() if not isinstance(v, list)}, ensure_ascii=False, indent=1))
    elif args.cmd == "images":
        from .images import run_image_analysis
        s = run_image_analysis(pages=args.pages, max_candidates=args.max_candidates)
        print(json.dumps(s, ensure_ascii=False, indent=1))
    elif args.cmd == "knowledge":
        from .knowledge import build_cards
        s = build_cards()
        print(json.dumps(s, ensure_ascii=False, indent=1))
    elif args.cmd == "build-db":
        from .db import build_database
        s = build_database(db_path=args.db, public_only=args.public_only)
        print(json.dumps(s, ensure_ascii=False, indent=1))
    elif args.cmd == "export":
        from .export import export_all
        res = export_all(formats=args.formats.split(","), public_only=args.public_only)
        if not args.public_only:
            res = {"all": res, "public": export_all(formats=args.formats.split(","), public_only=True)}
        s = res
        print(json.dumps({"outputs": [v.get("output_dir") for v in s.values()] if "output_dir" not in s else s["output_dir"]}, ensure_ascii=False, indent=1))
    elif args.cmd == "rag":
        from .rag import build_rag
        s = build_rag()
        print(json.dumps(s, ensure_ascii=False, indent=1))
    elif args.cmd == "training-set":
        from .training import build_training_set
        s = build_training_set()
        print(json.dumps(s, ensure_ascii=False, indent=1))
    elif args.cmd == "validate":
        from .validate import run_validation
        s = run_validation(strict=False)
        print(json.dumps(s.get("summary", s), ensure_ascii=False, indent=1))
        return 0 if s.get("ok") else 1
    elif args.cmd == "report":
        from .validate import print_report
        print_report()
    elif args.cmd == "search":
        from .search import search_cli
        print(search_cli(args.query, kind=args.kind, limit=args.limit))
    elif args.cmd == "run-all":
        from .pipeline import run_all
        s = run_all()
        print(json.dumps(s, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
