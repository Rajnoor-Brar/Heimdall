# P4 · matplotlib's own terms, and its speed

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

### P4.2 No pyplot: `Figure`, `FigureCanvasAgg`, `rc_context` (S)
- **Acceptance:**
  - `matplotlib.pyplot` is not imported by `mpl/` or `bars.py`.
  - Each page is drawn inside `matplotlib.rc_context(_rc(style))` on a `Figure()`.
  - Pages are byte-identical to before.
- **Check:** `PYT tests/runner/test_plot.py tests/runner/test_mpl_drawing.py`; `grep -n pyplot framework/plot` is empty; hashes compared.
- **Files:** `framework/plot/mpl/backend.py`, `framework/plot/figures/bars.py`.
- **Seam:** a page's bytes.
- **Blocked by:** P3.

### P4.3 One figure per layout per worker (M)
- **Acceptance:**
  - A worker keeps a figure per layout key (size, ratio or none, heat map, outside legend) and, between pages, removes the page's artists and resets the axes' limits, scales, ticks and texts, rather than building new axes.
  - Byte-identity with fresh figures holds on every fixture page. If it cannot hold, the step falls back to a fresh figure per page and logs why (the stop rule).
  - Fonts are found once per worker (`font_manager.findfont` cached by its arguments).
- **Check:** `PYT tests/runner/test_mpl_drawing.py -k reuse` (every fixture page drawn fresh and reused, bytes equal); copy timing.
- **Files:** `framework/plot/mpl/backend.py` (a `Canvas` class owning the figures).
- **Seam:** a page's bytes, drawn in either order.
- **Blocked by:** P4.2.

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

### P4.5 PDF fonts as TrueType (S, Q17)
- **Acceptance:**
  - `pdf.fonttype = 42` and `ps.fonttype = 42`, with Pagella found by the font manager (Q9). Without it: one warning per drawing and DejaVu Serif.
  - Every PDF's bytes change once: listed in `changed.txt`, not compared.
  - PNGs are unchanged.
- **Check:** `pdffonts` on a fixture page shows `TrueType` and `emb yes`; PNG hashes unchanged.
- **Files:** `framework/plot/mpl/backend.py:186-204` (`_rc`).
- **Seam:** `pdffonts` output.
- **Blocked by:** P4.2.

### P4.6 `best` by measured extent (S, Q19)
- **Acceptance:**
  - `engine.legend.best` takes the legend box's size in axes fraction as an argument. mpl measures it from a drawn `Legend` (`get_window_extent`) before choosing, then places it.
  - Pages whose corner moves are listed in `changed.txt`.
- **Check:** `PYT tests/runner/test_engine_legend.py -k measured`.
- **Files:** `engine/legend.py`, `mpl/backend.py:597-628`.
- **Seam:** a page with a long label, whose old estimate was wrong.
- **Blocked by:** P4.3.

### P4.7 The copy, timed (S)
- **Acceptance:**
  - The copy is redrawn and re-measured. `times.txt` gains a row: drawing, stats, and bars apart, under the load named.
  - `changed.txt` lists every changed file with its step.
- **Check:** the scratch script's summary line.
- **Files:** scratch; `Notes.md` (what to read).
- **Seam:** the copy.
- **Blocked by:** P4.1–P4.6.

**⏸ Here:** the developer reads `changed.txt`'s pages.
