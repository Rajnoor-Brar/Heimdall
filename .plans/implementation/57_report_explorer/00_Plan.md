# Round 57 · Documents: the report on the engine, the gallery, the explorer

Stage 3. Written 2026-12-12 from [design plan 20](../../design_plans/20_stats/00_Plan.md)'s [R43](../../design_plans/20_stats/R43_documents.md), steps E-6 to E-8, and [R42](../../design_plans/20_stats/R42_stats.md)'s A14 and § Where they are used (the explorer), against `a6d15c7`. Round 43 built the engine and the summary on it, and was reviewed at its hand-over (its Progress, 2026-12-12: no defect).

Not ordered built yet: the developer's order starts it. One pause, at P8.3: the rewrite script's real run is asked, never assumed.

**Phase 0 closes round 43.**

## The gate

Design 20's decisions bind: D2–D22, T1, A1–A17, round 43's W1–W3 and D1–D5. The developer answered this round's own questions on 2026-12-12:
- **U1 All three in this round:** the report on the engine (E-6), the gallery on the shell (E-7), the explorer (E-8). The round is L+: it is sliced so each part lands green alone (P1–P3 the report, P4 the gallery, P5–P7 the explorer).
- **U2 The report's old keys are refused naming the new,** by a short old → new table, as round 50's three are; `docs/rules/code.md` is changed to allow it, which settles round 50's open finding (I-242). The rewrite script is extended; its dry run over every work dir is shown at the round's end; the real run is asked then.
- **U3 The explorer re-weighs weights only:** category and observable weights over the recorded category costs, by the chain's own `over_categories` and `over_objects` means. Vetoes stay as recorded. A chain the page cannot follow (`aggregate` other than `rms`, `debias`, `trim`, strata ranked apart, a mean the JS does not hold) shows the recorded images and says why.

Planner's decisions (D), each the developer's to overturn at the order:
- **D1 The report keeps its command, sources and recipes** (`report.py`, `report_sources.py`: V207, V208, V210, V211, V214). What moves onto the engine is its plan, its layout and its two renderers (`report_plan`'s sections, `report_place`, `report_tex`, `report_html`, `viewer`).
- **D2 The report's figures stay its own jobs** (V211: it draws what a source has not), in the command's one graph, as today; `drawn.key` and the incremental rebuild keep their behaviour.
- **D3 The default report is results first** (R43 D22): Overview (tiles of what was run), Results (each measured set's `summary.overview` and `summary.marginals`, included by id), Pages (each drawn set's pages as a grid), Compare (when there are compare figures), Tools; the method record and the user's files in an appendix.
- **D4 The explorer's data are a new stats table,** `numbers/costs.csv`: (point, stratum, observable, category, cost), with each observable's recorded weight and each point's veto in `numbers/explorer.json`. Writing it moves the numbers stamp, so every set is measured once more when next run, said once (as round 43's P5.4 was).
- **D5 The explorer's JS holds `rms`, `mean` and the power means** (`stats/means.py`'s `power_mean` family) for `over_categories` and `over_objects`. Any other mean the chain names puts the page in recorded mode (U3).
- **D6 One `heimdall.js`:** the explorer's behaviours (`data-explorer`, `data-copy`) join it, each switched on by its attribute; the page inlines it, as every page does (D15).

Assumptions standing:
- **No identity moves.**
- **A Run's report folder keeps its place** (`reports/` mirroring `results/`).
- **The report's PDF and page change once**: its order (D3), its numbering, the engine's style. They are compared before and after by text and numbers (P3.4), not bytes.
- **Other sessions commit in this tree:** commits staged by path; another session's hunks (today `.plans/implementation/00_Index.md`'s round 58 row) are left alone.

## Found while planning (at `a6d15c7`)

- **The report's code:** `report.py` (240), `report_sources.py` (533), `report_plan.py` (940), `report_place.py` (600), `report_tex.py` (273), `report_html.py` (114), `viewer.py` (172). `report_place.py:285` still calls `summary_model()`; the report keeps `plot/figures/typeset.py`, `webpage.py`, `document.py` and `summary_model.py`'s report half (round 43's P5.5).
- **`viewer.py` serves only the report's page** (`report_html.py:80-114`). The set's gallery is `runner/plot.py`'s own writers: a set's `index.html` (`:136-180`, V70) and `plots/index.html` (`:444`, V164).
- **`report_sources.HEADLINE`** (`:45`) names the summary's parts the report embeds; `presets/default.toml`'s report has Tools, Leaderboard (`stats = [...]`), Marginals, `Pages: {set}`.
- **The report's look keys:** `[report] font`, `size`, `accent`, `contents`, `columns`, `density` (`schema/report.toml:45-75`); a section's `columns` and `layout` (`:117-127`).
- **Rename tables today:** `plot_figures.RENAMED = {"cell": "batch"}`, `config_check.RENAMED = {"cells": "batches"}`, `groups.RETIRED` (round 47's flags); `docs/rules/code.md:16` says "no rename table". U2 changes code.md.
- **The rewrite scripts:** `forge/rewrites/stats_forms.py` (round 50's, gitignored) and `mpl_only.py`.
- **A set's numbers hold no category costs per observable:** `observables.csv` is (point, label, stratum, observable, loss). The chain computes them (`stats/chain.py:fill`, `o.categories`) and drops them. D4 writes them.
- **The chain's last two means** (`stats/chain.py:156-171`) are `rms` with weights or `means.evaluate(name, …)`; the defaults are `rms`.
- **Node 26 is in the base;** round 43's `tests/js/` and `test_documents_js.py` run `node --test`.

## Phases

| Phase | What | Check | Blocked by | Size |
|---|---|---|---|---|
| [P0](P0_close.md) | round 43 closed; code.md's rule on renames (U2) | docs | — | XS |
| [P1](P1_report_tree.md) | the report as a document preset: its blocks `pages`, `compare`, `tools`, `files`; `include`; `HEADLINE` gone | documents build, report | P0 | M |
| [P2](P2_report_render.md) | the report rendered by the engine; `report_place`, `report_tex`, `report_html`, `viewer` and the old summary leftovers gone | report, report draw | P1 | M |
| [P3](P3_report_keys.md) | `[report.layout]`; old keys refused naming the new; the script extended; the default report results first; milestone | report, config, the script | P2 | S |
| [P4](P4_gallery.md) | the gallery on the shell | plot, plot stage | P0 | S |
| [P5](P5_costs.md) | the explorer's data: `costs.csv`, `explorer.json` | stats stage, statstable | P0 | S |
| [P6](P6_explorer_js.md) | the explorer's chain in JS, held to Python by Node | documents js | P5 | M |
| [P7](P7_explorer_page.md) | the explorer page: its views live, its snippet, recorded mode | documents html, views stage | P6, P4 | M |
| [P8](P8_close.md) | docs, suites, the dry run (⏸), hand-over | docs, fast, slow | P3, P7 | S |

The frontier at the order: P0. After it: P1, P4 and P5 together.

Milestones (checkpoints in Progress; no pause but ⏸):
- **P3.4:** the copy's report on the engine beside the old one, compared by text and numbers.
- **P7.4:** the copy's explorer page, for the developer to open.
- **P8.3 ⏸:** the script's dry run shown; its real run asked.

## Not yet specified

- **P1:** whether a report section's `stats = [...]` (round 50's views and tables by id) stays as it is or becomes `include` and `view` blocks only (planned: it stays, read into `view` and `table` blocks, so no work dir's section changes).
- **P6:** the parity test's tolerance (planned: 1e-12 relative on losses, the same order exactly).
- **P7:** the explorer's size past which it embeds no `costs` (planned: `[web] explorer_max_kb`, 2000, then recorded mode, said).

## Always / Never

- Always: each step's check before the next; one concern per commit, staged by path; each change's live doc with it; the HTML tested from Python and the JS by Node.
- Never: a work dir written (the dry run reads); an identity or seed's parts; `tests/reference/`; an app or plugin rebuilt; a download; a stable doc edited unordered; another session's hunks staged; a push.

## Decision and issue numbers

From V600. Issues from I-246 (round 43's P0.1 set it; read `.plans/Issues.md` at pickup for the last).

## Progress

- 2026-12-12: written. Waiting for the developer's order.
- 2026-12-12: being built (the developer's order: "Implement round 57"). P0 done (`bac5fb32`, `5784659d`).
- 2026-12-12: P1 and P2.1 built: the report is the `report` preset, filled by `runner/report_fill.py`, rendered by the engine (`index.html`, `tex/` → `report.pdf`); V600 in `docs/live/documents.md`. Checks: test_report, test_report_build, test_documents_* (all passed); integration/test_report_draw.py and test_views_stage (passed); test_docs, test_imports (passed but round 51's rt2yd page, known). Choices in Implementation_Notes. Next: P2.2, the old renderers removed.
- 2026-12-12: P2.2 built: the old renderers removed (`report_place`, `report_tex`, `report_html`, `viewer`; `plot/figures/typeset.py`, `webpage.py`, `document.py`; `summary_model()`); `Scale` to `plot/figures/scale.py`, not `documents/` (test_imports forbids its matplotlib: in Implementation_Notes). Stable edits as test_docs requires: runner.md's rank rows, reports.md's and plots-summary.md's `code:`.
- 2026-12-12: P3.1–P3.3 built: `[report.layout]` (the documents' [layout] keys, `accent`, `figure_columns`), the old keys refused naming the new (`config_check.REPORT_LAYOUT`); `forge/rewrites/stats_forms.py` (gitignored) rewrites them, its tests 12 passed; live doc § The report. Checks: test_report, test_report_build, test_config, test_key_spelling passed; test_docs but rt2yd. Next: P3.4, the milestone over the study copy.
- 2026-12-12: **Milestone P3.4, the copy's report.** Round 43's study copied to `forge/scratch/round57/results/study/`; the default report by today's code (`work_new/reports/study/`, 105 pages, 45 s) beside the same by the old pipeline at `5784659d` (`old_code/`, `work_old/reports/study/`, 98 pages, 42 s); `milestone57.py` builds one, `compare57.py` compares their web pages' tables. Their numbers come from one `statistics.csv` (the same bytes). **Every table both hold (8: the leaderboard, the metric values, the marginals and their key metrics) is the same, cell for cell.** The differences, each with its cause:
  1. Results first, the method record an appendix (A), what was run an Overview part with tiles: D22 and the report preset (old: the method first, the sources on a title page).
  2. The old Leaderboard part's six category rankings (`category-*-ranking`), its Pages table and its ten page leaderboards (`pages`, `page-1`…`page-10`) are not in the default report: D3's Results are the summary's `overview` and `marginals` alone. A recipe's `include = ["summary.category-compatibility", …, "summary.pages"]` shows them.
  3. **Best by value (`best-*`) is not in the default report:** the old report's Marginals held it (QUESTIONS); the summary preset gives it a section of its own, `best-by-value`, which D3 does not name. **For the developer:** add it to the report preset's Results?
  4. The views: the old report showed leaderboard, duet and strata (`study · all · …`); the new one shows what the summary's `overview` and `marginals` sections show (leaderboard, ranks, distribution; marginals, forest, duet, duet matrix, duet slices, …), copied under `figures/01_Results/`.
  5. Pages: 240 figures in both, 13 pages a set in both.
  6. Gone: the per-source `stats/summaries/*.html` copies (Implementation_Notes, P1–P2.1); new: the Overview's `sources` table.
- 2026-12-12: P4 built: a set's `plots/<set>/index.html` and the sets' `plots/index.html` in the one shell (`documents/html.gallery`, kind `gallery`); plot.py's own HTML and CSS gone. Live doc: a new page, `docs/live/documents-web.md` (V601), since `documents.md` is at its 12000-byte cap (in Implementation_Notes). Checks: test_plot (passed but I-207's palette test, known), test_documents_html, test_summary_layout, test_imports passed; integration/test_plot_stage 80 passed; test_docs but rt2yd. Next: P5.
- 2026-12-12: P5 built: `stats/explorer.py` writes each stat set's `numbers/costs.csv` and `numbers/explorer.json` (from `set_tables`); the ranking keeps its observations (`Ranking.observations`); the numbers' stamp is form 4 (`statstable.FORM_WHY` said once a set). Live doc `docs/live/stats-folders.md`. **For the developer:** U3's `trim` is not a gate (Implementation_Notes, P5). Checks: test_chain (with 8 new), test_stats_stage, test_statstable, test_analyses, test_draw_stamps, test_imports: 123 passed; test_docs but rt2yd. Next: P6.
- 2026-12-12: P6 built: `heimdall.js` holds the explorer's chain (`powerMean`, `overCategories`, `overObjects`, `reweigh`, `rank`); `tests/js/explorer.test.js` holds it to Python over eight fixtures (each D5 mean, category and observable weights, a veto), order, ranks and losses to 1e-12; the rms weights dropped fail four of them (checked, then restored). Fixtures are made at test time in the scratch, not committed (Implementation_Notes, P6). Checks: test_documents_js 2 passed, test_documents_html passed. Next: P7.
- 2026-12-12: P7.1–P7.3 built: `statistics/<set>/explorer.html` (shell kind `explorer`, `documents/explorer.py` and `html.explorer`), its data embedded and in `explorer.data.json`; live: sliders (categories, groups, observables in no group), the order's shift, leaderboard, parallel (brushable), duets, an observable's board, all SVG from `heimdall.js`; the snippet (`data-copy`); recorded mode naming why (`[web] explorer_max_kb`, 2000). Pages ↔ summary ↔ explorer linked. `objects_by = "decorrelated"` is recorded mode (Implementation_Notes, P7). Live doc `documents-web.md` § The explorer, V602. Checks: test_documents_html, test_documents_js (the views' data and the snippet read back by `spec.sets_of` and ranked to the page's order), test_views_stage, test_config, test_stats_stage, test_imports, test_statstable, test_summary_layout, test_documents_summary, test_stat_folders, test_chain: 231 passed; test_stats_graph, test_draw_stamps, integration/test_plot_stage: 113 passed; test_docs but rt2yd. Next: P7.4, the milestone.
- 2026-12-12: **Milestone P7.4, the copy's explorers.** The study copy (`forge/scratch/round57/results/study/`), its `plot.toml` given `[stats.sets.antikt] where = { jet_algorithm = "antikt" }` (backed up as `plot.toml.before57p7`), measured again by today's code (`milestone57_explorer.py`, the stats stage with --restat, 31 s, log `explorer57.log`). **To open:** `forge/scratch/round57/results/study/statistics/all/explorer.html` (24 points, 12 observables, 6 categories, 1728 cost rows, 101 views recorded) and `…/statistics/antikt/explorer.html` (12 points, 864 rows, 73 views). Both live (rms, rms). Checked in the browser pane: no console error; the leaderboard, parallel, three duets and a board drawn; at the recorded weights "The order is the recorded one."; normalisation at 4: "its first 10 moved 6 places in all (the most, MSHT20lo_as130_dr02_antikt: from 4 to 2)", and the snippet `[stats.sets.all.ranking] category_weights = { …, normalisation = 4.0, … }`. Not looked at by eye (the pane would not screenshot). Next: P8.
- 2026-12-12: P8.1 done: the glossary's words listed in `documents-web.md`; references regenerated; `heimdall docs --drift` lists stable pages whose code moved, this round's among them (engine, plot-stage, extending: `plot.py`), their needs in the live docs' "Stable pages need" (no stable edit unordered).
- 2026-12-12: P8.2, the suites. **Fast** (`-m "not slow"`, alone, light): 106 failed, 4846 passed, 7 skipped (24 min, `forge/scratch/round57/fast57.log`). The failures, each against the known list: 76 are `recipes/toolkits/standard.toml` not parsing ("Cannot overwrite a value", line 435; I-246: test_stack_build 75 less one, test_bifrost 11, test_doctor 3, test_tool_packages 3, test_site 1, test_context 1); I-207's palettes (test_palettes 4, test_mpl_drawing 1, test_plot 1); round 51's rt2yd page (test_docs 1); **this round's, fixed** (`77e87c1c`): test_documents_model (document.py gone), test_sizes (statstable.py at 809 lines: the explorer's writer to `runner/stats_pages.py`, its rank row in `runner.md` as test_docs requires), test_layers 2 (the default preset gives no report sections, P1); **not this round's, new to the list:** test_runs' `test_a_lost_run_without_a_log_ends_at_its_entrys_last_write_never_now` (FileNotFoundError on the entry's file just begun; `runs.py` and its test untouched since round 46). **Slow** (`-m slow`, alone): 173 passed (18 min, `slow57.log`).
- 2026-12-12: **⏸ P8.3, the dry run.** `forge/rewrites/stats_forms.py --dry-run` over the 3 work dirs of `workdirs.toml`, read only; record `forge/rewrites/stats_forms/records/20261212-212540/` (`report-<n>.txt`, `before-<n>.json`). Work dir 1: 215 files (4 configs, 100 snapshot configs, 111 `results/**/report.toml`), every one the form "report look" and the same change: `[report] columns = 2` → `[report.layout] figure_columns = 2`, `contents = true` → `contents_depth = 2`; 0 by hand, 0 left. Work dirs 2 and 3: nothing. **Waiting for the developer:** the real run, one work dir at a time, each verified (`--record 20261212-212540`, then `--verify`).
- 2026-12-12: The developer's answers at P8.3: run the rewrite; `trim` stays no gate; Best by value joins the default report. **The rewrite ran on work dir 1** (`--record 20261212-212540`): 215 files written, 100 snapshot digests, backup `forge/backups/stats_forms/workdir-1-20261212-212540.tgz`; `--verify`: every file read back as the dry run expected; today's code loads 131 of 149 errands, plot documents and recipes, 118 of them refused before (the old keys); the other 18 are refused before and after, not for a form of these (a legacy `[prelim]` table, a `{var:…}` not in `[file.vars]`). Work dirs 2 and 3: nothing to write. **Best by value** (`49f0cf1e`): `summary.best-by-value` after `overview` and `marginals` in the report preset; test_report 37, integration/test_report_draw passed.
- 2026-12-12: **⏸ P8.4, hand-over.** Commits: `bac5fb32`, `5784659d` (P0), `498cff7f` (P1–P2.1), `d86541f5` (P2.2), `b5a2b13b` (P3.1–3.3), `f54ef6a5`, `9453e308` (P3.4), `025b13b6` (P4), `93f08c03` (P5), `c78f8e31` (P6), `02b86c20` (P7.1–7.3), `43274891` (P7.4), `b2ab6433` (P8.1), `77e87c1c` (P8.2's fixes), `ae5e39f6` (P8 Progress), `49f0cf1e` (Best by value). Suites: fast 106 failed / 4846 passed, every failure named above, this round's fixed; slow 173 passed. Milestones: `forge/scratch/round57/work_new/reports/study/` beside `work_old/…` (P3.4); `forge/scratch/round57/results/study/statistics/{all,antikt}/explorer.html` (P7.4). The dry run's record: `forge/rewrites/stats_forms/records/20261212-212540/`. The implementer's choices: Implementation_Notes. Every work dir's sets are measured once more when next run (the numbers' stamp, form 4; D4); none by this round. Not pushed. Next: the review by another session.
