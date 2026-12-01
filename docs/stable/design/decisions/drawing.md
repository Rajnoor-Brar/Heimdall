---
id: decisions-drawing
summary: why pages are drawn as they are: the backends there were, Paint and its retirement, one drawer and one style, the engine's port
---

# Decisions: drawing

The full account of each before V400 is at tag `docs/pre-rebuild`, in `docs/07_Record.md`. What a page holds and how sets choose it: [decisions-plots](plots.md).

- **V10** YODA plotting was `rivet-mkhtml`. Superseded for new pages by V71; the backend is gone (V260).
- **V27** Paint looks like rivet-mkhtml by default, and its style is TOML.
- **V28** (gone, V260) `backend = "both"`: one run draws both backends from the same page configs.
- **V48** The yoda backend's ratio window is Paint's.
- **V50** The yoda legend title follows `text.header`.
- **V64** Paint draws many pages in one process, starting ROOT once per batch. Superseded by V474.
- **V70** Paint's pages get an index: a section per cell.
- **V71** The mpl backend draws mkhtml's pages in-process, from mkhtml's own library.
- **V220** Overflow marks past an explicit `y_range`; the yoda backend labelled deprecated.
- **V260** The yoda backend and `both` are gone: a file naming them is refused and `migrate` rewrites it. mpl owns the transforms it borrowed; the YODA library stays. Supersedes V28 and V220's label.
- **V364** One opacity for every band, `curves.band_alpha`, 0.25 in both backends: the two had drawn the same band three ways.
- **V385** Both backends draw one style, `base.toml` with the layers over it, and a key means the same in each (`test_one_meaning.py`). A difference left is a tool's signature, not a meaning. Superseded by V474.
- **V386** mkhtml's look is the default in both backends (the developer, 2026-11-23); `heimdall:root` gives back Paint's look before it.
- **V387** A colour is `#rrggbb`, or `#rrggbbaa` with an alpha, in every key and in both backends; an explicit alpha key wins over a colour's alpha, which wins over `base.toml`'s default. ROOT's names and numbers are gone.
- **V388** A marker is a name from `src/Apps/Paint/markers.toml`, which gives each backend its own form; a ROOT marker number is gone. Superseded by V474.
- **V389** Every colour drawn is data in `framework/plot/palettes.toml`, read by one loader: the curves' palettes (`distinct` the default, scored for contrast and colour-blindness by `test_palettes.py`), the grid's, the report's and the terminal's. A palette served past its end says so.
- **V390** An axis's scale is `axes.<a>.scale` (linear, log, symlog, logit, or `auto`: the `.plot`'s own flag); `[plot] logx`, `logy` and `logz` are gone. Paint draws the axes ROOT cannot itself.
- **V391** A width is in points in every format of both backends.
- **V392** The ratio pad lays a curve on the reference's bins by the mean weighted by each bin's inverse relative variance, in both backends; the statistics keep their width-weighted integral.
- **V469** mpl's pool is bounded by the process's affinity, not the machine's cores, and by `[plot] workers` (default 4), so a drawing started light stays light. Gave up: idle cores outside the affinity.
- **V470** The engine ports Paint, numbers and all; a number that changes is a later choice, never a porting slip. Its sums stay sequential, so its answers equal Paint's, not within a tolerance. Gave up: numpy's vectorised sums.
- **V471** A non-finite number in `ranges.json` is `null`, where Paint printed `-nan`, which no JSON reader takes.
- **V472** mpl's ratio window is Paint's: each curve's ratio over the reference on the reference's bins (weighted), not the reference over itself nor matching edges only, which could cut a curve off.
- **V473** mpl became the default drawer, and nothing was converted to ROOT unless Paint drew. Superseded by V474.
- **V474** One drawer: `[plot] backend` is retired as an ordinary unknown key, not a warning or a migration, and Paint is deleted; ROOT stays in the stack, read by uproot where a file is ROOT's. Gave up: Paint's look, but for `heimdall:root`'s values.
- **V475** The backend level leaves the page tree (`plots/<set>/…`); an older drawing's `root/` and `mpl/` stay, listed by `clean`, never moved or removed by a drawing.
- **V476** A page's document is the engine's and mpl's alone: YODA names and LaTeX labels, written as held; a reader of an older one may find Paint's `object`. Gave up: the ROOT names an older tool read.
