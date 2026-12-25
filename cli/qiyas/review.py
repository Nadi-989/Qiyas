# -*- coding: utf-8 -*-
"""Human-in-the-loop review.

Nothing enters the clean dataset on the model's word alone. This writes a
review sheet, and reads back the corrections.
"""
import csv, pathlib
from . import store

REVIEW_COLS = ["id","source_file","flags","confidence","evidence","material","organism",
               "gram","assay","outcome_value","outcome_unit","outcome_ug_per_mL",
               "size_value_nm","size_technique","size_weighting","size_medium",
               "inoculum_cfu_ml","exposure_time_h","selectivity_index"]

def write_sheet(con, path):
    rows = con.execute("SELECT * FROM records WHERE needs_review=1 AND reviewed=0 "
                       "ORDER BY confidence ASC, id ASC").fetchall()
    p = pathlib.Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(REVIEW_COLS + ["ACTION", "reviewer_note"])
        for r in rows:
            w.writerow([r[c] for c in REVIEW_COLS] + ["", ""])
    return len(rows), p

def apply_sheet(con, path):
    """ACTION column: accept | drop | leave blank to postpone.
    Any edited value in the data columns is written back."""
    acc = dropped = edited = 0
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            rid = row.get("id")
            if not rid: continue
            action = (row.get("ACTION") or "").strip().lower()
            if action not in ("accept","drop"): continue
            if action == "drop":
                con.execute("DELETE FROM records WHERE id=?", (rid,)); dropped += 1; continue
            cur = con.execute("SELECT * FROM records WHERE id=?", (rid,)).fetchone()
            if cur is None: continue
            changes = {}
            for c in REVIEW_COLS:
                if c in ("id","source_file","flags","evidence"): continue
                new = (row.get(c) or "").strip()
                old = "" if cur[c] is None else str(cur[c])
                if new != old:
                    changes[c] = new if new != "" else None
            for k, v in changes.items():
                con.execute('UPDATE records SET "%s"=? WHERE id=?' % k, (v, rid))
            if changes: edited += 1
            con.execute("UPDATE records SET reviewed=1, reviewer_note=? WHERE id=?",
                        (row.get("reviewer_note") or "", rid))
            acc += 1
    con.commit()
    return acc, dropped, edited
