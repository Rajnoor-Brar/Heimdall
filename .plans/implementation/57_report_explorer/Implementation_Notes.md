# Round 57 · Implementation notes

What the implementer found or chose while building, each dated with its step. The choices wait here for the developer's yes at the hand-over.

## P1–P2.1 (2026-12-12)

- **Results name the summary's sections, not copies of them.** The report preset's Results part lists `overview` and `marginals`, the summary's own section presets; a recipe's `include = ["summary.<id>"]` (a new `[[report.section]]` key, `schema/report.toml`) names any other. Each set's sections are rebased under `s<NN>p<k>` (`documents/build.rebased`): ids `s01p1-overview`, tables and views `s01p1/<name>`.
- **An included section drops its tiles**: the report's Overview holds them once, for every source.
- **The default report's tools come last** (D22, results first); a recipe's come first, as before. `context = "first" | "last"` says it either way.
- **A recipe's sections go into parts by kind:** tools → Tools, files → the appendix Files, `include` and `stats` → Results, pages → Pages, compare → Compare.
- **The method record is merged:** the first set's lines keep their keys, each later set's are under its prefix; one appendix, "How the numbers are made".
- **The per-source summary copies** (`stats/summaries/*.html`) and their links are gone: a set's own summary is linked from its page.
- **The TeX project lives in `<report>/tex/`**, its `figures` a link to the report's `figures/`; `report.pdf` is latexmk's `main.pdf` copied. An old `report.tex` is removed on the first build.
- **A section measured with its own plot keys** says so in its note: "Its numbers as this report measures them: curves.normalise = "area" over the source's [plot]." (the old report's "as this report measures it" subtitle).
- **Fixed in passing:** the TeX escapers (`documents/tex.py`, `prose.py`) now write `"` as `\textquotedbl{}`, so a key's quotes print as typed (lualatex set them as ”); round 43's `build.py` said its did-you-mean twice ("did you mean 'did you mean …'"), now once.
- **Stable edit, as `test_docs` requires:** `docs/stable/internals/runner.md`'s rank row gains `report_fill.py` (held to `RANKS`), its description shortened to keep the page at its 12000-byte cap.
