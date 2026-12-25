# -*- coding: utf-8 -*-
"""Ask the model to fill the fixed schema from a paper's text.

Nothing here invents data: the prompt forbids guessing, requires a verbatim
`evidence` string for every row, and requires 'unknown'/null where the paper is
silent. Rows without evidence are dropped by validate.py.
"""
import json, os, re

from . import schema

SYSTEM = """You extract structured records from nanoparticle antibacterial papers.

Return ONLY a JSON array. Each element is ONE experimental result: one material
tested against one bacterial strain in one assay. A paper reporting 3 materials
against 2 strains yields 6 rows.

Fields (use exactly these keys):
%s

HARD RULES
1. Never infer, average, or convert. Copy what the paper states.
2. If the paper does not state a value, use null for numbers and "unknown"
   for enums and "" for free text. Leaving it unknown is CORRECT behaviour.
3. `evidence` must be a VERBATIM substring of the text you were given --
   the sentence or table line the numbers came from. No paraphrase.
4. `size_technique` and `size_weighting` are the point of this dataset.
   If the paper says "particle size was 20 nm" without naming the instrument,
   set size_technique to "unknown". Do NOT assume TEM.
5. `confidence`: 1.0 only when every field of the row is explicitly stated.
   Lower it when you had to read a figure, or the text was ambiguous.
6. Output the JSON array and nothing else -- no prose, no code fences.
""" % schema.schema_prompt()

USER_TMPL = """Paper text follows between the markers.

<<<PAPER
%s
PAPER

Extract every antibacterial result reported. Return the JSON array."""


def _strip_fences(s: str) -> str:
    s = s.strip()
    s = re.sub(r"^```(?:json)?\s*", "", s)
    s = re.sub(r"\s*```$", "", s)
    return s.strip()


def _first_array(s: str):
    """Pull the first well-formed JSON array out of the response."""
    s = _strip_fences(s)
    try:
        return json.loads(s)
    except Exception:
        pass
    start = s.find("[")
    if start < 0:
        return []
    depth, in_str, esc = 0, False, False
    for i in range(start, len(s)):
        c = s[i]
        if in_str:
            if esc:      esc = False
            elif c == "\\": esc = True
            elif c == '"': in_str = False
            continue
        if c == '"':  in_str = True
        elif c == "[": depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(s[start:i + 1])
                except Exception:
                    return []
    return []


def call_model(text: str, model: str = None, max_tokens: int = 8000):
    """One API call. Needs an API key in the environment (ANTHROPIC_API_KEY).

    `model` is just the provider's model id; override it freely, or set QIYAS_MODEL.
    """
    model = model or os.environ.get("QIYAS_MODEL", "claude-sonnet-5-6")
    from anthropic import Anthropic
    client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    msg = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=SYSTEM,
        messages=[{"role": "user", "content": USER_TMPL % text}],
    )
    raw = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    return _first_array(raw), raw


def call_stub(text: str, model=None, max_tokens=None):
    """Offline extractor used by --dry-run: regex, not intelligence.

    It exists so the whole pipeline (validation, storage, review) can be tested
    without an API key. It is deliberately crude.
    """
    rows = []
    size = re.search(r"(\d+(?:\.\d+)?)\s*nm", text)
    tech = re.search(r"\b(TEM|SEM|DLS|XRD|NTA|AFM|SAXS)\b", text)
    mat  = re.search(r"\b(Ag|Au|ZnO|CuO|TiO2|Fe3O4|MgO)\b", text)
    doi  = re.search(r"10\.\d{4,9}/\S+", text)
    for m in re.finditer(
            r"(Escherichia coli|Staphylococcus aureus|Pseudomonas aeruginosa|"
            r"Bacillus subtilis|Klebsiella pneumoniae)[^.\n]{0,160}?"
            r"(MIC|MBC)[^.\n]{0,60}?(\d+(?:\.\d+)?)\s*(µg/mL|ug/mL|mg/L)", text):
        org, assay, val, unit = m.group(1), m.group(2), float(m.group(3)), m.group(4)
        rows.append({
            "doi": doi.group(0).rstrip(".") if doi else "",
            "title": "", "year": None,
            "material": mat.group(1) if mat else "",
            "synthesis_method": "unknown", "capping_agent": "",
            "size_value": float(size.group(1)) if size else None,
            "size_unit": "nm" if size else "nm",
            "size_technique": tech.group(1) if tech else "unknown",
            "size_weighting": "unknown", "size_medium": "unknown",
            "pdi": None, "zeta_value": None, "zeta_medium": "unknown",
            "organism": org,
            "gram": "negative" if org.split()[0] in ("Escherichia","Pseudomonas","Klebsiella") else "positive",
            "strain_id": "", "resistant": "unknown",
            "assay": assay, "medium": "", "inoculum_cfu_ml": None,
            "exposure_time_h": None,
            "outcome_value": val,
            "outcome_unit": "ug_per_mL" if unit in ("µg/mL","ug/mL") else "mg_per_L",
            "cell_line": "", "ic50_value": None, "ic50_unit": "unknown",
            "evidence": m.group(0).strip(),
            "source_location": "stub", "confidence": 0.4,
        })
    return rows, "[stub]"
