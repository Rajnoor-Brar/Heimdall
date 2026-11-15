# 05 · The summary and the report: LaTeX, density, wording, bugs

Stage 2, design plan. Source: audit [05](../../Audit/05_Stats_Report_Content.md) §5a, 5b, 5d, 5f, 5g, 5h, 5i, answered 2026-11-13 (Q5.1, Q5.4–Q5.7), refined by G5 and G6. **Approval:** given 2026-11-14, with the implementation rounds' gate ([index](../../implementation/00_Index.md)).

Specs: [Functional](Functional.md) · [Design](Design.md) · [Wording](Wording.md) (the text itself, as Q5.7 asks) · [Implementation](Implementation.md).

## Vetting

| Part | Useful | What the user meets | Cost | Verdict |
|---|---|---|---|---|
| 5b/5d summary by LaTeX | high: display maths and a linked contents, which matplotlib cannot give | a summary that reads like the report | **M, less than the audit thought** (C5): `typeset.document` already typesets the summary's model for the report (`report.py:1522`), and `layout.pdflatex` exists (`layout.py:108`) | build |
| removing `paper.py`'s layout engine | high: one renderer fewer, about 550 lines | none | part of the above. Its model and helpers (`Table`, `Ranking`, `shown`, `reach`, `colour_of`, `note_numbers`, the text-width measure) are read by `webpage.py` and `typeset.py`, so they move to a module of their own | build |
| 5i density | medium | `density = "compact"`, and the rest follows | S once LaTeX sets both documents: one table of lengths | build |
| 5a/5f wording | high: today's method record reads as notes to oneself (`q`, `T(m)`, "hinged", "stratum", `ℓ̄`) | plain sentences, each term defined at first use, formulas set apart | S–M: strings in the registry, the record and the front matter | build, from [Wording](Wording.md) |
| 5g rendering bugs | high | fewer broken pages | unknown until read; the read can be done here now | build: read first, fix each with before and after |
| 5h mpl fallback | low (C6): mpl needs Paint's ranges | a missing figure is named, with why | the full form needs Paint's ranges logic ported to Python (L) | **narrowed** (G6) |

**Costs that stay, said plainly:** each set's summary now runs pdflatex twice (once, then again for the contents), which takes seconds a set. 04's skip keeps an unchanged set from paying it again. On a machine without TeX (`pdflatex` is the system's, C8) the summary is HTML only (G5).

## Decisions taken

| Id | Decision |
|---|---|
| Q5.1 | **The summary's PDF is typeset by LaTeX, with the report's renderer.** The matplotlib layout goes |
| Q5.4 | **"How points are made"** is the method sections: "How the numbers are made" with "How points are ranked" |
| Q5.5 | **`[stats.summary] density`** for the summary; **`[report] density`** for the report |
| Q5.6 | **`× vs peers`**, and "peer groups" for the count |
| Q5.7 | **The wording is specified now** ([Wording](Wording.md)), from a real summary's text and the code's strings |
| G5 | Without `pdflatex`: the summary is HTML only, and one line says why |
| G6 | A page Paint read but failed to draw falls back to mpl. A page with no ranges file is named, with why, and is not drawn |

## Decision log (this plan)

| Decision | Chosen | Why |
|---|---|---|
| Where the model and helpers go | `framework/plot/figures/document.py` | they are the document, not its A4 layout; three renderers read them |
| How the summary's PNG and SVG pages are made | from the PDF: `pdftoppm -png` and `pdftocairo -svg`, a file a page, numbered as today (`summary_01.png`) | one source of pages; poppler is on the machine already (`/usr/bin/pdftoppm`) |
| A formula in the record | a `formula` field holding LaTeX, beside its prose; the PDF sets it as a display equation, and the HTML shows its plain form | display maths without adding MathJax to a self-contained page (V1) · closed 05b 5.1 |
| Density's numbers | the audit's table, as a first guess, tuned by eye on a real report in the round | they cannot be settled without looking |
| The method sections' one title | "How the numbers are made" in both documents (the summary says "How these numbers were made" today) | one name for one section |
| Order | renderer (05a) before wording and bugs (05b) | the wording is set in the new renderer, and the bugs are read in it |

## Not yet specified

- P6 (bugs): the list itself, found by reading. That is the step's work, not a question.
- P3 (density): the final numbers, tuned by eye.

## Always / Never

- **Always:** the record's test (V281) passes: no prose restates a rule the record holds, and the wording changes the record's own strings; each fixed defect has a before and after crop and a test where the defect is in text.
- **Never:** a new dependency (V1); MathJax or any script in `summary.html`; a change to a number.

## Phases

| Phase | Round | Holds | Verified when | Blocked by | Size |
|---|---|---|---|---|---|
| P1 | 05a | the model and helpers into `document.py` | pure move: every test passes unchanged | none | S |
| P2 | 05a | `summary.pdf` by LaTeX; PNG and SVG from it; HTML-only without TeX | the fixture Run's summary builds; its text (`pdftotext`) holds every section; the contents link | P1, 04 P1 | M |
| P3 | 05a | density, both documents | each level builds both documents; an explicit `size` wins | P2 | S |
| P4 | 05a | `paper.py`'s layout deleted | nothing imports it; the suite passes | P2 | XS |
| P5 | 05b | the wording, and formulas as display maths | [Wording](Wording.md)'s table is applied; the record's test passes | P2, 02 P1 | M |
| P6 | 05b | the report's bugs | each found defect is fixed, with its before and after | P2 | fog → M |
| P7 | 05b | the narrowed fallback | the two cases of G6 hold | none | S |

## Progress

| Phase | Status |
|---|---|
| P1–P7 | not started |
