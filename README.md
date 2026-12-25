# Qiyas — قياس

*qiyās*: in Arabic, both **measurement** and **reasoning by comparison**.
The tool is named for what it is for.

**Turn a pile of nanoparticle papers into one comparable dataset.**

Open the tool → **https://USERNAME.github.io/qiyas/** ← (replace after deploying)

No install. No account. No API key required.

---

## Why Qiyas matters

**1. A number without its instrument is not data.**
"20 nm" is the most repeated claim in this field and one of the least usable.
Until the paper names the technique and the weighting, that figure cannot be
placed beside another paper's figure. Qiyas refuses to let a size through
without them — not to be strict, but because the alternative is a dataset that
quietly compares incompatible things.

**2. The field produces results faster than it produces comparability.**
Thousands of antibacterial nanoparticle papers appear every year. Almost none
can be pooled. The bottleneck in this field is no longer generating data; it is
that generated data cannot be added up. That is a tooling problem, and tooling
problems are solvable.

**3. Machine learning here is blocked at the data layer, not the model layer.**
Every review calls for predictive models of nanoparticle efficacy. They fail for
the same reason each time: the only available training corpus is the literature,
and the literature mixes units, instruments and conditions. A better architecture
does not fix that. A clean, provenance-tracked dataset does.

**4. The gaps are themselves a measurable finding.**
Qiyas counts how often published papers omit the sizing instrument, the
weighting, the inoculum, the exposure time. Nobody has published those
percentages. They are an argument for reporting standards that is made of
evidence rather than opinion — and that argument has to be made before standards
change.

**5. Extraction without review is how bad datasets are born.**
Any language model can be pointed at a PDF and asked for numbers. What makes a
dataset trustworthy is that a person saw the sentence each number came from.
Qiyas is built around that step, not despite it: every row carries its verbatim
evidence, and nothing reaches the clean export unreviewed.

**6. It costs nothing to use.**
Keyless by default, in the browser, no account, no server. A student with a
laptop and no budget gets the same tool as a funded laboratory. That is the
difference between a method that spreads and one that stays in a paper.


---

## The problem it solves

The antibacterial-nanoparticle literature cannot be pooled. Every lab uses a
different medium, a different inoculum, a different exposure time, and a
different way of reporting. Worse, the single most important number — particle
size — is quoted bare:

> "particle size was 20 nm"

By which instrument? TEM gives the dry core, number-weighted. DLS gives the
hydrodynamic diameter, intensity-weighted, which scales with the **sixth power**
of diameter, so one large particle outweighs a thousand small ones. XRD does not
measure the particle at all, but the crystallite inside it. The same sample can
read 15 nm, 45 nm and 9 nm — and all three are correct.

So a meta-analysis built from published numbers is comparing units, not
materials. And any model trained on them learns the differences between
laboratories instead of the physics.

## What the tool does

1. **Reads** your PDFs — entirely inside your browser. No file is uploaded anywhere.
2. **Fills a fixed 30-field schema**: material, synthesis route, size *with its
   instrument and weighting*, zeta potential *with its medium*, organism and
   strain, assay type, inoculum, exposure time, outcome with units, cytotoxicity.
3. **Normalises units** — converts µM to µg/mL when the molar mass is known —
   and computes the **selectivity index** every paper should report and few do.
4. **Flags what blocks comparison.** Not extraction errors: gaps in the papers.
5. **Puts every flagged row in front of you**, with the verbatim sentence it came
   from. Nothing enters the clean dataset on the extractor's word alone.
6. **Exports CSV**, ready for pandas.

## Two extraction modes

| | Keyless (default) | With your API key |
|---|---|---|
| Cost | free, forever | your own Anthropic usage |
| Works offline | yes | no |
| Accuracy | catches clear patterns | much higher |
| Setup | none | paste a key, stored in your browser only |

Everything else — validation, flagging, review, selectivity index, CSV export —
works in both modes with no key.

## The flags

| Flag | Meaning |
|---|---|
| `size_without_technique` | A size with no instrument named — not comparable |
| `dls_without_weighting` | DLS without saying number- or intensity-weighted |
| `size_medium_unstated` | Measured in water, or in the culture medium? |
| `zeta_medium_unstated` | Zeta in water collapses in saline medium |
| `mic_without_inoculum` | MIC shifts with inoculum density |
| `agar_diffusion_not_quantitative` | Zone diameter measures diffusion, not killing |
| `kinetic_assay_without_time` | A time-kill result with no exposure time |
| `molar_unit_unconvertible` | Molar concentration, unknown molar mass |
| `gram_mismatch` | Gram class contradicts the named organism |
| `out_of_range` | Physically implausible number |
| `no_evidence` | No supporting sentence — rejected |

**The flag rate is itself a finding.** What fraction of published papers omit the
sizing instrument? The report tab gives you that number directly. As far as we
know, nobody has published it.

## Command-line version

For hundreds of papers, batch processing and a SQLite database:

```bash
cd cli
pip install -r requirements.txt
python run.py ingest ../sample/ --dry-run     # no key needed
python run.py ingest papers/                  # needs an API key in the environment
python run.py review --out review.csv         # edit ACTION = accept | drop
python run.py apply review.csv
python run.py export --out dataset.csv --clean
python run.py report
```

## Deploying your own copy

1. Fork or upload this repository to GitHub.
2. **Settings → Pages → Source: Deploy from a branch → `main` / `/docs`.**
3. Your copy is live at `https://USERNAME.github.io/qiyas/` within a minute.

Static files only. No server, no build step, no running costs.

## Privacy

PDFs are parsed in the browser with pdf.js and never leave your machine.
Extracted rows are kept in your browser's local storage. If you use the API-key
mode, only the extracted paper *text* is sent to the model provider, directly
from your browser, with your key. The project has no backend and collects nothing.

## Scope and honesty

The keyless extractor is pattern matching. It will miss results stated only in
figures, in unusual phrasings, or in tables that do not survive PDF text
extraction. Every row it produces is marked low-confidence on purpose, so it
reaches you for review. It is a first pass that saves typing, not a substitute
for reading the paper.

## License

MIT — see LICENSE.
