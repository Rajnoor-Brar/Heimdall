# P1 · The sizes table

## P1.1 `[layout]` and the forms reading it · S
- **Acceptance:** `framework/stats/style.toml` `[layout]`: `width` (7.2 in), `panel` (2.4), `row` (0.17), `frame` (1.4), `words` (1.0), `text.cell` (6 pt), `text.mark` (7), `cell_room` ([18, 8] pt), `print_most` (12), `line_width` (1.2), `marker_size` (3), `bar_pad` (the colour bar's gap, matplotlib's default 0.05 of the axes), `side_ratio` (3). `compose`, `grid`, `bars`, `lines`, `steps` and `colour_bar` read them from the look; `schema/look.toml` `[keys.stats]` checks each; `views.READS` carries `layout`, so it is in a view's stamp (R3).
- **Files:** `framework/stats/style.toml`, `framework/schema/look.toml`, `framework/plot/figures/forms/{__init__,compose,grid,bars,lines,steps}.py`, `framework/plot/figures/views.py`.
- **Check:** the view and form tests (`tests/plot/test_forms*.py tests/plot/test_views*.py` or as found), `tests/runner/test_look*.py`; a test that no form file holds `fontsize=<number>` or a figure size literal; the reference set's six views drawn before and after: the same bytes (R2).
- **Blocked by:** —

## P1.2 A style.toml overrides it · XS
- **Acceptance:** `[stats.layout] width = 9` in a work dir's style.toml widens every view; a wrong kind is refused naming the key, as every look key.
- **Check:** a test through `plot_style.stats_look`.
- **Blocked by:** P1.1

## Log
- 2026-12-08 P1.1, P1.2 built and committed. Checks: the six views drawn before and after from the reference set's scratch copy, PNGs identical; test_forms, test_house, test_views*, test_draw_stamps, test_look, test_docs pass; a test that no form file holds a size literal (intervals' last one moved to `text.mark`). Live doc `docs/live/view-layout.md`.
