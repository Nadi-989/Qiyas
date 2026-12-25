# -*- coding: utf-8 -*-
"""SQLite storage + CSV export. One database file, portable, no server."""
import sqlite3, csv, pathlib, json, datetime
from . import schema

EXTRA = ["size_value_nm","outcome_ug_per_mL","ic50_ug_per_mL","selectivity_index",
         "conversion_note","flags","needs_review","reviewed","reviewer_note",
         "source_file","extracted_at"]
COLUMNS = schema.NAMES + EXTRA

def connect(db_path):
    p = pathlib.Path(db_path); p.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(p)); con.row_factory = sqlite3.Row
    cols = ",\n  ".join('"%s"' % c for c in COLUMNS)
    con.execute("CREATE TABLE IF NOT EXISTS records (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  %s\n)" % cols)
    con.execute("""CREATE TABLE IF NOT EXISTS runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT, source_file TEXT, model TEXT,
        n_rows INTEGER, raw_response TEXT, at TEXT)""")
    con.commit()
    return con

def insert(con, rows, source_file, model):
    now = datetime.datetime.now().isoformat(timespec="seconds")
    n = 0
    for r in rows:
        r = dict(r)
        r["source_file"], r["extracted_at"] = str(source_file), now
        r.setdefault("reviewed", 0); r.setdefault("reviewer_note", "")
        vals = [r.get(c) for c in COLUMNS]
        con.execute("INSERT INTO records (%s) VALUES (%s)" %
                    (",".join('"%s"' % c for c in COLUMNS), ",".join("?" * len(COLUMNS))), vals)
        n += 1
    con.commit()
    return n

def log_run(con, source_file, model, n_rows, raw):
    con.execute("INSERT INTO runs (source_file,model,n_rows,raw_response,at) VALUES (?,?,?,?,?)",
                (str(source_file), model, n_rows, (raw or "")[:200000],
                 datetime.datetime.now().isoformat(timespec="seconds")))
    con.commit()

def export_csv(con, path, only_clean=False):
    q = "SELECT * FROM records"
    if only_clean:
        q += " WHERE needs_review=0 OR reviewed=1"
    rows = con.execute(q).fetchall()
    p = pathlib.Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["id"] + COLUMNS)
        for r in rows:
            w.writerow([r["id"]] + [r[c] for c in COLUMNS])
    return len(rows), p

def stats(con):
    g = lambda q: con.execute(q).fetchone()[0]
    out = {
        "records":      g("SELECT COUNT(*) FROM records"),
        "papers":       g("SELECT COUNT(DISTINCT source_file) FROM records"),
        "need_review":  g("SELECT COUNT(*) FROM records WHERE needs_review=1 AND reviewed=0"),
        "reviewed":     g("SELECT COUNT(*) FROM records WHERE reviewed=1"),
    }
    flag_counts = {}
    for (f,) in con.execute("SELECT flags FROM records WHERE flags!=''"):
        for one in f.split(";"):
            key = one.split(":")[0]
            flag_counts[key] = flag_counts.get(key, 0) + 1
    out["top_flags"] = sorted(flag_counts.items(), key=lambda x: -x[1])[:12]
    return out
