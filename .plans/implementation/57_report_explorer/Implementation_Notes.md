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

## P2.2 (2026-12-12)

- **Found: the plan's "moves to `documents/` first" contradicts `test_imports`.** `Scale` (a look painted, text measured) needs matplotlib and `runner.colormaps`, which `documents/` may not import. It moved instead to `plot/figures/scale.py`, with the bar helpers (`reach`, `absurd_from`, `side_of`, `shown`); `documents/`' renderers take it as their `scale`, as before. `document.py`'s old model (`Document`, `note_numbers`) went; a builder's output is `summary_model.Section(key, title, items)`.
- **Removed:** `runner/report_place.py`, `report_tex.py`, `report_html.py`, `viewer.py` (no other user); `plot/figures/typeset.py`, `webpage.py`, `document.py`; `summary_model()`, `QUESTIONS`, `_questions`, `_front`.
- **The report keeps its own colours:** `report.report_look(accent)`, palettes.toml's `[report]` over stats' defaults, as `report_place._scale` did (P2.1 had used stats' look).
- **A card's table header breaks a setting's name between words** (`documents/tex._setting`), as `report_tex._setting` did.
- **`statstable.DRAWING_CODE`** loses the three removed files and gains `scale.py`: every set's drawings are made again once.
- **Tests moved onto `summary_inputs`:** `test_summary_layout.py` reads the tables by the preset's ids (`best-by-value` its own table, each metric's in `detail`), the engine's item renderers for its HTML and TeX; the old page-level checks (doctype, section anchors, every link landing) are `test_documents_html`'s and `test_documents_summary`'s. `test_report.py`'s `_sentence` (gone with the old titles) and `_hex`/`keep` (`test_documents_tex`'s) tests went.
- **Stable edits, as `test_docs` requires:** `docs/stable/internals/runner.md` (the rank rows of the removed modules), `docs/stable/guide/reports.md` and `plots-summary.md` (their `code:` named removed files).

## P3.1–P3.3 (2026-12-12)

- **`accent` stays a `#rrggbb` colour, not "a token":** R43's token had nothing to resolve against since R41's S1 (no shared value tokens). Its default stays palettes.toml's `[report]` accent.
- **`[report.layout]` takes every documents `[layout]` key** (paper, margins, header, footer, numbering, engine, …), checked by `documents.build` as a document's are, plus the report's own `accent` and `figure_columns`. The plan's `columns` is `figure_columns`: the documents' `columns` means the prose's columns (1–2), and a grid's default is another thing. The plan's `contents` is `contents_depth` (`contents = false` → `0`, `true` → `2`).
- **`size` keeps the report's 8–12 bound** under `[report.layout]`.
- **The rewrite script** (`forge/rewrites/stats_forms.py`, gitignored) gains the form "report look": in `configs/**`, each Run's snapshot config (digest recomputed) and, newly, `results/**/report.toml` (the recipe a run writes); its verify loads that as a recipe (`config_check.check_report`). A `[report]` with old keys and a `[report.layout]` both, or old keys written dotted or inline, is by hand. Its tests: 12 passed.

## P4 (2026-12-12)

- **The live doc is a page of its own,** `docs/live/documents-web.md`, not `documents.md` § The gallery: that page is at `knowledge.PAGE_CAP` (12000 bytes) less 50. The explorer's section (P7.4) goes there too.
- **A grid's S, M, L now apply** (`style.css.j2`): S and M fill the row with as many pages as fit (160 px, 260 px), L keeps its columns. The report's grids follow.
- **A panel whose only file is a PDF is embedded** (`<object>`), as the old index did; a gallery's page links EPS too where drawn.
- **A gallery links the set's summary only when it exists at drawing:** measuring after drawing rewrites the sets' index (it did already), not each set's gallery. The summary's own link back to its pages is left to P7, with the explorer's links.

## P5 (2026-12-12)

- **Found: U3's "trim" is not a gate here.** `[ranking].trim` (0.2 by default) is the marginals' trimmed means (`analyses/marginals.py`); the chain has no trim, and no view the explorer redraws (P7.2: leaderboard, parallel, duet, the observables' boards) reads a marginal. Gating on it would put every default set in recorded mode. A trimmed mean named as `over_categories` or `over_objects` (`trimmed`, `trimmed_geometric`, `winsorized`) is outside `FOLLOWED` and is recorded mode. **For the developer:** if "trim" meant `[ranking].trim` itself, it is one line in `explorer.unfollowed`.
- **`debias` is a gate, as U3 says,** though it moves no cost (the chain shows debiased values beside, never in a cost).
- **The means followed** are the power means by their registry names: `linear` (D5's "mean"), `rms`, `cubic`, `geometric`, `harmonic`, `min`, `max`, `power` (p = 1: `[ranking]` passes no mean's settings).
- **The file is `stats/explorer.py`** (the plan left it to the implementer); `stats/table.py` untouched.
- **`costs.csv` writes each cost by `repr`,** not the analyses' 10 digits, so a loss made from it is the chain's to 1e-12.
- **Vetoes stay recorded:** `veto_loss` reads an observable's loss, which a re-weighing moves; the page does not gate again (U3).

## P6 (2026-12-12)

- **The fixtures are made when the test runs,** in its scratch (`test_documents_js.explorer_fixtures`), not committed under `tests/js/fixtures/`: made from chains ranked now, they cannot drift from Python; `explorer.test.js` reads their folder from `HEIMDALL_EXPLORER_FIXTURES`.
- **The truth of a weight change is the chain itself,** ranked again with those weights (`category_weights`, the page weights), not `explorer.reweighed`; so the order, the ranks and the losses are the ones a set with those weights would record.
- **Where Python refuses, the JS gives NaN** (a geometric mean over a zero, rms with every category weight 0): a page shows such a point without a loss, last, as the order puts it.
- **Ties** read the loss to three figures by `toPrecision(3)`, as Python's `{:.3g}`.

## P7.1–P7.3 (2026-12-12)

- **The page is written in the stage's process, not as a job:** once a set's views have settled (`statstable.jobs`' finish, `write_explorer`), each time the set is drawn: it is milliseconds of JSON and HTML, and so needs no stamp. The plan's "a drawing job of its own stamped by…" would only have skipped that.
- **Its data beside it is `explorer.data.json`,** not a second `explorer.json`: `numbers/explorer.json` is the stats stage's, and two files of one name in one set would mislead.
- **Found: `objects_by = "decorrelated"` cannot be followed** and is recorded mode (`stats/explorer.unfollowed`): the chain finds each observable's factor again from the new losses, which the page does not. U3 did not name it; this is its spirit ("a chain the page cannot follow").
- **The observables' sliders are the set's own weights** (before groups split them: `explorer.json`'s `split`); a group has one slider, a factor on its members. So the snippet's `objects` is what the set reads, and with its groups it ranks as the page does (`test_documents_js`, read by `spec.sets_of`).
- **The snippet's `objects` names every observable** (a set's `objects` naming some leaves the rest out), said in its comment line.
- **A quantity's values on an axis** are in numeric order, else text order.
- **`explorer_max_kb` is read from `[stats.summary.web]`** (the summary's recipe), its default the schema's; the costs' size is their compact JSON's.
- **`stats/folders.SUMMARY`** gains `explorer.html` and `explorer.data.json`: no set may take those names, and a flat folder's are moved and cleared with the summary.

