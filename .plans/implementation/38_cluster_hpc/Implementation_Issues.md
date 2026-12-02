# Round 38: implementation issues

Each finding left open: its output, and what it blocks.

- **2026-12-02, at P3.1: `tests/runner/test_palettes.py` fails at `e9c756a` with this round's changes stashed** (4 failed, 11 passed): `framework/plot/palettes.toml`'s `distinct` and `rainbow` lists no longer meet the test's contrast and delta bounds (`min contrast 1.29 >= 2.25`, `least_delta 22.4 >= 30.7`, rainbow `1.47 >= 1.95`), and `test_every_palette_is_colours_and_distinct_is_the_default` sees 4 more colours than it expects (first extra `#00FFBF`). Outside this round (no palette is touched here); it blocks nothing of round 38, but the fast suite at the pause will count these 4.
