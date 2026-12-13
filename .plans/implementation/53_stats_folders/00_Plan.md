# Round 53 · The statistics folder: numbers/ and views/

Source: the developer's request, 2026-12-08: "stats folder contains views/ and numbers/ (instead of openly laying),
and <set>/numbers,views if there are stat sets". Stage 3, built in this session on that order.

## Decisions (asked 2026-12-08, each as recommended)
- **D1 Flat until a set:** with `all` the only declared set, statistics/{numbers,views}; with sets, statistics/<set>/{numbers,views}, `all`'s too. The first set moves `all`'s into statistics/all/ (a rename, nothing measured); the sets gone, back.
- **D2 Summary at the top:** summary.html, summary.pdf and summary/ beside numbers/ and views/; set.json, stamps.json, statistics.json, inputs.sha256 in numbers/ with the tables.
- **D3 Old folders moved on the next stats:** the stats stage (a run, `heimdall u-res stats`) moves a folder of the layout before; nothing moves until it runs. Readers read the new layout alone.
- statistics/table/ (the measurement store) stays where it is. `numbers`, `views`, `table`, `summary*` are no stat set's name.

## Phases
- **P1** `stats/folders.py`: the layout's one owner (paths, `found`, `arrange`); its tests.
- **P2** writers: measure (a set's numbers folder, `arrange` before measuring, stale), statstable (views, summary, plot.toml from numbers), draw stamps, views' files.
- **P3** readers: numbers_for, plot.py (a page's view copy, the statistics link), report (sources, place, plan), rankcmd, cli_plot, site, completion; spec refuses the reserved names.
- **P4** docs (live doc `live-stats-folders`), the targeted tests, then the suites (asked first).

## Progress
- 2026-12-08 P1–P4 built and committed (`01e387c`); the stamp book now tracks a set's folder, its stamps.json in numbers/. Passed: test_stat_folders (new), test_statstable, test_stats_stage, test_stats_graph, test_views_stage, test_views, test_draw_stamps (alone), test_rank_cli, test_plot_numbers, test_report, test_report_build, test_quantity_labels, test_config, test_docs, test_imports.
- **Open:** tests/integration/test_plot_stage.py and test_report_draw.py still name statistics/all/ (about 15 places): fixed with the slow suite's run, which is asked first. The developer's sets are moved on their next stats run (nothing moved by this session).
- The open item is closed by `2a3e143a` (the integration tests read round 53's folders). **Suites at `1c884bdf`** (2026-12-13, alone, light; one run for every open round): fast 8 failed, 5108 passed, 7 skipped, 24:51 (`~/Himinbjorg/forge/logs/suite-fast-1c884bdf.log`); slow 173 passed, 17:45 (`suite-slow-1c884bdf.log`). The 8 were all failing before: `test_palettes` ×4, `test_mpl_drawing`'s twelve colours, `test_plot`'s mkhtml line styles (I-207's palettes), `test_docs`' tool-folder page (round 51's rt2yd, I4), `test_runs`' date-pinned lost run (round 56's note: it ages out). **Round 53 done; waiting for review.**
