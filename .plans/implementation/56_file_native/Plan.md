# A source file's texts, placed in order (the developer's, 2026-12-09)

Decided (asked and answered): `titles.file_native` replaces `titles.native` (refused, hint the new key); a place or a
list of places (TITLE_SLOTS, `legend`, `none`; `top-left` = `top_left`); filled by the file's Title then LegendTitle,
those present only, in order: one text, the first place; places past the texts ignored; texts past the places not
drawn. Default `["top_left", "right_up"]` (a change: the LegendTitle leaves the legend for right_up). "native": the
tool's own, mkhtml's (`["top_center", "legend"]`). A slot a layer sets wins; `legend.header` set wins over `legend`; a
heat map drops a text placed in a right slot.

1. plot_style: TITLE_FILE, places_of, check_titles, titles_of(tables, {slot: text}).
2. plot_checks.page_settings; plot_pages heat map call.
3. schema [titles.file_native]; legend.header's doc; regenerate docs/schema.
4. Tests: test_plot's titles tests rewritten; test_plot_stage's `native` = none; run test_plot, the plot stage.

State 2026-12-09: built in the tree, uncommitted. Tests: test_plot 229 + the one I1 failure; title-touching suites
1436 pass (I1, I4, and test_runs' date-pinned lost run, which ages out after 30 days: a task chip filed); plot stage
integration 80 pass (test_titles_and_overlays' d01 now shows its LegendTitle top left beside its legend.header).
Contradiction for the developer: docs/stable/guide/plots-sets.md still names titles.native (stable: not edited).

State 2026-12-13: committed (`472ff85a`, beside round 52's asks). **Suites at `1c884bdf`** (2026-12-13, alone, light; one run for every open round): fast 8 failed, 5108 passed, 7 skipped, 24:51 (`~/Himinbjorg/forge/logs/suite-fast-1c884bdf.log`); slow 173 passed, 17:45 (`suite-slow-1c884bdf.log`). The 8 were all failing before: `test_palettes` ×4, `test_mpl_drawing`'s twelve colours, `test_plot`'s mkhtml line styles (I-207's palettes), `test_docs`' tool-folder page (round 51's rt2yd, I4), `test_runs`' date-pinned lost run (round 56's note: it ages out). **Done; waiting for review.**
