# -*- coding: utf-8 -*-
"""The fixed extraction schema.

One ROW = one (material x bacterial strain x assay) result reported in a paper.
Every field carries the unit and the technique, because a bare number is not
comparable across papers -- which is the whole point of this pipeline.
"""

FIELDS = [
    # --- provenance -------------------------------------------------------
    ("doi",                 "str",   "DOI of the paper, lowercase, no URL prefix"),
    ("title",               "str",   "Paper title"),
    ("year",                "int",   "Publication year"),
    # --- material ---------------------------------------------------------
    ("material",            "str",   "Core material, e.g. Ag, ZnO, CuO, TiO2, Au"),
    ("synthesis_method",    "enum",  "chemical_reduction | green | sol_gel | microfluidic | "
                                     "hydrothermal | commercial | other | unknown"),
    ("capping_agent",       "str",   "Surface ligand / stabiliser, '' if none reported"),
    # --- size (the comparability problem) ---------------------------------
    ("size_value",          "float", "Mean particle size"),
    ("size_unit",           "enum",  "nm | um"),
    ("size_technique",      "enum",  "TEM | SEM | DLS | XRD | NTA | AFM | SAXS | unknown"),
    ("size_weighting",      "enum",  "number | intensity | volume | unknown"),
    ("size_medium",         "enum",  "water | buffer | broth | dry | unknown"),
    ("pdi",                 "float", "Polydispersity index, null if not reported"),
    ("zeta_value",          "float", "Zeta potential in mV, null if not reported"),
    ("zeta_medium",         "enum",  "water | buffer | broth | unknown"),
    # --- biology ----------------------------------------------------------
    ("organism",            "str",   "Full species name, e.g. Escherichia coli"),
    ("gram",                "enum",  "positive | negative | unknown"),
    ("strain_id",           "str",   "Deposited strain ID, e.g. ATCC 25922, '' if not given"),
    ("resistant",           "enum",  "yes | no | unknown"),
    # --- assay ------------------------------------------------------------
    ("assay",               "enum",  "MIC | MBC | time_kill | agar_diffusion | "
                                     "percent_reduction | other"),
    ("medium",              "str",   "Culture medium, e.g. MHB, LB, TSB"),
    ("inoculum_cfu_ml",     "float", "Initial inoculum in CFU/mL, null if not reported"),
    ("exposure_time_h",     "float", "Exposure time in hours"),
    # --- outcome ----------------------------------------------------------
    ("outcome_value",       "float", "The reported number"),
    ("outcome_unit",        "enum",  "ug_per_mL | mg_per_L | mM | uM | mm_zone | "
                                     "log_reduction | percent | unknown"),
    # --- selectivity ------------------------------------------------------
    ("cell_line",           "str",   "Human cell line used for cytotoxicity, '' if none"),
    ("ic50_value",          "float", "IC50 on that cell line, null if none"),
    ("ic50_unit",           "enum",  "ug_per_mL | mg_per_L | uM | unknown"),
    # --- audit trail ------------------------------------------------------
    ("evidence",            "str",   "VERBATIM sentence or table caption the row came from"),
    ("source_location",     "str",   "e.g. 'Table 2' or 'p.5, Results'"),
    ("confidence",          "float", "0.0-1.0, the model's own confidence in this row"),
]

ENUMS = {
    "synthesis_method": ["chemical_reduction","green","sol_gel","microfluidic",
                         "hydrothermal","commercial","other","unknown"],
    "size_unit":        ["nm","um"],
    "size_technique":   ["TEM","SEM","DLS","XRD","NTA","AFM","SAXS","unknown"],
    "size_weighting":   ["number","intensity","volume","unknown"],
    "size_medium":      ["water","buffer","broth","dry","unknown"],
    "zeta_medium":      ["water","buffer","broth","unknown"],
    "gram":             ["positive","negative","unknown"],
    "resistant":        ["yes","no","unknown"],
    "assay":            ["MIC","MBC","time_kill","agar_diffusion","percent_reduction","other"],
    "outcome_unit":     ["ug_per_mL","mg_per_L","mM","uM","mm_zone","log_reduction",
                         "percent","unknown"],
    "ic50_unit":        ["ug_per_mL","mg_per_L","uM","unknown"],
}

NAMES = [f[0] for f in FIELDS]
TYPES = {f[0]: f[1] for f in FIELDS}

# Fields that must be present for a row to be usable at all.
REQUIRED = ["doi","material","organism","assay","outcome_value","outcome_unit","evidence"]

# Molar masses, so molar concentrations can be converted to ug/mL.
MOLAR_MASS = {"Ag":107.87,"Au":196.97,"Cu":63.55,"CuO":79.55,"Cu2O":143.09,
              "ZnO":81.38,"TiO2":79.87,"Fe3O4":231.53,"Fe2O3":159.69,
              "MgO":40.30,"Al2O3":101.96,"SiO2":60.08,"CeO2":172.11,"NiO":74.69}

def schema_prompt() -> str:
    """The field list, rendered for the model's system prompt."""
    lines = []
    for name, typ, desc in FIELDS:
        if typ == "enum":
            lines.append('  "%s": one of [%s]  // %s' % (name, desc.split("//")[0].strip(), ""))
        else:
            lines.append('  "%s": %s  // %s' % (name, typ, desc))
    return "\n".join(lines)
