# -*- coding: utf-8 -*-
"""A short written summary of what the database now holds."""
from . import store

def text_report(con) -> str:
    s = store.stats(con)
    L = []
    L.append("DATABASE SUMMARY")
    L.append("-" * 46)
    L.append("papers ingested      : %d" % s["papers"])
    L.append("records extracted    : %d" % s["records"])
    L.append("awaiting review      : %d" % s["need_review"])
    L.append("reviewed & accepted  : %d" % s["reviewed"])
    usable = con.execute("SELECT COUNT(*) FROM records WHERE needs_review=0 OR reviewed=1").fetchone()[0]
    L.append("usable for modelling : %d" % usable)
    L.append("")
    L.append("MOST COMMON PROBLEMS IN THE LITERATURE")
    L.append("-" * 46)
    if not s["top_flags"]:
        L.append("  (none)")
    for k, v in s["top_flags"]:
        L.append("  %-34s %4d" % (k, v))
    L.append("")
    L.append("COVERAGE BY SIZE TECHNIQUE  (why numbers are not comparable)")
    L.append("-" * 46)
    for r in con.execute("SELECT COALESCE(size_technique,'unknown') t, COUNT(*) n "
                         "FROM records GROUP BY t ORDER BY n DESC"):
        L.append("  %-34s %4d" % (r["t"], r["n"]))
    L.append("")
    L.append("ORGANISMS")
    L.append("-" * 46)
    for r in con.execute("SELECT organism, gram, COUNT(*) n FROM records "
                         "GROUP BY organism ORDER BY n DESC LIMIT 15"):
        L.append("  %-28s %-9s %4d" % (r["organism"] or "?", r["gram"] or "?", r["n"]))
    return "\n".join(L)
