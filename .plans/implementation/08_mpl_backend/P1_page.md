# P1: mpl drawn from the page

Verified when:
- the mpl backend reads the page document and one merged style, as Paint does;
- no `.plot` block, `get_plot_configs` or `mkPlottingScript` is left;
- `base.toml`'s defaults are mkhtml's look, and Paint draws it;
- today's Paint look is the preset `heimdall:root`;
- the developer has looked.

**Amended 2026-11-23** (the developer's turn, [00_Plan.md](00_Plan.md#the-gate)): mkhtml's look is the default and Paint follows it. The old P1.2 and P1.3 are one step (P1.2), and the old P1.4 (a `heimdall:mkhtml` preset) is replaced by P1.3–P1.5.

## P1.1 One style merge · S
- **Acceptance:**
  - `plot.style_of(page: dict, layers: list[dict]) -> dict` returns `src/Apps/Paint/base.toml`, with each layer laid over it key by key in Paint's order:
    1. `[plot].root_style`'s file;
    2. `[plot.style]`;
    3. the figure's `style`;
  - a key not in `base.toml` is refused, as Paint refuses it;
  - each page the runner writes for mpl carries the merged style, or the backend calls `style_of` once a page.
- **Files:** `framework/runner/plot.py`, new `tests/integration/test_style_merge.py` (slow: it runs Paint).
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q -m slow tests/integration/test_style_merge.py`.
- **Seam:** for every page a fixture Run's drawing writes (planned in scratch, `plot --plan` and the page documents), `style_of` equals the TOML that `Paint.exe <page> --dump-style` prints.
- **Blocked by:** round 07's close.
- **Log:** 2026-11-23, `0b39f5e`. Pages already carried the merged style (`Page.style`); the merge is named `style_of(*layers, base=None)`, and the slow test is `test_each_pages_style_is_what_paint_merges` in `tests/integration/test_plot_stage.py`, beside the fixture Run it needs (not a new file).

## P1.2 mpl drawn from the page and the style · L
- **The before images, first:** done 2026-11-23 from `0b39f5e` (a worktree, removed): `forge/scratch/08/before/root/`, `before/mpl/` and `before/ratios.json` (each mpl page's ratio-pad values, from the `errorbar` calls on the pad).
- **Acceptance:**
  - `backend._page`, `_figure`, `_curves` and `_legend` draw from the page document and `page.style`: `page.size`, `page.dpi`, `page.font`, `page.margins`, `text.*`, `curves.*`, `data.*`, `axes.*`, `legend.*`, `ratio.*`, as Paint reads each;
  - the curves are the page's in its order; a curve's own colour, line and width, else the palette in turn; the reference's marker by ROOT number (a table until P2.5);
  - the YODA numbers stay: `mkPlotFriendlyScatter`, `reshape`, `safeDiv`;
  - `transforms.axis_limits(page)` gives Paint's ranges, an axis left to the tool `(None, None)`;
  - deleted: `transforms._plot_block`, the `.mpl.plot` file, `get_plot_configs`, the `mkPlottingScript1D` calls, YODA's `default.mplstyle` as a base, `backend.toml`, `HONOURED`, `OWN`, and `validate`'s refusals of style keys and of `root_style`. `validate` keeps the colours matplotlib cannot draw, and checks a layer's palette and `data.colour` too.
- **Files:** `framework/plot/mpl/backend.py`, `transforms.py`, `backend.toml` (deleted), `tests/runner/test_plot.py`, `tests/integration/test_paint.py` (its handoff test reads `axis_limits`), `tests/integration/test_plot_stage.py`, `docs/live/mpl-backend.md`.
- **Check:**
  - `grep -rn "LegendAlign\|get_plot_configs\|mkPlottingScript\|_plot_block\|HONOURED\|default.mplstyle" framework/plot/ framework/runner/` prints nothing;
  - `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py`;
  - the slow drawing suites alone;
  - the ratio check: the fixture Run's ratio-pad values equal `before/ratios.json` to 7 digits.
- **Seam:** `test_plot_stage.py`: a page with `page.size = [3, 2]` and `page.dpi = 100` drawn by mpl is a PNG of 300 × 200 pixels.
- **Blocked by:** P1.1.
- **Log:** 2026-11-23, `dd82868`. Built on today's code (round 07 not closed; nothing of it was needed). The ratio check: 34 pages, every ratio-pad value equal to `before/ratios.json` to 7 digits. The drawing suites: 131 passed; the 3 that failed were fixed and rerun (a title of one space kept its room; an envelope's ratio band is a fill per run of bins, as Paint's). `labels._plot_blocks` stays: it reads an analysis's `.plot` labels for the page document, not mkhtml's settings. Two schema notes said mkhtml's (`[plot].backend`, `formats`), fixed at the source. The curve labels are now the page's as written (mkhtml's `extractOptionString` suffix is gone), and a curve's main-frame bins are its own (mkhtml drew them on the first curve's).

## P1.3 `base.toml` is mkhtml's look; mpl draws its new keys · M
- **Acceptance:**
  - `src/Apps/Paint/base.toml`'s values become YODA's `default.mplstyle`'s and mkhtml's, each with its source in a comment: `page.margins` (`figure.subplot.*`: left 0.125, right 0.032, top 0.066, bottom 0.092), `text.*` (`axes.labelsize` 10, `xtick.labelsize` 8, `legend.fontsize` 10), `curves.width` 0.8, `axes.tick_length` 9 (minor 4.5: half, against mkhtml's 4, noted), `data.marker_size` 2.5 (`lines.markersize`), `legend.spacing` 1.2 (`labelspacing` 0.2), `ratio.heights` [2, 1] (6:3). `curves.palette` stays until P4 makes it `distinct`. The header says "Heimdall's base style: rivet-mkhtml's look";
  - new keys, read by mpl here and by Paint in P1.4: `page.font = "palatino"` (a new choice beside serif, sans and mono), `curves.lines = ["solid", "dashed", "dashdot", "dotted"]`, `curves.x_bars = true`, `legend.position = "auto"` (a new choice);
  - `legend.position = "auto"` is resolved by `runner/plot.py` before the page is written, by mkhtml's `legendDefaults` rule over the first curve drawn (the reference where there is one), into a named corner or `[x, y]`, so Paint never sees `auto`;
  - mpl: `palatino` draws TeX Gyre Pagella for the text and `mathtext.fontset = "custom"` with Pagella for math; `curves.lines` as `LineProperties` cycles it (the style moves on when the palette wraps); `curves.x_bars` gives a curve's bars the bin's width;
  - `check_style` takes the new keys; `test_a_page_style_merges_over_the_base_and_is_checked` (`test_paint.py`) still passes.
- **Files:** `src/Apps/Paint/base.toml`, `framework/runner/plot.py` (`auto`), `framework/plot/mpl/backend.py`, `tests/runner/test_plot.py`, `docs/live/mpl-backend.md`; `docs/reference/` regenerated.
- **Check:** `(cd framework && python3 -m runner.docs)`; `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_plot.py`; the slow drawing suites alone (Paint is not yet changed: a page naming a new key draws as Paint drew it, P1.4 changes that).
- **Seam:** a unit test of the `auto` rule against `yoda.plotting.utils.legendDefaults` on three curves (falling, rising, flat); `_pens` over six curves with the base style gives five solid lines, then a dashed one.
- **Blocked by:** P1.2.
- **Log:** 2026-11-23, `8c861e3`. `page.font = "palatino"` and `legend.position = "auto"` stay out of `base.toml` until P1.4's Paint reads them, and `auto` moves to Paint (Implementation_Notes). The drawing suites: 714 passed; one failed and was fixed: `vertical_lines` in `test_paint.py` filtered for `stroke-width="4"`, the old 1.0 pt at 300 dpi; it now follows `base.toml`'s width, then passed alone. A first run was spoiled by a second pytest session started beside it (the shared basetemp); it was stopped and rerun alone.

## P1.4 Paint draws mkhtml's look · L (Paint is rebuilt)
- **Acceptance:**
  - **The font, first:** a spike, `forge/scratch/08/P1.4/font/`: Paint's `Look` loads TeX Gyre Pagella (`/usr/share/texmf/fonts/opentype/public/tex-gyre/`, or URW P052) through ROOT's font path for `page.font = "palatino"`, and a page is drawn to PNG and PDF. If the PDF's text is not Palatino (`pdffonts`), stop there: write the finding and the options to `Implementation_Issues.md` and Progress, and wait;
  - `curves.lines`, `curves.x_bars`: Paint's `pens` cycles the lines as mkhtml does; a curve's bars span its bin when `x_bars`;
  - the ratio pad: Paint computes each curve over the reference on the reference's bins as YODA's `reshape` does (inverse relative variance), and the fixture's Paint ratio values equal mpl's to 7 digits (read from `--dump-ranges` or a new `--dump-ratio`);
  - the margins, sizes and ticks of `base.toml` drawn as Paint reads them already;
  - Paint rebuilt with `taskset -c 0-5 nice -n 10 heimdall build --framework src/Apps/Paint.exe` (target confirmed with `make -n` first), committed with its sources only after its tests pass.
- **Files:** `src/Apps/Paint/Style.hh`, `Draw.hh`, `Transform.hh`, `main.cc` (if a dump is added), `tests/integration/test_paint.py`, `test_paint_bins.py`, `docs/live/mpl-backend.md`.
- **Check:** the slow drawing suites alone; the ratio comparison.
- **Seam:** `test_paint.py`: a page of six curves draws five solid and one dashed line (the SVG's dash arrays); a curve's bar spans its bin; the ratio values match mpl's.
- **Blocked by:** P1.3.
- **Log:** 2026-11-23, `fb038c0`. The font spike stopped as the plan said (ROOT's PDF, EPS and SVG name only Times; Implementation_Issues); the developer chose (a), renaming and embedding by gs. The ratio rule is the developer's answer too: the correct weighted mean, not YODA's `rebinTo` with its double count (Implementation_Notes). `auto` is chosen in `main.cc` and drawn at nine places; `--dump-ratio` is its own flag; Paint rebuilt five times, `heimdall build --framework src/Apps/Paint.exe` (target confirmed with `make -n`). Tests: `test_paint_cycles_mkhtmls_line_styles_and_spans_a_curves_bars` (fails with `x_bars` off, checked), `test_an_auto_legend_is_where_mkhtmls_rule_puts_it` (falling, rising, flat, peaked: top-right, top-left, top-center, center, each YODA's), `test_paints_ratio_is_mpls_on_merged_bins`, `test_a_palatino_pdf_embeds_palatino`, `test_mpl_puts_an_auto_legend_where_paint_chose`. The drawing suites: 917 passed, 3 failed and fixed (a test naming the old legend default; mpl's turned titles' ink column at 4 px for Palatino's descender where it allowed 3), rerun: passed. The fixture's ratios: Paint's (`--dump-ratio`) equal mpl's on all 1908 values; mpl's equal `before/ratios.json` but for the first two bins of `em/d01` and `ep/d01`, where finer curve bins merge (the double count gone).

## P1.5 The preset `heimdall:root`; the developer's eye · S (⏸)
- **Acceptance:** `framework/presets/root.toml` holds a `[plot.style]` of today's Paint look: `base.toml`'s values at `0b39f5e`, with `curves.lines = ["solid"]`, `curves.x_bars = false`, `legend.position = "top-right"`, `page.font = "serif"`. It is a preset like `heimdall:default`, named in `[file] presets`.
- **Files:** new `framework/presets/root.toml`, `tests/runner/test_layers.py`.
- **Check:** `taskset -c 0-5 nice -n 10 python -m pytest -q tests/runner/test_layers.py`.
- **Seam:** beside `test_a_heimdall_name_imports_one_of_heimdall_s_presets_and_an_unknown_one_is_refused`: a file with `presets = ["heimdall:default", "heimdall:root"]` loads, its `[plot.style]` holds the preset's `curves.lines`, and a key the file sets wins.
- **Log:** 2026-11-23, `421616b`. The preset holds only the keys that differ from today's `base.toml`. The test is `test_heimdall_root_gives_back_paints_look_before_round_08` in `test_layers.py`. Drawn: `forge/scratch/08/P1.5/index.html` (34 pages × before mpl, before Paint, mpl, Paint, Paint with `heimdall:root`).
- **⏸ The developer's eye:** the fixture Run drawn into `forge/scratch/08/P1.5/`: `before/mpl`, `before/root`, today's mpl, today's Paint, and Paint with `heimdall:root`, five in a row per page in `index.html`. Write the state to Progress, and stop. The developer says whether Paint matches mpl closely enough, and whether `heimdall:root` gives back the old pages.
- **Blocked by:** P1.4.
