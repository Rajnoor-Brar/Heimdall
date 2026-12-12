# Round 43 · Documents: the engine and the summary on it

Stage 3. Written 2026-12-12 from [design plan 20](../../design_plans/20_stats/00_Plan.md)'s [R43](../../design_plans/20_stats/R43_documents.md), steps E-1 to E-5 and E-4b (T1), against `2b6fef1`. Rounds 50, 52 and 53 have changed what R43 assumed; each change is under § Found while planning, and the plan follows the code.

Not ordered built yet: the developer's order starts it. One pause, P6.1: Heimdall's own TeX Live download is named and asked before fetching (T1, ask-first).

**Phase 0 closes round 50** (quick-reviewed 2026-12-12, its Progress) and fixes the doubled V592.

## The gate

Design 20's decisions bind: D2–D6, D9–D22, T1; A1–A17; round 44's Y1–Y6; round 50's Z1–Z3. The developer answered this round's own questions on 2026-12-12:
- **W1 The split.** This round: the engine (model, build, prose, the HTML shell, TeX by latexmk) and the summary on it. A later round, **57** (written at this one's close): the report on the engine (E-6), the plot gallery on the shell (E-7) and the explorer (E-8).
- **W2 Heimdall's own TeX Live in this round** (T1), at its own step (P6). The download is named exactly (file, source, size) and asked before fetching. Until it lands, and wherever it is absent, the system's TeX is used and checked.
- **W3 heimdall.js gets Node unit tests** (`node --test`), run from pytest when `node` is on PATH and skipped otherwise, beside the Python tests of its HTML (D20).

Planner's decisions (D), each the developer's to overturn at the order:
- **D1** The engine is the package `framework/documents/`, of the same standing as `stats/`: it imports the standard library, `jinja2` and `stats` only, never `runner` or `plot`. A test holds that, as `test_imports` holds `stats` (P1.1).
- **D2** The summary keeps round 53's layout: `statistics/<set>/` (or `statistics/` while `all` is the only set) holds `numbers/`, `views/` and the summary beside them. R43's `figures/<view>.*` was written before round 52 and is not built: a `view` block reads `views/<view>/` as the views draw it (round 52: one PDF of pages per view, its CSV naming the pages).
- **D3** The report stays on its own pipeline until round 57, with two exceptions. It typesets through the engine's latexmk runner (P4.4), so pdflatex is called directly nowhere. Its statistics sections keep reading the summary's parts through `report_sources.HEADLINE` until round 57 retires it. `summary_model.py`'s functions that the report calls stay until then; those only the summary called go.
- **D4** lualatex is the summary's engine (D11). Its PDF changes bytes, fonts and page count once; the copy's summary is compared before and after by its text and numbers, never its bytes (P5.5).
- **D5** Findings come from the analyses' tables (D14): this round writes the templates for the five parts R43 lists. A section with no finding of its own yet has its ask and reading templates and no finding slot, which the build allows (each slot is optional).

Assumptions standing:
- **No identity moves:** documents are drawing, never a point's input.
- **The views draw as they do:** the summary places the files they write and draws none of its own. Its tables are typeset from the analyses' CSVs.
- **The summary's cuts stay:** 25 rows and 10 strata in the PDF, the rest on the web page, each place saying so (R43 assumption 4).
- **Maths on the web page stays Unicode text** (R43 assumption 2).
- **Other sessions commit in this tree:** commits are staged by path (`git commit -- <paths>`); `git status --short framework docs tests` is read at each pickup and another session's hunks are left alone.

## Found while planning (at `2b6fef1`)

- **The set's folder** (round 53): `stats/folders.py` owns it; `SUMMARY = ("summary.html", "summary.pdf", "summary")` lies beside `numbers/` and `views/`. R43's `figures/` folder is superseded (D2).
- **A view is one PDF of pages** (round 52, `e96ea4c`): its CSV names the pages it holds (`# pages: [...]`). A `view` block takes pages by that list, as the report does since `e96ea4c`.
- **The summary already places views in its PDF** (round 44's P5.3, `summary_model.QUESTIONS` `:490`): four parts (Who is best, Marginals, Where it goes wrong, Trade-offs), then categories. R43 § The summary's organisation adds an Overview (tiles), Categories and Method parts, and a title page (P5.2).
- **Jinja2 3.1.6 and Node 26 are in the base** (round 44's P1.0; `~/Himinbjorg/base/pixi.toml:72,86`; `recipes/settings.toml:38`). D4 is done; W3 needs nothing installed.
- **TeX on this machine:** TeX Live 2025 (Debian), `latexmk`, `lualatex`, `pdflatex`, `kpsewhich` in `/usr/bin`. Every package today's preamble loads is there, `fontspec` and `unicode-math` too, and the TeX Gyre and Latin Modern OpenType fonts. `siunitx` is not (nothing uses it).
- **pdflatex is called in two places:** `summary_model.py:657` (the summary's job) and `report.py:165` (the report's). `typeset.py`'s preamble is pdflatex's alone (`inputenc`, `fontenc`, `\DeclareUnicodeCharacter` `:493`).
- **`heimdall doctor` checks no TeX** (`runner/doctor.py`: `system_rows`, `heimdall_rows`). R43's apt list gain: `recipes/settings.toml:75-77` has `texlive-latex-base`, `-extra`, `-recommended`; it lacks `latexmk` and `texlive-luatex`.
- **Today's pipelines:** the summary is `plot/figures/{document,typeset,webpage,summary_model,summary_tables}.py` (2,227 lines); the report `runner/report*.py` and `viewer.py` (2,872 lines).
- **V592 is used twice:** round 50's (`stable/design/decisions/stat-sets.md:35`, a page reads its numbers from a stat set) and round 54's (`docs/live/spare-shards.md:52`, spare shards). Round 54's is the later and in a live doc: it becomes V596 (P0.2).
- **A new runner module needs its row in the stable `runner.md` rank table** (round 50's Implementation_Notes, `test_docs`). This round adds the runner's `documents` caller only where a module exists already, or asks at pickup (P5.1).

## Phases

| Phase | What | Check | Blocked by | Size |
|---|---|---|---|---|
| [P0](P0_close.md) | round 50 closed; V592's second use renumbered; R43 corrected | docs | — | XS |
| [P1](P1_model.md) | the model and the build: presets, sections, `when`, checks, `--plan` (E-1) | documents model, imports | P0 | M |
| [P2](P2_prose.md) | prose: the markup, Jinja2 strict, terms, maths (E-2) | documents prose | P1 | S |
| [P3](P3_html.md) | the HTML walk, the one shell, `heimdall.js` (E-3, W3) | documents html, node | P1 | M |
| [P4](P4_tex.md) | the TeX walk, `heimdall.sty` for two engines, the project, notes, latexmk the one typesetter; doctor's checks (E-4) | documents tex, report draw | P1 | M |
| [P5](P5_summary.md) | the summary on the engine: its blocks, its preset, its stamps, the old pipeline gone (E-5) | views stage, summary, stats graph | P2, P3, P4 | M |
| [P6](P6_texlive.md) | Heimdall's own TeX Live (⏸ the download, W2; E-4b) | doctor, two equal PDFs | P4 | M |
| [P7](P7_close.md) | docs, the suites, hand-over (⏸) | docs, fast, slow | P5, P6 | S |

The frontier at the order: P0, then P1. After P1: P2, P3 and P4 together. P6 can run beside P5.

Milestones (checkpoints, each written in Progress; no pause but ⏸):
- **P3.4:** the fixture document's page opened in a browser by the developer if they wish; its tests green.
- **P5.4:** the copy's summary on the engine, PDF and web page; its text compared with the old one's, each difference listed.
- **P6.1 ⏸:** the TeX Live download asked.

## Not yet specified

- **P5.1:** whether the stats stage's summary job calls `documents` from `summary_model.py` (kept as the runner-side caller, its rendering removed) or from a new runner module (a rank-table row in a stable page: asked at pickup if needed).
- **P6:** the TeX Live scheme and its size: measured at P6.1 by `install-tl --print-platform` and the repository's listing of the chosen collections, before the ask. The mirror is CTAN's `mirror.ctan.org` unless the developer names another.
- **P6:** whether `heimdall doctor` prefers Heimdall's TeX over the system's when both are there (planned: Heimdall's, as the base's Python is preferred).

## Always / Never

- Always: each step's check before the next; one concern per commit, staged by path; each change's live doc in the same commit; the HTML tested from Python and `heimdall.js` by Node where it runs.
- Never: a work dir written; an identity or seed's parts; `tests/reference/`; an app or plugin rebuilt; a download unasked; a stable doc edited unordered; another session's hunks staged; a push.

## Decision and issue numbers

From V597 (V596 is P0.2's). Issues from I-246 (I-242 to I-245 are round 50's, P0.1).

## Progress

- 2026-12-12: written. Waiting for the developer's order.
- 2026-12-12: ordered built ("implement it"). Pickup: `git status --short framework docs tests` empty. `python -m pytest` fails from the root (`py.py`, Implementation_Issues); the `pytest` binary is used.
- 2026-12-12: **P0 done.** P0.1 `191385b` (round 50 in Notes, I-242–I-245, the folder archived; this round's issues from I-246); P0.2 `98a18e2` (V596; `7df6c90` the stack settings page regenerated, stale since `b5d8c25`); P0.3 `506f479`. `test_docs`: 667 passed, 1 failed (round 51's rt2yd). Next: P1.
- 2026-12-12: **P1 done.** P1.1 `8ae11a9`; P1.2 `b198c4e`; P1.3–P1.4 `d0dce73` (V597, `live/documents.md`). Tests: documents_model, documents_build, imports, key_spelling, config, docs (rt2yd only), summary_layout. Choices in Implementation_Notes. Next: P2, P3, P4.
- 2026-12-12: **P2 done** `b790c19`. **P3 done** `bac564a`. **Milestone P3.4:** the fixture's page, `forge/scratch/round43/fixture/summary.html` (made by `forge/scratch/round43/fixture_page.py`), for the developer to open if they wish. Node 26's tests: 10 passed. Next: P4.
- 2026-12-12: **P4 done** `98db6da`. The fixture's project compiles by latexmk under pdflatex, its bookmarks the tree's; lualatex's compile is skipped here: no luaotfload (`texlive-luatex` not installed, Implementation_Issues). Two builds of the same input give the same PDF bytes. Tests: documents_tex (14 passed, 1 skipped), report_build, report (and `integration/test_report_draw.py`, 5 passed), layout, stats_graph, summary_layout, doctor (3 failures: `standard.toml` does not parse, `b5d8c25`, Implementation_Issues), config, imports, docs (rt2yd only). Next: P5.
- 2026-12-12: **P5.1–P5.3 done** `2a41209`. Tests: documents_blocks (7), documents_summary (5), summary_layout, stats_graph, views_stage, draw_stamps, statstable, imports, quantity_labels, report, report_build, layout, docs: 978 passed, 1 failed (rt2yd, round 51's), 1 skipped (lualatex). Next: P5.4, the milestone.
- 2026-12-12: **Milestone P5.4: the copy's summary on the engine.** Round 44's study copy (Himinbjorg's `forge/scratch/round44/study/`) copied twice into `forge/scratch/round43/`: `study/` summarised by HEAD, `study_old/` by the old pipeline (`98db6da`'s framework and recipes, `old_code/`), each by `milestone54.py` (the stats stage alone, `--restat`; every root in `round43/work/`), compared by `compare54.py`. The copy's plot.toml has no `[stats]` (round 44's came from its errand), so each is the default set, `all`: 288 rows, 24 points, 12 observables, 17 views; 17.7 s, none failed. The PDFs: `study_old/statistics/summary.pdf` (61 pages, 696 KB), `study/statistics/summary.pdf` (68 pages, 780 KB, by pdflatex: the fallback), the web page `study/statistics/summary.html`, 68 page PNGs in `study/statistics/summary/`.
  - **Every table equal but one:** the numbers' CSVs byte-equal, leaderboard included, but `robustness.csv`: its bootstrap is seeded by the numbers stamp, which moved because P5.3 edited `statstable.py` and `measure.py` (`NUMBERS_CODE`). So the ranks view's P(1) differs (0.39 → 0.42, 0.24 → 0.20 over 200 resamples), the only numbers of the old PDF not in the new. **For the developer:** this round measures every set again once, its bootstraps reseeded.
  - **The differences, each with its cause:** results first: the old opened on the facts, the reading key and the method record (pp. 1–4), the new on Who is best (p. 2), the method last (6, pp. 64–68), the reading key closing Who is best; parts and sections numbered (1 to 6), the contents a line a section (the old's four questions); Best by value and Pages their own sections; Categories a numbered part (the old's same pages, unlisted); three findings, new sentences (Who is best p. 2, Marginals p. 9, Where it goes wrong p. 31); seven more pages, from each section starting its own page. The new's other numbers are its section numbers and pages 62–68.
  - **E-5:** every number of the new PDF but its figures' and its page numbers is on the web page; the web page's sections link to the PDF's pages, the contents' (2, 9, 23, 27, …).
  - **The milestone found a defect:** a finding printed a point's label raw (`anti-$k_{T}$`): fixed, the templates' `label()` sets its mathtext as the tables do (test_documents_summary). Run again without `--restat`: the numbers kept, the summary alone typeset again (7.4 s).
- 2026-12-12: **P5.5 and P5.6 done** `269e0b1`. The old summary's own code gone: `typeset.summary` (with `SECTIONS`, `LOOK`), `_view_images` (`_questions` reads `documents.blocks.view.images`). `summary_model.py` cut at 800 lines: the engine's side is `summary_engine.py` (loaded by `summary.py` as `engine`). The summary's project is the set's working folder itself (was `<work>/summary`). The report keeps `document.py`, `typeset.py`, `webpage.py` and `summary_model()` until round 57, where they stand (Implementation_Notes). Live doc: the summary's bullets, what the report keeps; V599. Tests: sizes, imports, report, report_build, summary_layout, documents_summary, stats_graph, statstable, draw_stamps, stop_drawing, views_stage, the integration test of a summary pdflatex cannot set: 200 passed; docs (rt2yd only). Next: P6.1 ⏸.
- 2026-12-12: **P6.1 ⏸, asked.** Measured by headers alone (nothing fetched): `install-tl-unx.tar.gz` 5,274,870 bytes and `tlpkg/texlive.tlpdb.xz` 2,848,136 bytes, from `https://mirror.ctan.org/systems/texlive/tlnet/` (redirected to a mirror). The packages' sizes need the tlpdb read, itself a download, asked with the rest. Raised with it: `texlive-luatex` is not installed here, and P5.3's pdflatex fallback.
- 2026-12-12: **P6 done** `7bbf8d3`. The developer's yes: the installer and the tlpdb fetched into Himinbjorg's `forge/downloads/texlive/` (the installer's SHA-512 checked); the package set measured (98 packages, 44.5 MB); asked again; installed by `recipes/texlive.py install` (detached, light) into `~/Himinbjorg/stack/texlive/2026/`, 202 MB, its log `forge/logs/texlive.log`; `texlive.py check` finds all 31 files. Two packages found missing by the TeX tests and added to the recipe and the tree: `colortbl` (`xcolor[table]`), `standalone` (a sheet's grid). `heimdall_env.sh` puts its bin first; the doctor's `tex · in use` row names it. lualatex compiles here now (it did not: no `texlive-luatex`). **Found and fixed:** lualatex's PDF bytes differed by path (`/ID`): the sty sets it from the document (`\pdfvariable trailerid`); the summary page's figure links depended on which views were drawn when it was written (one worker against six): the typesetting follows every shown view, its stamp still the printed ones'. Tests that meant "no TeX" hide lualatex and latexmk too. The live doc split at its cap: `docs/live/documents-tex.md`. The glossary's words are listed in the live doc's "Stable pages need" (a stable page: not edited unordered). Tests: documents_tex (bytes the same under Heimdall's pdflatex and lualatex and the system's pdflatex; the system's lualatex skipped), layout, report_build, report_draw, views_stage, draw_stamps, stats_graph, doctor, docs, config, documents_summary: all passed but the known (`standard.toml`'s three, rt2yd).
- 2026-12-12: **P7.1–P7.2 done.** Docs: `live/documents.md` and `live/documents-tex.md` whole; the glossary's words and the stable pages' needs listed there (stable pages are not edited unordered); references regenerated; `heimdall docs --drift`: 46 lines, three this round's (environment, verify, extending), each now in a live page's "Stable pages need", the rest older. **Fast suite** (alone, Heimdall's TeX, 1331 s): 4793 passed, 141 failed, 7 skipped. 38 were this round's (the plot stage's summary stand-in lacked `recipe`, its page's heading the old `<h2>`): fixed `8b65ea3`, that file 79 passed alone. The rest known: 77 `standard.toml` does not parse (`b5d8c25`; with 2 more whose recipes read degrades the same way, `test_context`'s recipe root and `test_tool_packages`' hint, by reading, not verified), I-207's 6 (palettes, twelve colours, mkhtmls), rt2yd, and `test_runs`' calendar-bound case (Implementation_Issues). **Slow suite** (alone, 1469 s): 173 passed, none failed.
- 2026-12-12: **P7.3 ⏸ hand-over: the round is built, for review (stage 4).**
  - **Commits:** P0 `191385b` `98a18e2` `7df6c90` `506f479`; P1 `8ae11a9` `b198c4e` `d0dce73`; P2 `b790c19`; P3 `bac564a`; P4 `98db6da`; P5 `2a41209` `da65a55` `269e0b1`; P6 `7bbf8d3`; P7 `8b65ea3` and this one.
  - **Milestones:** P3.4 `forge/scratch/round43/fixture/summary.html`; P5.4 `forge/scratch/round43/study/` (the engine) beside `study_old/` (the old pipeline), `milestone54.py`, `compare54.py`; Heimdall's TeX Live `~/Himinbjorg/stack/texlive/2026/`, its log `~/Himinbjorg/forge/logs/texlive.log`, its installer and tlpdb in `~/Himinbjorg/forge/downloads/texlive/`.
  - **Suites:** fast 4793 passed, 141 failed (38 this round's, fixed; the rest known), 7 skipped; slow 173 passed (P7.2's line).
  - **Implementer's choices, yours to confirm** (each in Implementation_Notes): already answered at P6.1: the pdflatex fallback (kept), the report's renderers left where they stand (kept). Open: blocks' fill returns data, no jobs (P5.1); the summary's caller stays `plot/figures/` (`summary_engine.py`, no runner module, P5.1/P5.5); prose alone keeps no section (P5.1); the findings' three sentences (P5.2); lualatex's `/ID` from the document (P6); the summary's typesetting following its web-only views (P6); the glossary's words listed, not written into the stable glossary (P7.1).
  - **For you:** `recipes/toolkits/standard.toml`'s second `release` (line 435) breaks ~80 tests; `py.py` at the root shadows pytest's `py`; `test_runs`' calendar-bound case; landing this round measures every set again once (P5.4: the bootstrap's seed).
  - **Not done here, by the plan:** every work dir's summary is made on the engine when it is next measured; round 57 (the report on the engine, the gallery, the explorer) is written as the next planning stage; the index row (`.plans/implementation/00_Index.md` holds another session's uncommitted round 58 row, so it is not staged by this round).
