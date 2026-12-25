# -*- coding: utf-8 -*-
"""PDF -> plain text, page by page, with a light table-ish layout preserved."""
import re, pathlib

def read_pdf(path) -> list:
    """Return a list of (page_number, text). Uses pypdfium2 (no system deps)."""
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(str(path))
    out = []
    for i in range(len(doc)):
        tp = doc[i].get_textpage()
        out.append((i + 1, tp.get_text_range()))
    return out

def read_txt(path) -> list:
    t = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
    return [(1, t)]

def load(path) -> list:
    p = pathlib.Path(path)
    if p.suffix.lower() == ".pdf":
        return read_pdf(p)
    return read_txt(p)

def clean(text: str) -> str:
    text = text.replace("\u00ad", "")
    text = re.sub(r"-\n(?=[a-z])", "", text)       # de-hyphenate line breaks
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

# Sections that actually carry the numbers. Everything else is mostly noise
# and costs tokens, so it is dropped unless the paper is short.
KEEP = re.compile(r"(abstract|materials?\s+and\s+methods|method|experimental|"
                  r"result|discussion|characteri[sz]ation|antibacterial|"
                  r"antimicrobial|cytotox|table|figure|conclusion)", re.I)

def relevant_pages(pages, max_chars=60000) -> str:
    """Keep the pages that look like they carry data, up to a char budget."""
    scored = []
    for num, txt in pages:
        t = clean(txt)
        score = len(KEEP.findall(t)) + 2 * len(re.findall(r"\b(MIC|MBC|CFU|µg/mL|ug/mL|nm)\b", t))
        scored.append((score, num, t))
    scored.sort(key=lambda x: (-x[0], x[1]))
    kept, total = [], 0
    for score, num, t in scored:
        if total + len(t) > max_chars and kept:
            break
        kept.append((num, t)); total += len(t)
    kept.sort(key=lambda x: x[0])
    return "\n\n".join("[page %d]\n%s" % (n, t) for n, t in kept)
