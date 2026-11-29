# P4: palettes as data

Verified when the palettes are one TOML read by both backends, `distinct` is the default, the report's and the terminal's colours are read from the same file, and no colour literal is left in `runner/` or `plot/`.

## P4.1 `framework/presets/palettes.toml` · S
- **Acceptance:** the file holds `[palettes]`, each a list served first to last:

  | Name | Colours | What it is for |
  |---|---|---|
  | `distinct` (the default) | `#0072B2`, `#D55E00`, `#009E73`, `#CC79A7`, `#000000`, `#E69F00`, `#332288`, `#882255`, `#117733`, `#56B4E9`, `#999933`, `#AA4499` | the most distinct first: Okabe–Ito's strongest, then Tol's darker |
  | `rainbow` | `#CC3311`, `#EE7733`, `#CCBB44`, `#228833`, `#009988`, `#0077BB`, `#332288`, `#AA3377`, `#882255`, `#994F00`, `#447733`, `#225588` | a hue each, red to pink, then a second shade |
  | `similar` | `#C6DBEF`, `#9ECAE1`, `#6BAED6`, `#4292C6`, `#2171B5`, `#08519C`, `#08306B` | one hue, light to dark: an ordered scan |
  | `mkhtml` | YODA's `default.mplstyle` `axes.prop_cycle`, copied at pickup, with a comment naming it | P1.4's preset |
  | `paint` | `#EE3311`, `#3366FF`, `#109618`, `#FF9900`, `#990099` | today's five |

  The colours were scored at planning (2026-11-16) by WCAG contrast on white, and by CIE76 ΔE between pairs, for normal vision and for a deuteranopia simulation (Machado 2009):

  | Palette | Minimum contrast | Minimum ΔE | Minimum ΔE under deuteranopia |
  |---|---|---|---|
  | `distinct`, all 12 | 2.25 | 22.1 | 13.8 |
  | `distinct`, its first 8 | — | 30.8 | 18.1 |
  | `rainbow` | 1.95 | 13.8 | not claimed |
  | `similar` | 1.42 | 10.5 (lightness monotone) | not claimed |

  - `curves.palette` takes a palette's name or a list of `#rrggbb`. `base.toml`'s default is `"distinct"`;
  - when more curves are drawn than a palette holds, it is served again from the start and the backend says so once a page, never silently (both backends).
- **Files:** new `framework/presets/palettes.toml`, `src/Apps/Paint/base.toml`, `framework/runner/plot.py` (it resolves a name to its list for Paint's page; Paint's C++ reads a list as today), `framework/plot/mpl/backend.py`, new `tests/runner/test_palettes.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_palettes.py`, then the slow drawing suites.
- **Seam:** `test_palettes.py` holds:
  - the scores above as asserted floors, computed by the test with the same formulas (written in the test, no new dependency);
  - a page of 12 curves drawn with `distinct` in each backend has 12 distinct curve colours (read from the SVG's stroke attributes).
- **Blocked by:** P3.3.
- **Log:** 2026-11-25, with P4.2 in one commit. `framework/plot/palettes.toml` (adapted: not `framework/presets/`, whose every `.toml` is a `heimdall:` preset), `base.toml`'s `palette = "distinct"`, `heimdall:root` keeps `"paint"`. Paint resolves a name itself (`paletteNamed`, as it reads `markers.toml`), the runner (`palettes`, `palette_of`, `check_style`, the sets' colour axis) and mpl (`_palette`) likewise. Served again past its end: Paint warns, and the runner now passes Paint's warnings on (`_paint`'s `warned`); mpl's `draw` says it. Checks: `tests/runner/test_palettes.py` (7 passed: the floors, the names); `test_twelve_curves_take_distincts_twelve_colours_and_a_thirteenth_is_said` in both backends; `test_paint.py`, `test_plot.py`, `test_plot_stage.py`, `test_one_meaning.py`, `test_sweeps.py`, `test_docs.py` passed.

## P4.2 Both backends read the palette · XS
- **Acceptance:** mpl takes its cycle from `curves.palette`, resolved, and never from matplotlib's `axes.prop_cycle`. Paint gets the resolved list in the page. `test_one_meaning.py`'s `curves.palette` row passes.
- **Files:** `framework/plot/mpl/backend.py`, `framework/runner/plot.py`.
- **Check:** `grep -n "prop_cycle" framework/plot/mpl/backend.py` prints nothing; the slow drawing suites.
- **Seam:** `test_one_meaning.py`'s `curves.palette` row, and a fast test in `test_plot.py`: the page the runner writes for Paint holds the palette's resolved list, in order.
- **Blocked by:** P4.1.
- **Log:** 2026-11-25, in P4.1's commit. mpl's cycle is `curves.palette`, resolved (`_pens`); `prop_cycle` is nowhere in the backend. Adapted: Paint resolves the name itself, so the page holds what the config wrote (a name or a list), not a resolved list; the fast test is that the runner and mpl resolve a name alike, and the drawing test that both backends stroke `distinct`'s colours.

## P4.3 The report's and the terminal's colours (6.6) · S
- **Acceptance:**
  - `palettes.toml` gains `[report]`: `ink`, `muted`, `grid`, `surface`, `series`, `bar_above`, `bar_below`, `bar_too_big`, `bar_wild`, `scale_light`, `scale_dark`, `ratio_neutral`, `ratio_warm` and `accent`. Their values are today's exactly (`document.py:23-35`, `bars.py:246-247`, `typeset.py:476`), with the comment that the bar colours are the developer's (2026-10-26);
  - it also gains `[terminal]`, with `state` and `count`: today's `house.STATE_STYLE` and `COUNT_STYLE`, as rich style names;
  - one loader, `palettes.load() -> Palettes` (`@functools.cache`), in `framework/runner/palettes.py` (rank 0, as `paths`). `document.py`, `bars.py`, `typeset.py` and `house.py` read it;
  - the loader refuses a `[report]` value that is not `#rrggbb`, naming the key: the report's colours are opaque (N8, P2.6), and a test asserts that the shipped file loads;
  - the constants are deleted.
- **Files:** new `framework/runner/palettes.py`, `framework/runner/__init__.py` (`RANKS`), `framework/presets/palettes.toml`, `framework/plot/figures/document.py`, `framework/plot/figures/bars.py`, `framework/plot/figures/typeset.py`, `framework/runner/house.py`, `tests/runner/test_palettes.py`.
- **Check:** `grep -rnE '"#[0-9a-fA-F]{6}"|\(0\.[0-9]+, 0\.[0-9]+, 0\.[0-9]+\)' framework/runner/ framework/plot/ --include=*.py` prints nothing; `taskset -c 0-5 nice -n 10 python -m pytest -q -m "not slow"`, then `tests/integration/test_report_draw.py` alone.
- **Seam:** a set's summary drawn before (from the round's start, in the before worktree) and after has the same colours in its SVG.
- **Blocked by:** P4.2.
- **Log:** 2026-11-25, with the stable rank-table row the developer allowed. `framework/plot/palettes.toml` gained `[grid]`, `[report]` (today's values exactly; the bar colours the developer's, 2026-10-26) and `[terminal.state]`/`[terminal.count]`; `framework/runner/palettes.py` (rank 0, `load()` cached, `Palettes`) refuses a `[report]` value not `#rrggbb` by its key. `document.py`, `bars.py`, `typeset.py`, `webpage.py`, `report.py`, `house.py` and mpl read it; the constants are gone, each checked equal to its loaded value. Adapted: the file is P4.1's `framework/plot/palettes.toml`; `[report]` also holds `code_number` and `code_keyword` (`report.py`'s highlights); `[grid]` added, read by Paint too (`gridMajor`/`gridMinor`, Paint rebuilt); `palettes` joins `PLUGINS_MAY_IMPORT`; the check is an AST scan in `test_palettes.py`, since the plan's grep also prints hints' examples (`config.py:1886`, `report.py:1294`, `sweep.py:489,502`), which are help text, not colours drawn. Checks: `test_palettes.py` 12 passed; `-m "not slow"` 2790 passed, 1 failed: `test_docs.py::test_the_rank_table_is_the_runners`, since stable `docs/stable/internals/runner.md` has no `palettes.py` row and stable docs are not mine to edit; `test_report_draw.py` alone first failed (its fake `_paint` lacked P4.1's `warned`: fixed), then 5 passed.
