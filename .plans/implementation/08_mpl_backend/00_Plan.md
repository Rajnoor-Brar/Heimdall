# Round 08: mpl draws as Paint does; one key, one meaning; palettes

Stage 3, for an agent that cannot ask. Source: [the restructure audit](../../audits/restructure/00_Index.md), file 05 (5.1, 5.2, 5.3 but secondary axes, 5.4) and 6.6 (the colours), with the issues I-162, I-47 and I-48 (its heat-map line). Written 2026-11-16 against `fc70439`. Rounds 04 and 07 change `plot.py` first, so each step names functions, and P1.1 re-reads the mpl backend at pickup. **Approved:** 2026-11-16 ([the index](../00_Index.md)). Built on the developer's order, after round 07's close.

## The gate

From the index:
- **Q5.1:** mpl is drawn from the page document and `base.toml`. mkhtml's look is the preset `heimdall:mkhtml`, **not** the default.
- **Q5.2:** all of 05's matplotlib rows now.
- **Q5.3:** secondary axes in both backends, later ([Postponed](Postponed.md)).
- **Q5.4:** `presets/palettes.toml`, with `distinct` the default.
- **The developer's word (2026-11-16):** mpl mimics mkhtml's look through default values, not through a handicapped backend.
- **G5:** the rewrite.
- **N8, as answered (2026-11-16):** a colour is `#rrggbb` in both backends, and a marker is a name in both. ROOT's colour names and marker numbers are rewritten, not kept. The developer added: "also look into supporting alpha value (rrggbbaa) where they make sense (in case of conflict, any explicit transparency settings would override)". So a drawn colour may be `#rrggbbaa`, and an explicit alpha key wins over a colour's alpha (P2.6). And (2026-11-23): "also curves themselves to be able to have alpha": a curve style's `alpha`, `curves.alpha` and `data.alpha` are explicit keys for a line, its error bars and markers (P2.6).
- **N9:** `axes.scale`'s `symlog` and `logit` are drawn by both backends, Paint through its transform, because the prompt says "either both support a key or option, or neither does". The audit's 5.3 row ("Paint: log and linear only") contradicts its own 5.2 rule, and N9 settles it for 5.2.

- **The developer's turn (2026-11-23), amending Q5.1:** "mpl doesn't have to match Paint's looks, have Paint match mpl/mkhtml's look". So **mkhtml's look is the default**, and Paint changes to draw it. The developer's answers:
  - mpl keeps the rewrite (drawn from the page document and the style, no `.plot` block), and `base.toml`'s defaults become mkhtml's values;
  - where the two differ in behaviour, a key, defaulting to mkhtml's: `curves.lines` (mkhtml's line-style cycle, which moves on when the palette wraps), `curves.x_bars` (a curve's bars span its bin), `legend.position = "auto"` (mkhtml's `legendDefaults` rule, the default); and the ratio pad on the reference's bins (YODA's `reshape` and `safeDiv`) in both, not a key;
  - today's Paint look stays as the preset `heimdall:root` (`framework/presets/root.toml`); the preset `heimdall:mkhtml` is dropped;
  - the font: Palatino, as mkhtml's, in both. Paint reads a Palatino through ROOT's font path (this machine has TeX Gyre Pagella and URW P052); mpl draws Pagella for text and math without LaTeX. PDF from Paint is tested first (P1.4);
  - the palette: `distinct` stays the default (Q5.4 stands), so the default look is mkhtml's but for its colours;
  - the round amends this plan, then stops at P1.5's ⏸.

## Found while planning (at `fc70439`)

- **mpl draws through mkhtml** (`framework/plot/mpl/backend.py`, 719 lines; `transforms.py`, 175):
  - a page's settings become a `.plot` block (`transforms._plot_block`), which rivet's `plot2yaml.get_plot_configs` reads back over the analyses' `.plot` files (`backend._inputs`, `:230-237`);
  - `backend._figure` makes the calls of YODA's `mkPlottingScript1D`, under YODA's `default.mplstyle` (`backend._style_file`) and its colour cycle (`:330`).
- **What mkhtml's model is used for** is mostly the page document's already:
  - `runner/labels.py`'s `labels_of(path)` reads an analysis's `.plot` blocks (`Title`, `XLabel`, `YLabel`, `LogX`, `LogY`, `RatioPlot`, …), and `plot.py` writes them into each page (`plot.py`, around `:1608-1622`), for Paint;
  - the numbers kept from YODA (`reshape`, `rebinTo`, `safeDiv`, `mkPlotFriendlyScatter`) are the data, and they stay.
- **mpl refuses 29 of `base.toml`'s 40 keys:**
  - `HONOURED` comes from `backend.toml`'s `[style] honoured`, and `OWN` is in `backend.py:60`;
  - `transforms.validate` refuses with the hint `"the mpl backend keeps rivet-mkhtml's look"`;
  - it also refuses `[plot].root_style` and a colour not `#rrggbb` (V67).
- **The style files:**
  - `base.toml`'s header says it is "rivet-mkhtml's look";
  - its palette is five colours;
  - `data.colour = "kBlack"` and `data.marker = 20` are ROOT's words;
  - `ratio.divisions = 512` is ROOT's encoding, and mpl honours it already;
  - Paint merges the layers itself and prints the merge with `Paint.exe PAGE.toml --dump-style` (`main.cc:18`).
- **Paint's sources** (`src/Apps/Paint/`, 1,890 lines):
  - corner titles beside an out-right legend are placed by `edgeRight = st.right + sideRoom` (`Draw.hh:787-790`), over the legend's column, where mpl anchors them to the frame (I-162);
  - heat maps use `gStyle->SetPalette(kBird)` (`Draw.hh:859`);
  - log axes are `SetLogx/y/z`;
  - `Transform.hh` holds pure functions over bins.
- **The colours in code:**
  - `plot/figures/document.py:23-35`: `INK`, `MUTED`, `GRID`, `SURFACE` and `SERIES`, and the bars' `ABOVE`, `BELOW`, `TOO_BIG` and `WILD`, which are **the developer's own choice, 2026-10-26**: moved, never changed;
  - `bars.py:246-247` (`LIGHT`, `DARK`, `NEUTRAL`, `WARM`) and `typeset.py:476` (`LOOK`'s accent);
  - `runner/house.py:569-574` (`STATE_STYLE`, `COUNT_STYLE`, the terminal's).
- **Alpha today:**
  - Paint turns a colour into a ROOT index (`Draw.hh:82-83`, `TColor::GetColor` for `#rrggbb`);
  - it sets an alpha only on fills and bands (`SetFillColorAlpha` at `:290`, `:306`, `:326`, `:343`, `:580`), and lines and markers have none (`SetLineColor`, `SetMarkerColor`, `:332-359`);
  - a curve's own `fillAlpha` below 0 means "the style's" (`Page.hh:30`);
  - the explicit alpha keys are `curves.band_alpha` and `curves.fill_alpha` (both 0.25 in `base.toml:36-37`), a style's `fill_alpha` (`run.toml:537-546`) and a `fill_between` entry's `alpha` (`:748-760`);
  - mpl passes `alpha=` beside `color=` (`backend.py:523-565`), and matplotlib's `alpha=` replaces a colour's own.
- **Building Paint:** Paint is plot-only, so rebuilding it is safe (`invariants.md`). It lands in `$HEIMDALL_APPS`, which is live and read by every checkout, so a Paint change is committed with its rebuild only after its tests pass.

## The execution map

| Phase | Verified when | Blocked by | Size |
|---|---|---|---|
| [P1 mpl from the page; mkhtml's look the default](P1_page.md) | one style merge; mpl drawn from the page, no `.plot` block; `base.toml` is mkhtml's look; Paint draws it, Palatino and the new keys included; the `heimdall:root` preset; ⏸ the developer's eye | round 07's close (adapted: built on today's code) | L |
| [P2 one key, one meaning](P2_one_meaning.md) | every `base.toml` key read by both backends (a test); band, corner titles, `best`, heat maps and line widths alike; one colour grammar with alpha, markers by name | P1 | L |
| [P3 matplotlib's rows](P3_rows.md) | background, aspect, ticks, scale (with symlog and logit), grid and the text sizes in both | P2 | M |
| [P4 palettes](P4_palettes.md) | `presets/palettes.toml`; `distinct` the default; the report's and the terminal's colours read it; no colour literal in `runner/` or `plot/` | P3 | M |
| [P5 the rewrite](P5_rewrite.md) | `logx/logy/logz`, ROOT colours and markers rewritten in the work dirs | P4 | S |
| [P6 the doc](P6_doc.md) | the live doc's last state; the suites | P5 | XS |

## How a step is done, the stop rule

As in [the index](../00_Index.md#how-a-step-is-done), with these:
- **A step that changes Paint** rebuilds it with `taskset -c 0-5 nice -n 10 heimdall build --framework src/Apps/Paint.exe` (round 05's `build TARGET`). Confirm the target name first with `make -C $HEIMDALL -n src/Apps/Paint.exe`. A C++ test is built alone, by its one target, `taskset -c 0-5 nice -n 10 heimdall build --framework tests/cxx/<test>.exe` (the Makefile's rule `tests/cxx/<X>.cc → $HEIMDALL_FORGE/tests/<X>.exe`; confirm the name with `make -n` first), and run from `$HEIMDALL_FORGE/tests/`. **Never** `build --framework --tests` or `build --framework` with no target: they make `all`, which can rebuild `App_Pythia` and `App_yd2rt` (ask first, `invariants.md`).
- **Every step that changes drawing** runs the slow drawing suites alone: `tests/integration/test_plot_stage.py`, `test_heimdall_plot.py`, `test_paint.py` and `test_paint_bins.py`.
- **Images for the developer** go to `$HEIMDALL/forge/scratch/08/<step>/` with an `index.html` laying them side by side. Never into a work dir.
- **The live doc** is `docs/live/mpl-backend.md` (`id: live-mpl-backend`, `affects: plots, plot-backends, plots-style, plots-curves, errand-file`, issues `I-162`, `I-47`).

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| The default look (amended 2026-11-23) | mkhtml's, in both backends; Paint changes to draw it; today's Paint look is the preset `heimdall:root` | the developer's turn, over Q5.1's first answer |
| One style merge | `plot.style_of(page_document) -> dict`: `base.toml` under the layers in Paint's order (`root_style`, `[plot.style]`, the figure's style). Paint keeps its own merge, and a test proves the two agree (`--dump-style`) | mpl must read exactly what Paint reads |
| `[plot].root_style` with mpl | read by mpl too, as a layer | one key, one meaning |
| ~~mkhtml's look as a preset~~ | dropped (2026-11-23): mkhtml's look is the default | the developer's turn |
| `base.toml`'s default look | mkhtml's values from YODA's `default.mplstyle` and mkhtml's rules, each with its source in a comment, with `curves.palette = "distinct"` (P4). Its header says "Heimdall's base style: rivet-mkhtml's look" | the developer's turn; Q5.4 stands |
| Today's Paint look | the preset `heimdall:root`: `base.toml`'s values at `0b39f5e`, with `curves.lines = ["solid"]`, `curves.x_bars = false`, `legend.position = "top-right"`, `page.font = "serif"` | the developer's answer |
| The font | `page.font = "palatino"`, the default: mpl draws TeX Gyre Pagella (text and `mathtext.fontset = "custom"`), Paint loads the same through ROOT's font path. No `text.usetex` | the developer's answer: Palatino in both, ROOT through an installed font |
| mkhtml's line styles | `curves.lines = ["solid", "dashed", "dashdot", "dotted"]`: a curve without its own line takes the palette's colour in turn and this list's style, moving on each time the palette wraps (`LineProperties`) | the developer's answer |
| A curve's x bars | `curves.x_bars = true`: its error bars span its bin, as mkhtml's | the developer's answer |
| The legend's default place | `legend.position = "auto"`: mkhtml's `legendDefaults` rule over the first curve drawn, resolved by the runner into a corner or [x, y] before the page is written, so both backends place it alike | the developer's answer; as `best` (P2.3) |
| The ratio pad's numbers | in both, each curve over the reference on the reference's bins by YODA's `reshape` (inverse relative variance) and `safeDiv`; Paint computes the same | the developer's answer; one meaning |
| `legend.position = "best"` | resolved by the runner, for both, before the page is written: the named corner whose legend box covers the fewest curve points in frame coordinates, ties to `top-right` | one rule, one implementation; Paint has no `best` |
| Corner titles beside an outside legend | anchored to the frame in both (Paint changes) | `base.toml` says they sit "just above the frame's corners" |
| Heat maps | mpl draws them (`pcolormesh`, the page's `ZLabel` and log z), and both use `heat.map`, default `"viridis"`, choices `"viridis"` and `"cividis"` (ROOT `kViridis` and `kCividis`, matplotlib's own) | I-48's line; one meaning |
| A colour | `#rrggbb` or `#rrggbbaa` in both, for every drawn colour (N8) | one grammar, with the developer's alpha |
| A colour's alpha against an alpha key | the first of: the most specific explicit alpha key (a style's `fill_alpha`, a `fill_between` entry's `alpha`, then `curves.fill_alpha` or `band_alpha` set above `base.toml`); the colour's `aa`; `base.toml`'s default (1 for lines, markers, background). The runner resolves it into the page, and Paint draws what the page says (P2.6) | the developer's word: an explicit transparency setting overrides. A default nobody set is not explicit, or a colour's alpha would never show in a fill |
| Alpha in `palettes.toml` and `[report]` | opaque `#rrggbb` only | the palettes' scores are of opaque colours; the report's colours are the developer's choice of 2026-10-26, and are not drawn by a backend |
| A marker | a name in both: `circle`, `square`, `triangle-up`, `triangle-down`, `diamond`, `cross`, `star`, `open-circle`, `open-square`, `open-triangle-up`. One table `plot/markers.toml` gives each its ROOT number and matplotlib marker, and Paint reads the ROOT number from the page, which the runner writes (N8) | one grammar; Paint's C++ needs no name table |
| `[plot] logx`, `logy`, `logz` | replaced by the style key `axes.scale = { x = …, y = …, z = … }`, each `linear`, `log`, `symlog` or `logit`. An analysis's `.plot` `LogX`/`LogY`/`LogZ` is the default where the style says nothing | 5.3; the rewrite (P5) moves the old keys |
| `ratio.divisions` | kept: both backends read it today | it is already one meaning |
| Palettes' colours | as P4.1's table, checked by its test's numbers | chosen here, as 5.4 asks of a design; the sources are references |

## Always / Never

- **Always:** draw the before images from the round's starting commit (a `git worktree` under `forge/scratch/08/before/`) before P1.2 changes anything.
- **Never:**
  - change `document.py`'s bar colours, which are the developer's;
  - rebuild an app other than Paint;
  - change a number YODA computes (`rebinTo`, `safeDiv`): a ratio drawn after this round has the same values as before (P1.3's check).

## Progress

| Phase | Status |
|---|---|
| P1 | P1.1 `0b39f5e`; P1.2 `dd82868`; P1.3 `8c861e3`; P1.4 `fb038c0`; P1.5 `421616b`, then `c9118f3` (auto legend centred by drawn width) and `13259a0` (ratio title centred). **P1.5's eye passed** (2026-11-24): the differences are kept as tool signatures. Padding answered and done in `8cec79e` (Implementation_Notes, 2026-11-24). Next: P2, re-checked against the code first. |
| P2 | P2.1 `ce462c3`; P2.2 and P2.3 `688b180` (line widths in points, `axes.frame_width`, Paint's own axes; corner titles on the frame, `best` by Paint); P2.4 `f51fc1f` (mpl heat maps, `heat.map`); P2.5 `100360d` (one colour grammar, markers by name); P2.6 `0ed2f41` (alpha by one rule; full suite 2905 passed, then the 3 stale-generated and test fixes rerun green). |
| P3 | P3.1 `d55ed48` (`page.background`, `page.aspect`; drawing suites 1158 passed, then the live doc split under its cap); P3.2 `e73dd07` (`axes.ticks`, `axes.grid`; drawing suites 1176 passed); P3.3 `703c6ae` (`axes.scale` with symlog and logit; suite 2773 passed). Then `b3be88a`: test_plot_stage.py leaves the report out unless marked `report` (the suite 11 min 54 s → 5 min 49 s, the developer's ask). Next: P4.1, its file at `framework/plot/palettes.toml` (framework/presets/*.toml are `heimdall:` presets). |
| P4 | P4.1, P4.2 `1779e34` (palettes as data, `distinct` the default, read by both backends). P4.3 (report, grid and terminal colours in `palettes.toml`, one loader; suite 2790 passed and the rank-table row, added on the developer's word). Then P5.1, to its ⏸. |
| P5 | P5.1: nothing to rewrite in the 3 work dirs (the seam passed); `plot RUN --plan` found to write missing plot documents (42 new files in work dir 1, Implementation_Issues). |
| P6 | P6.1: the live doc's decisions V385–V392; fast 2791 passed, slow 179 passed. Round 08 built; next its review by another session (stage 4), then its close. |

## The ledger

| Audit item | Step |
|---|---|
| 05 5.1 mpl drawn from the page document and `base.toml`; no `.plot` block | P1.1–P1.3 |
| 05 5.1 mkhtml's look the default (amended) | P1.3, P1.4 |
| 05 5.1 today's Paint look kept: `heimdall:root` | P1.5 |
| 05 5.1 `honoured` and `OWN` deleted | P1.3 |
| 05 5.1 check: by eye, the developer's | P1.5 ⏸ |
| 05 5.2 every key read by both (a test) | P2.1 |
| 05 5.2 `curves.errors = "band"` (I-162) | P2.2 |
| 05 5.2 corner titles' anchor (I-162) | P2.3 |
| 05 5.2 `legend.position = "best"` mpl-only | P2.3 |
| 05 5.2 heat maps Paint-only (I-48) | P2.4 |
| 05 5.2 one colour grammar, markers by name (N8) | P2.5 |
| 05 5.2 alpha in a colour, explicit alpha keys win (N8, as answered) | P2.6 |
| 05 5.3 dpi, page size, ratio heights, `titles_at_ends`, font sizes | P1.2, P1.3 (read by mpl) and P2.1 (tested) |
| 05 5.3 background and transparency | P3.1 |
| 05 5.3 the main frame's aspect | P3.1 |
| 05 5.3 tick density | P3.2 |
| 05 5.3 symlog, logit (N9) | P3.3 |
| 05 5.3 grids | P3.2 |
| 05 5.3 secondary axes | [Postponed](Postponed.md) (Q5.3) |
| 05 5.4 palettes | P4.1, P4.2 |
| 06 6.6 the colours: `palettes.toml` and a `[terminal]` table; no colour literal | P4.3 |
| I-47 Paint's PDF line widths | P2.2 |
| I-48 the heat-map line | P2.4 (its other lines, "scan x must be numeric" and "sheets have no shared title or legend", are not the backends': they stay in `Issues.md`) |
| I-162 | P2.2, P2.3 |
