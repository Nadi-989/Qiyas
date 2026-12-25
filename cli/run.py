#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Qiyas -- build a comparable dataset from nanoparticle antibacterial papers.

  python run.py ingest  papers/            [--dry-run] [--model NAME]
  python run.py review  --out review.csv
  python run.py apply   review.csv
  python run.py export  --out dataset.csv [--clean]
  python run.py report
"""
import argparse, os, pathlib, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from qiyas import pdftext, extract, validate, store, review, report

DB = "data/qiyas.db"

def cmd_ingest(a):
    con = store.connect(a.db)
    src = pathlib.Path(a.path)
    files = sorted([p for p in (src.rglob("*") if src.is_dir() else [src])
                    if p.suffix.lower() in (".pdf", ".txt")])
    if not files:
        print("no .pdf or .txt found in %s" % src); return
    done = {r[0] for r in con.execute("SELECT DISTINCT source_file FROM records")}
    caller = extract.call_stub if a.dry_run else extract.call_model
    total = 0
    for i, f in enumerate(files, 1):
        if str(f) in done and not a.force:
            print("[%d/%d] skip (already ingested) %s" % (i, len(files), f.name)); continue
        print("[%d/%d] %s" % (i, len(files), f.name), flush=True)
        try:
            pages = pdftext.load(f)
            text = pdftext.relevant_pages(pages, max_chars=a.max_chars)
            if not text.strip():
                print("      no extractable text (scanned PDF?) -- skipped"); continue
            rows, raw = caller(text, a.model, a.max_tokens) if not a.dry_run else caller(text)
            rows = validate.process(rows)
            n = store.insert(con, rows, f, "stub" if a.dry_run else a.model)
            store.log_run(con, f, "stub" if a.dry_run else a.model, n, raw)
            flagged = sum(1 for r in rows if r["needs_review"])
            print("      %d record(s), %d flagged for review" % (n, flagged))
            total += n
            if not a.dry_run and a.sleep: time.sleep(a.sleep)
        except Exception as e:
            print("      ERROR: %s" % e)
    print("\n%d records added -> %s" % (total, a.db))
    print(report.text_report(con))

def cmd_review(a):
    con = store.connect(a.db)
    n, p = review.write_sheet(con, a.out)
    print("%d row(s) need review -> %s" % (n, p))
    print("Open it, set ACTION to accept or drop, correct any cell, then:")
    print("  python run.py apply %s" % p)

def cmd_apply(a):
    con = store.connect(a.db)
    acc, dropped, edited = review.apply_sheet(con, a.path)
    print("accepted %d, dropped %d, of which %d had corrections" % (acc, dropped, edited))

def cmd_export(a):
    con = store.connect(a.db)
    n, p = store.export_csv(con, a.out, only_clean=a.clean)
    print("%d row(s) -> %s%s" % (n, p, "  (reviewed/clean only)" if a.clean else ""))

def cmd_report(a):
    print(report.text_report(store.connect(a.db)))

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=DB)
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("ingest", help="read papers and extract records")
    g.add_argument("path")
    g.add_argument("--dry-run", action="store_true", help="no API key needed; regex stub")
    g.add_argument("--model", default=os.environ.get("QIYAS_MODEL", "claude-sonnet-5-6"),
               help="model id; or set QIYAS_MODEL")
    g.add_argument("--max-tokens", type=int, default=8000)
    g.add_argument("--max-chars", type=int, default=60000)
    g.add_argument("--sleep", type=float, default=0.0, help="pause between papers")
    g.add_argument("--force", action="store_true", help="re-ingest already-seen files")
    g.set_defaults(func=cmd_ingest)

    g = sub.add_parser("review", help="write the review sheet")
    g.add_argument("--out", default="review.csv"); g.set_defaults(func=cmd_review)

    g = sub.add_parser("apply", help="read corrections back")
    g.add_argument("path"); g.set_defaults(func=cmd_apply)

    g = sub.add_parser("export", help="export the dataset")
    g.add_argument("--out", default="dataset.csv")
    g.add_argument("--clean", action="store_true", help="only reviewed/unflagged rows")
    g.set_defaults(func=cmd_export)

    g = sub.add_parser("report", help="print a summary"); g.set_defaults(func=cmd_report)

    a = ap.parse_args(); a.func(a)

if __name__ == "__main__":
    main()
