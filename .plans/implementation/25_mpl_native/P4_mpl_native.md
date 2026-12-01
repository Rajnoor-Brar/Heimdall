# P4 · matplotlib's own terms, and its speed

From [design plan 16's P4](../../design_plans/16_mpl_only/P4_mpl_native.md), its steps moved here 2026-11-30 (this file owns them now). Shared rules: [mpl_common.md](../mpl_common.md).

**What the code does today (read 2026-11-30):**
- `mpl/backend.draw` (`:82-110`) already uses a `ProcessPoolExecutor`, with `os.cpu_count()` workers. That ignores the CPU affinity `taskset -c 0-5` sets, so a drawing under `taskset` still starts one worker per core of the machine. This is an invariant's breach (Go light), found here.
- Each page goes through pyplot: `plt.rcParams.update` (global), `plt.figure`, `savefig` per format, `plt.close` (`:172-183`).
- `bars.page` does the same (`bars.py:180`, `:214-238`).

**Verified when:**
- Pages no redefinition touches are byte-identical to P3's.
- The pages a redefinition changes are listed (`changed.txt`) and read by the developer (⏸).
- The copy's drawing and stats times are logged against P0.4's `times.txt`.

## Steps

### P4.1 Workers by affinity, and light (XS)
- **Acceptance:**
  - Workers are `min(len(pages), len(os.sched_getaffinity(0)), [plot] workers)`, where `[plot] workers` defaults to the machine's `root_cores` rule (`recipes/settings.toml:19`), or 4.
  - A test under a fake affinity of 2 starts 2.
- **Check:** `PYT tests/runner/test_plot.py -k workers`.
- **Files:** `framework/plot/mpl/backend.py:87`; `run.toml` (the key, if Q-gate keeps it; otherwise a constant).
- **Seam:** `draw` with a patched `sched_getaffinity`.
- **Blocked by:** none (it can ship with B).
- **Log:** 2026-12-01, d076a8f: built in round 24 (V469: `_cores` by affinity, `[plot] workers` default 4); its test added here, `test_the_pool_is_bounded_by_the_processs_affinity_and_by_workers`: 1 passed. It cannot fail first on today's code; on the pre-round-24 `os.cpu_count()` it would (this machine has more than 2 cores).

### P4.2 No pyplot: `Figure`, `FigureCanvasAgg`, `rc_context` (S)
- **Acceptance:**
  - `matplotlib.pyplot` is not imported by `mpl/` or `bars.py`.
  - Each page is drawn inside `matplotlib.rc_context(_rc(style))` on a `Figure()`.
  - Pages are byte-identical to before.
- **Check:** `PYT tests/runner/test_plot.py tests/runner/test_mpl_drawing.py`; `grep -n pyplot framework/plot` is empty; hashes compared.
- **Files:** `framework/plot/mpl/backend.py`, `framework/plot/figures/bars.py`.
- **Seam:** a page's bytes.
- **Blocked by:** P3.
- **Log:** 2026-12-01, d076a8f: `test_no_drawer_imports_pyplot` failed on the old code (backend.py, bars.py named); after: test_plot + test_mpl_drawing 214 passed, 2 failed (the developer's palette change, b90097c, not this step). The copy: 984 pages byte-identical (hashes_before = hashes_p42; two draws before were identical too), 78 s against 95 s under loads ~6–9. Bars: 492 PNGs identical (HEAD worktree against new); the 492 bar PDFs differ on every run, as they carry a CreationDate (made dateless in P4.5).

### P4.3 One figure per layout per worker (M)
- **Acceptance:**
  - A worker keeps a figure per layout key (size, ratio or none, heat map, outside legend) and, between pages, removes the page's artists and resets the axes' limits, scales, ticks and texts, rather than building new axes.
  - Byte-identity with fresh figures holds on every fixture page. If it cannot hold, the step falls back to a fresh figure per page and logs why (the stop rule).
  - Fonts are found once per worker (`font_manager.findfont` cached by its arguments).
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k reuse` (every fixture page drawn fresh and reused, bytes equal); copy timing.
- **Files:** `framework/plot/mpl/backend.py` (a `Canvas` class owning the figures).
- **Seam:** a page's bytes, drawn in either order.
- **Blocked by:** P4.2.
- **Log:** 2026-12-01: not built, by the stop rule's fallback: a fresh figure per page. Figure and axes are ~3 % of a page's 1.1 s (Implementation_Notes); reuse is not worth the bytes' risk. No test added (nothing changed).

### P4.4 ROOT-worded keys redefined (M)
- **Acceptance:**
  - Each row below, with old keys refused as ordinary unknown keys, their new paths added to `test_plot_tree.OLD_TO_NEW`.
  - Defaults chosen so pages stay byte-identical, except for the two rows marked *visible*.

  | Old | New | In matplotlib's terms |
  |---|---|---|
  | `ratio.divisions = 512` | `ratio.ticks = 12` (`ratio.minor = 5`) | `MaxNLocator(n, steps=[1, 2, 5, 10])`, `AutoMinorLocator(5)` |
  | `axes.title_offset = [1.0, 0.0]` | `axes.title_pad = [x, y]` points from the tick labels | `labelpad` |
  | `axes.x.ticks`, `axes.y.ticks` (ROOT's step) | unchanged names, documented as `MaxNLocator` | — |
  | no-gutter y range (`THistPainter`) | `axes.y.margin` (default: today's rule, kept in the engine as `root_range`) | *visible* only when the developer sets a margin |
  | heat map's range widened to whole bins | `heat.whole_bins = true` (default, today's), `false` exact | *visible* only when set false |
  | `output.font` doc words (ROOT's fonts) | the same values | matplotlib's families |

- **Check:** `PYT tests/runner/test_plot_tree.py tests/runner/test_layers.py tests/runner/test_mpl_drawing.py`.
- **Files:** `framework/plot/style/base.toml`, `framework/schema/run.toml`, `framework/plot/mpl/backend.py:392-393`, `:515-530`, `:579-596`; `tests/runner/test_plot_tree.py`.
- **Seam:** a style naming each new key → its drawn effect.
- **Blocked by:** P4.3.
- **Note:** with these defaults nothing visible changes, so Q4's "the one change visible" becomes opt-in. Recommended, since it keeps P4 byte-safe.
- **Log:** done (2026-12-01).
  - **The developer's mid-round word folded in:** "change how ratio or other axes ticks are determined / Division = settings feels unintuitive". One tick grammar for every axis instead of a rename of `divisions` alone: `ticks` = `"auto"` | N | a list of values, `minor` = `"auto"` | N gaps (0, 1: none), the same keys under `axes.x`, `axes.y` and `ratio` (`backend._ticks`).
  - **Departure from the table:** a number N keeps today's locator (`MultipleLocator` at the round step of range/N, 1, 2 or 5 × 10^k), not `MaxNLocator`. Same marks for the defaults, so the pages stay byte-identical; `MaxNLocator` would move them.
  - `ratio.divisions = 512` → `ratio.ticks = 12`, `ratio.minor = 5`. `axes.title_offset = [1.0, 0.0]` → `axes.title_pad = [2.0, "auto"]` in points (`"auto"`: half the title's size off the tick labels, today's rule); the ROOT preset's `[1.0, 1.55]` → `[2.0, 7.5]`.
  - `axes.y.margin = 0.1` (`_ylim`'s 1.1 and 0.9 were this); `heat.whole_bins = true` (`heat.span(whole=)`, recorded in the method record); `output.font`'s words in matplotlib's terms.
  - Old keys refused as unknown keys; `test_plot_tree.OLD_TO_NEW` gains both. Bad values refused (`test_plot.py`); each new key's drawn effect (`test_style_read.py` CHANGED rows); the grammar on real axes (`test_mpl_drawing.test_one_tick_grammar_for_every_axis`).
  - **Byte parity:** the copy drawn (`draw25.sh p44`, 101 s): 2952 files, 0 differ from `hashes_before`.
  - **Checks:** test_plot_tree, test_layers, test_mpl_drawing, test_style_read, test_plot, test_engine_ranges: 500 passed, 2 failed, both the developer's palette edits (Implementation_Issues). On the old code (the framework files stashed) 28 of the new and reworded tests fail.
  - Round 25's two renames have their own table, `test_plot_tree.RENAMED_25`: the round-23 moves `plot.style.axes.title_offset` and `plot.style.ratio.divisions` now land on the new names, so one table would map two old paths onto one new one.
  - Docs: `docs/live/mpl-native.md`; reference and schema regenerated. Stable `plots-style` lines 38, 49, 83 still name the old keys: listed under the live doc's "Stable pages need".
  - Lint: framework clean. Pre-existing, not this round's: three F401s in `tests/runner/test_plot.py` (800, 822, 885) and mypy's `runs.py:722` union-attr, both in HEAD.

### P4.4b The developer's ticks tables and the grid's layer (added 2026-12-02)
- **Asked mid-round:** "have it be ticks = {count =, interval= }, whichever was set last overrides the other (both overriden by ticks = "auto") (by default ticks = "auto" similar to axes) (applicable to axes and ratio where ticks are)"; "make sure grid lines are layered *below* border and axes".
- **Log:** done (2026-12-02).
  - `ticks` = `"auto"` | `{ count = N }` | `{ interval = x }` on `axes.x`, `axes.y`, `ratio`; the list form and a bare N are gone (N refused with the table as its hint). `plot_style.last_ticks` keeps a table's last key; `merge_style` and `plot_pages.layered` take a `ticks` whole from the layer that sets it (a key-by-key merge kept a key's first place, so an older key could win). The JSON schema gives `ticks` its shape.
  - `ratio.ticks`, `ratio.minor` default `"auto"` (visible: the ratio pad's ticks are matplotlib's own); the ROOT preset keeps `{ count = 12 }`, `minor = 5`.
  - The grid (`backend._grid`): an artist a frame and a kind, drawing at the axis's ticks at draw time, at the axis's zorder less 0.1 (0.4 on a curve page, 2.4 over a heat map's cells), under the spines (2.5). matplotlib's own gridlines are off.
  - `test_style_read`'s `axes.grid` row compares from `none` at 300 dpi: at 50 dpi a 0.5 pt line is a third of a pixel, within 30 of white, and the minor lines (`#f9f9f9`) are within 30 of white at any dpi. It passed before only because matplotlib's minor gridlines lightened the black tick marks, the overlap removed here. `test_mpl_drawing.test_the_grid_draws_the_major_lines_and_with_both_the_minor_too` compares none, major, both pixel for pixel.
  - Tests that fail on the old code: the grammar, `test_ticks_set_last_win_whole` (7 cases), the grid's layer (curve page, heat map), the checks' table rows.
  - **The copy** (`draw25.sh p44b`, 91 s): every current page changed, PNG and PDF (492 each).

### P4.4c The analysis's title top-left (added 2026-12-02)
- **Asked mid-round:** "titles gotten from yoda files (unless explicitly configured, be top-left by default; have be a configurable default (like everything else) as well)".
- **Log:** done (2026-12-02).
  - **Read as:** the text an analysis's .plot gives a histogram, read with its YODA path: its `Title`, and, without one, its `LegendTitle`. The copy's analysis has `Title=` empty on every page and its text (`$-1 > \eta > 2.5, k_T$ alg`) as LegendTitle, drawn as the legend's first line; so the LegendTitle is included, else nothing on the developer's pages would move. To confirm with the developer.
  - `[titles.native]` in the schema (default `"top_left"`, choices the seven slots and `"none"`; `"native"` → `top_center`, mkhtml's), chosen per layer as any key (`plot_style.native_slot`). `page_settings` puts the analysis's text there when no layer sets the slot; a LegendTitle so placed leaves the legend, unless `legend.header` is set; not placed, it stays. A heat map drops it from a right slot.
  - Tests: `test_the_analysiss_title_takes_titles_natives_slot` (6), `test_the_analysiss_own_text_goes_top_left_unless_configured` (6, through `page_settings`), the checks' `native` row; `test_titles_lay_over_each_other_slot_by_slot` now expects the fixture's LegendTitle top-left. On the old code the cases that move text fail.
  - **The copy** (`draw25.sh p44d`, 102 s): every page changed; the LegendTitle top-left above the frame, the legend without it (looked at: `best/…/d01`).

### P4.4d One hierarchy of layers (added 2026-12-02)
- **Asked mid-round:** "Keep a hierarchy of element layering for example (borders, axes, axes labels etc), (curves etc), (grid etc) so everything looks as it should".
- **Log:** done (2026-12-02).
  - `backend.LAYER`: cells 0.5, grid 1, fill 2, between 3, curves 5 to 20 (`_curve_layer`: 5 + 15 × k/1000), data 20, frame 30 (spines, both axes: ticks, tick labels, axis titles), legend 40. Every zorder the drawer sets is a name of it; `set_axisbelow` is gone.
  - Found: the ticks lay at 0.5 and the frame's lines at 2.5, under every curve (5 + k) and the data (20); a sixteenth curve (5 + 15) drew over the data; the legend at matplotlib's 5, under the curves.
  - Test: `test_a_frame_keeps_one_hierarchy_of_layers` (18 curves, a fill, data, ratio pad): the frame at its layer in both pads, everything drawn in a pad under it and at most the data's, the grid under all, the curves inside their band, the legends on top, the table in order.
  - **The copy** (`draw25.sh p44e`): every page changed; the frame's lines and ticks over the curves at the edges (looked at).

### P4.4e A log ratio pad (added 2026-12-02)
- **Asked mid-round:** "Log scale support for ratio pads"; then "Have a log_limits for ratio pad in base.toml (not user configurable, fall back when values cause error to log scale)".
- **Log:** done (2026-12-02).
  - `ratio.scale` ("linear" | "log", `STYLE_CHOICES`). `engine.ratio.window(log=True)` widens as factors from ratios above 0; the drawer sets the pad's y log, a joined pad's top lowered as a factor, ticks `LogLocator(subs=(1, 2, 5))` with minor 1–9 (none under `minor` 0 or 1), labels `%g`.
  - `ratio.log_limits = [0.1, 10.0]`: base.toml's own; `check_style` refuses it in any layer (`BASE_ONLY`); `plot_style.log_ratio_ends` gives a log pad's range and limits, each end at or below 0 taken from it. `test_style_read`'s keys leave it out (no style sets it); its effect is the drawn log pad's floor.
  - Tests (each fails on the old code): the log window (6 cases), the fallback and the refusal, the drawn pad (scale, window from log_limits' floor, labels 0.5, 1, 2), a `ratio.scale` row.
  - Committed with base.toml as it was plus these two keys alone: the developer's open edits to base.toml (aspect 0.8, text 9 pt, symbol 12, heights 3:1) stay in the working tree, unstaged, as do the reference docs they regenerate. With them, `test_style_read`'s `output.size`, `output.margins.top`, `.bottom` and `test_plot`'s style-file test fail (they assume a fixed size); without them, only the palette tests.

### P4.4f The data's legend row (added 2026-12-02)
- **Asked mid-round:** "legend.data_marker = <"special", "common"> whether data marker gets special place (no other marker in its row in multi column placements), or it does now".
- **Log:** done (2026-12-02). Default `"special"` (my choice, said to the developer: "common" is today's). `backend._columns` lays the entries out for matplotlib's column-by-column filling: the data's first in column 0, a blank heading each other column, the curves below in their order, every column padded to the rows. Only `_outside`'s several-column legends (out-top, out-bottom) change. Tests: `_columns` itself, a drawn out-bottom page under each value, a `CHANGED` row; the layout and the `special` case fail on the old code. Committed with base.toml's line alone, as P4.4e.

### P4.5 PDF fonts as TrueType (S, Q17)
- **Acceptance:**
  - `pdf.fonttype = 42` and `ps.fonttype = 42`, with Pagella found by the font manager (Q9). Without it: one warning per drawing and DejaVu Serif.
  - Every PDF's bytes change once: listed in `changed.txt`, not compared.
  - PNGs are unchanged.
- **Check:** `pdffonts` on a fixture page shows `TrueType` and `emb yes`; PNG hashes unchanged.
- **Files:** `framework/plot/mpl/backend.py:186-204` (`_rc`).
- **Seam:** `pdffonts` output.
- **Blocked by:** P4.2.
- **Log:** done (2026-12-02).
  - `_rc` sets `pdf.fonttype`, `ps.fonttype` 42. The bar graphs (`bars.page`) under the same, and undated as a page is: `CreationDate` None in a PDF (savefig and `PdfPages`), `Date` None and a fixed hash salt in an SVG. A `PdfPages` writes its fonts as it closes, so it closes inside the rc context (the first try left a many-page bar PDF in Type 3).
  - Tests: `test_mpl_drawing` `test_a_pages_pdf_embeds_its_fonts_as_truetype_and_is_undated`, `test_a_bar_graphs_pdf_embeds_its_fonts_as_truetype_and_is_undated` (one chunk and 200 curves; drawn twice, the same bytes). Both fail on the old code.
  - **The copy** (`draw25.sh p45`, 83 s): every current PDF changed (492), every PNG the same (1476, the stale `mpl/` and `root/` subfolders included). `pdffonts`: `TeXGyrePagella-Regular`, `-Italic`, `CID Type 0C (OT)`, `emb yes`.
  - **Not TrueType in fact:** Pagella is CFF-flavoured OpenType and no TrueType Palatino is installed; poppler warns of a mismatch. Each reader draws it right, measured (Implementation_Issues).

### P4.6 (moved) `best`
- matplotlib's `loc="best"` draws `best` pages from P2.2 on (Q7), so nothing is left here. The step number is kept so the map's counts hold.
- **Log:** nothing to do (2026-12-02): `best` was drawn by `loc="best"` from round 23's P2.2.

### P4.7 The copy, timed (S)
- **Acceptance:**
  - The copy is redrawn and re-measured. `times.txt` gains a row: drawing, stats, and bars apart, under the load named.
  - `changed.txt` lists every changed file with its step.
- **Check:** the scratch script's summary line.
- **Files:** scratch; `Notes.md` (what to read).
- **Seam:** the copy.
- **Blocked by:** P4.1–P4.6.
- **Log:** done (2026-12-02); the scratch files: `~/Himinbjorg/forge/scratch/mpl-only/times.txt`, `changed.txt`.
  - **Drawing** (`--stages plot`, 492 pages × PNG and PDF, 6 cores): before the round 93.7 s (load 9.8), P4.2 78.4 s (5.9), P4.4 101.3 s (7.2), P4.5 83.4 s (4.3), P4.7 83.8 s (4.8), the tick tables and the grid 91.4 s (9.3), the title 102.5 s (9.7). Within the load's noise, the drawing costs the same.
  - **Statistics** (`--stages stats --restat`, 2316 curves, 495 bar graphs): HEAD 172.2 s (load 1.6), P4.2 180.2 s (3.4), P4.7 207.6 s (1.8). **The bars, apart:** a bar graph's PDF takes 0.195 s under fonttype 42 and 0.12 s under 3 (15 drawn, a process each): 0.075 s × 495 = 37 s, the stats stage's rise. The cost of P4.5's embedded fonts (fontTools subsetting), for the developer to weigh.
  - `changed.txt`: 1476 files, each with its steps: 492 page PNGs (P4.4b, P4.4c), 492 page PDFs (P4.4b, P4.4c, P4.5), 492 bar PDFs (P4.5). Bar PNGs unchanged; P4.1–P4.4 and P4.6 changed nothing, measured after each.

**⏸ Here:** the developer reads `changed.txt`'s pages.
