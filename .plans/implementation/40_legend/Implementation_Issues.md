# Round 40: implementation issues

Each finding left open: its output and what it blocks.

- **`test_plot.py::test_mpl_cycles_mkhtmls_line_styles_when_the_palette_wraps` fails at `81fc7fa` too** (run in a worktree of it, 2026-12-04): it expects `mkhtml` to be five colours, and `framework/plot/palettes.toml`'s `mkhtml` holds nine at that commit. `assert [p["linestyle"] for p in pens] == ["-"] * 5 + ["--", "-", ":"]` → `At index 5 diff: '-' != '--'`. Blocks nothing of the round; the test or the palette is to be settled.
- **`test_landscape.py::test_the_map_is_stats_landscape_map_a_name_or_its_stops` fails in the working tree only:** the developer's uncommitted `framework/schema/run.toml` sets `[stats.landscape_map] default = "viridis_r"` (and `base.toml`'s `heat.map`), while the test (and `80b4cc5`) says `viridis`: `assert 'viridis_r' == 'viridis'`. Not the round's; the round's commits never staged those hunks.
- **Five palette tests fail at `81fc7fa` too** (run in a worktree of it and of `ebbc4e6`, 2026-12-04; same five in the fast suite). The palettes' scores and colours no longer match `framework/plot/palettes.toml` at those commits:
  - `test_palettes.py::test_a_palettes_colours_keep_their_scores[distinct-12-2.25-22.0-13.6]`: `assert 1.2945511417499536 >= 2.25` (least contrast of `distinct`'s twelve, `['#ED1D27', '#54DC32', '#0000FF', '#FF00FF', '#ff9900', '#19d8d2', ...]`);
  - `[distinct-8-None-30.7-17.8]`: `assert 22.364624917478952 >= 30.7` (`least_delta`);
  - `[rainbow-12-1.95-13.7-None]`: `assert 1.4736664077585675 >= 1.95` (`['#CC3311', '#EE7733', '#edd628', ...]`);
  - `test_every_palette_is_colours_and_distinct_is_the_default`: `assert ['#EE3311', '...#00c896', ...] == ['#EE3311', '...0', '#990099']`, "Left contains 4 more items, first extra item: '#00c896'";
  - `test_mpl_drawing.py::test_twelve_curves_take_distincts_twelve_colours_and_a_thirteenth_is_said`: the twelve drawn colours (`'#a7fa00'`, `'#f4c32f'`, `'#0fffff'`, …) are not a subset of the expected set.
  Blocks nothing of the round (no colour is chosen by it); the palettes or their tests are to be settled, with `mkhtml`'s above.
