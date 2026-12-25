# -*- coding: utf-8 -*-
"""Normalise units, range-check, and FLAG rows for human review.

A flag never deletes data. It marks the row so review.py puts it in front of a
human. The flags are the book's problems made executable.
"""
from . import schema

# plausible physical ranges; outside these the row is almost certainly a
# misread figure or a unit mix-up
RANGES = {
    "size_value_nm":   (0.5, 1000.0),
    "pdi":             (0.0, 1.0),
    "zeta_value":      (-80.0, 80.0),
    "exposure_time_h": (0.05, 168.0),
    "mic_ug_per_mL":   (0.01, 20000.0),
    "zone_mm":         (1.0, 60.0),
    "log_reduction":   (0.0, 12.0),
    "percent":         (0.0, 100.0),
}

GRAM = {
    "escherichia":"negative","pseudomonas":"negative","klebsiella":"negative",
    "salmonella":"negative","acinetobacter":"negative","proteus":"negative",
    "staphylococcus":"positive","bacillus":"positive","streptococcus":"positive",
    "enterococcus":"positive","listeria":"positive","micrococcus":"positive",
}

def _f(v):
    try:
        if v is None or v == "": return None
        return float(v)
    except (TypeError, ValueError):
        return None

def to_ug_per_mL(value, unit, material):
    """Return (ug/mL, note). Molar units need the molar mass of the material."""
    v = _f(value)
    if v is None or unit in (None, "", "unknown"):
        return None, ""
    if unit == "ug_per_mL":  return v, ""
    if unit == "mg_per_L":   return v, ""                     # numerically equal
    mm = schema.MOLAR_MASS.get((material or "").strip())
    if unit == "mM":
        if mm: return v * mm, "converted from mM using M=%.2f" % mm
        return None, "cannot convert mM: molar mass of '%s' unknown" % material
    if unit == "uM":
        if mm: return v * mm / 1000.0, "converted from uM using M=%.2f" % mm
        return None, "cannot convert uM: molar mass of '%s' unknown" % material
    return None, ""

def normalise(row: dict) -> dict:
    r = dict(row)
    for k in schema.NAMES:
        r.setdefault(k, None)

    # --- size to nm ---
    sv = _f(r.get("size_value"))
    if sv is not None and r.get("size_unit") == "um":
        sv, r["size_unit"] = sv * 1000.0, "nm"
    r["size_value_nm"] = sv

    # --- outcome to ug/mL when it is a concentration ---
    conc, note = (None, "")
    if r.get("outcome_unit") in ("ug_per_mL","mg_per_L","mM","uM"):
        conc, note = to_ug_per_mL(r.get("outcome_value"), r.get("outcome_unit"), r.get("material"))
    r["outcome_ug_per_mL"] = conc
    r["conversion_note"] = note

    ic, note2 = (None, "")
    if r.get("ic50_unit") in ("ug_per_mL","mg_per_L","uM"):
        ic, note2 = to_ug_per_mL(r.get("ic50_value"), r.get("ic50_unit"), r.get("material"))
    r["ic50_ug_per_mL"] = ic

    # --- selectivity index: the number the book asks every paper to report ---
    r["selectivity_index"] = round(ic / conc, 2) if (ic and conc) else None

    for k in ("pdi","zeta_value","exposure_time_h","inoculum_cfu_ml",
              "outcome_value","ic50_value","confidence","year"):
        r[k] = _f(r.get(k))
    for k in schema.NAMES:
        if schema.TYPES[k] == "str" and r.get(k) is None:
            r[k] = ""
    return r

def flags(r: dict) -> list:
    f = []
    # ---- completeness --------------------------------------------------
    for k in schema.REQUIRED:
        if r.get(k) in (None, "", "unknown"):
            f.append("missing:%s" % k)
    # ---- enum sanity ---------------------------------------------------
    for k, allowed in schema.ENUMS.items():
        v = r.get(k)
        if v not in (None, "") and v not in allowed:
            f.append("bad_enum:%s=%s" % (k, v))
    # ---- the comparability flags (Problem IX and XII of the book) ------
    if r.get("size_value_nm") is not None:
        if r.get("size_technique") in (None,"","unknown"):
            f.append("size_without_technique")
        if r.get("size_technique") == "DLS" and r.get("size_weighting") in (None,"","unknown"):
            f.append("dls_without_weighting")
        if r.get("size_medium") in (None,"","unknown"):
            f.append("size_medium_unstated")
    if r.get("zeta_value") is not None and r.get("zeta_medium") in (None,"","unknown"):
        f.append("zeta_medium_unstated")
    if r.get("assay") in ("MIC","MBC") and r.get("inoculum_cfu_ml") is None:
        f.append("mic_without_inoculum")          # MIC shifts with inoculum
    if r.get("assay") == "agar_diffusion":
        f.append("agar_diffusion_not_quantitative")
    if r.get("exposure_time_h") is None and r.get("assay") in ("time_kill","percent_reduction"):
        f.append("kinetic_assay_without_time")
    if r.get("outcome_unit") in ("mM","uM") and r.get("outcome_ug_per_mL") is None:
        f.append("molar_unit_unconvertible")
    # ---- ranges --------------------------------------------------------
    def rng(val, key, label):
        if val is None: return
        lo, hi = RANGES[key]
        if not (lo <= val <= hi):
            f.append("out_of_range:%s=%s" % (label, val))
    rng(r.get("size_value_nm"), "size_value_nm", "size_nm")
    rng(r.get("pdi"), "pdi", "pdi")
    rng(r.get("zeta_value"), "zeta_value", "zeta")
    rng(r.get("exposure_time_h"), "exposure_time_h", "time_h")
    if r.get("assay") in ("MIC","MBC"):
        rng(r.get("outcome_ug_per_mL"), "mic_ug_per_mL", "mic")
    if r.get("outcome_unit") == "mm_zone":
        rng(r.get("outcome_value"), "zone_mm", "zone")
    if r.get("outcome_unit") == "log_reduction":
        rng(r.get("outcome_value"), "log_reduction", "log")
    if r.get("outcome_unit") == "percent":
        rng(r.get("outcome_value"), "percent", "percent")
    # ---- cross-checks --------------------------------------------------
    g = GRAM.get((r.get("organism") or "").strip().split(" ")[0].lower())
    if g and r.get("gram") in ("positive","negative") and r.get("gram") != g:
        f.append("gram_mismatch:%s_is_%s" % (r.get("organism"), g))
    if not (r.get("evidence") or "").strip():
        f.append("no_evidence")
    c = r.get("confidence")
    if c is not None and c < 0.6:
        f.append("low_confidence")
    return f

def process(rows: list) -> list:
    out = []
    for raw in rows:
        r = normalise(raw)
        r["flags"] = ";".join(flags(r))
        r["needs_review"] = 1 if r["flags"] else 0
        out.append(r)
    return out
