# 07 · Implementation method

One round. Paint is rebuilt for P1–P4: plot-only and safe (invariants), built alone and going light (`taskset -c 0-5 nice -n 10 heimdall make …/App_Paint.exe` or the Makefile target the implementer finds; **never** `make all`, which rebuilds the machine's apps). One concern a commit, the test failing first. Live doc: `docs/live/titles-fills.md`, affecting `plots-style`, `settings-style`, `settings-plot`, `plot-backends`.

### Step 1.1 · EPS and alpha, a probe (XS, no code)
- **Acceptance:** one page with a band at alpha 0.25, saved as EPS by Paint; what is drawn is recorded in the round's log, and becomes the key's note.
- **Blocked by:** none.

### Step 1.2 · `band_alpha`, `fill_alpha`, 0.25 in both backends (S; the commit that changes existing pages)
- **Acceptance:** both alpha sites in Paint and both in mpl read the style. mpl's reference PNGs are regenerated, and the commit's message says it changes every band's shade from 0.2 or 0.3 to 0.25.
- **Files:** `src/Apps/Paint/Draw.hh` (`:278`, `:295`), `src/Apps/Paint/Page.hh` (the style), `framework/plot/mpl/backend.py` (`:494`, `:524`), `framework/plot/mpl/backend.toml`, the style schema; regenerated `docs/reference/`.
- **Test seam:** `tests/integration/test_paint.py` (the page document carries the alpha; Paint draws it); mpl's PNG golden test.
- **Check:** `pytest tests/integration/test_paint.py tests/integration/test_plot_stage.py -q`
- **Blocked by:** 1.1.

### Step 2.1 · `fill` and `fill_colour` on the style and on looks (S)
- **Acceptance:** the keys validate where a look is accepted, and reach the page document per curve. `fill = "zero"` with `logy` is refused, naming `"axis"`.
- **Files:** `framework/runner/sweep.py` (`check_curve_style`, `:176`), `framework/runner/plot.py` (the curve's style at `:968`; the page check), the style schema.
- **Test seam:** `tests/runner/test_sweeps.py`, `tests/runner/test_plot.py`.
- **Check:** `pytest tests/runner/test_sweeps.py tests/runner/test_plot.py -q -k fill`
- **Blocked by:** 1.2.

### Step 2.2 · Paint and mpl draw the fill (M)
- **Acceptance:** a fixture page with `fill = "zero"` and one with `"axis"`, in both backends; a voided bin leaves a gap; the legend shows a box. A test compares the two backends' filled pixel regions coarsely (both shade the same bins), not their pixels exactly.
- **Files:** `src/Apps/Paint/Draw.hh`; `framework/plot/mpl/backend.py`.
- **Test seam:** `tests/integration/test_paint.py`; `tests/integration/test_plot_stage.py` for mpl.
- **Check:** `pytest tests/integration/test_paint.py tests/integration/test_plot_stage.py -q -k fill`
- **Blocked by:** 2.1.

### Step 3.1 · `fill_between`, resolved per page (S)
- **Acceptance:** two filters resolve to one curve each; zero or two matches is refused, and so are binnings that differ.
- **Files:** `framework/runner/plot.py` (where `reference` is resolved); the page key's schema.
- **Test seam:** `tests/runner/test_plot.py`.
- **Check:** `pytest tests/runner/test_plot.py -q -k fill_between`
- **Blocked by:** 2.1.

### Step 3.2 · Paint and mpl draw it, in the main frame and the ratio pad (M)
- **Acceptance:** a scale envelope page from two named curves, in both backends and both pads.
- **Files:** `Draw.hh`, `Page.hh`, `mpl/backend.py`.
- **Check:** `pytest tests/integration/test_paint.py tests/integration/test_plot_stage.py -q -k fill_between`
- **Blocked by:** 3.1, 2.2.

### Step 4.1 · `[plot.titles]` in the schema; the old keys refused and mapped on read (S)
- **Acceptance:** `[plot.titles]` validates and merges per set and figure; `title` under `[plot]`, a set or a figure is refused naming `titles.top_center`; `[cfgs.x] title` is accepted; an older plot document's `title` draws.
- **Files:** `framework/schema/run.toml` (`:984-1008`), `framework/runner/config.py` (the refusal), `framework/runner/plotdoc.py` (on read).
- **Test seam:** `tests/runner/test_config.py`, `tests/runner/test_plot.py`.
- **Check:** `pytest tests/runner/test_config.py tests/runner/test_plot.py -q -k titles`
- **Blocked by:** none.

### Step 4.2 · `heimdall migrate` rewrites them (S)
- **Acceptance:** a config with all three old keys, at every level, is rewritten into `titles` tables; a configuration's `title` is untouched; the fixture work dir's configs are migrated in the same commit (fixtures change with the test that needs them).
- **Files:** `framework/runner/migrate.py`; `tests/fixtures/work/configs/**`.
- **Test seam:** `tests/runner/test_migrate.py`.
- **Check:** `pytest tests/runner/test_migrate.py -q -k titles`
- **Blocked by:** 4.1.

### Step 4.3 · Paint and mpl draw the seven slots (M)
- **Acceptance:** a page with all seven set shows each where named in both backends; the right slots read top to bottom; none is cut; a page that sets only `top_center` is byte for byte what a `title` page was.
- **Files:** `src/Apps/Paint/Draw.hh` (`:566-570`, `:699-705`), `Page.hh`, `framework/plot/mpl/backend.py` (`:134`, `:588-600`), `mpl/backend.toml` (`text.side`).
- **Test seam:** `tests/integration/test_paint.py`; mpl's golden PNGs (one new page).
- **Check:** `pytest tests/integration/test_paint.py tests/integration/test_plot_stage.py -q -k titles`
- **Blocked by:** 4.1.

## The work dir

A real study's configs are not migrated by this round: the developer runs `heimdall migrate <A>/<E>` (a dry diff first; `--apply` writes) when they choose. The round's report names that command.
