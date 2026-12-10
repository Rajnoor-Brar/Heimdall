# 01 · Coupling to plot sets

## C1

**The unit of statistics is the plot page; statistics exist only through plot sets.** · P1 · confirmed

- `measure.measured` (`measure.py:129-158`) is `[plot]` with five page keys of `[stats]` over it (`STATS_PAGE_KEYS`, `:125`) and `draw` set to the sets measured; `measure._measure` then builds page documents with the plot's machinery (`plot_pages.pages(…, documents="stats")`, `:177`) and groups them by `(page.root, page.set)` (`:196`).
- `statstable.write_set` makes rows page by page (`statstable.py:298`): `(page, cell, object, curve)` is the row's key (`table.py:72-74`).
- A plot set is shaped for the eye: `totality` picks the curve axis with 4–7 values (plots-sets § totality), `split` caps a page at N curves, `where` narrows. Each of these shapes what is ranked.

**A user sees:** to rank 200 points against each other they must draw a set that holds them, and its ranking is shaped by choices made for legibility. To rank by a quantity no plot set pages, they must invent a plot set.
**Closed when:** a statistics set is declared with no plot set, measured, ranked, and its numbers are identical whatever plot sets exist.

## C2

**A curve's x span is the union of its page-mates' filled bins.** · P1 · confirmed

`page.py:408-413`: `every` is every curve, every band member and the data; `ranges.auto(every, pad)` (`ranges.py:31-41`) takes the lowest first-filled and highest last-filled bin over all of them, then the gutter. The statistics are summed over that span (`page.py:448`, `engine/stats.py:43-60`). With data on the page the compared bins are the data's inside the span, so a curve whose page-mate fills a longer tail is compared on more of the data's bins.

**A user sees:** one point's χ², tilt and loss differ between `totality` and a named set, by nothing but who else is drawn. With `auto_range` off (`ranges.full`) the span is the union of every series' full range: smaller, still the page's.
**Closed when:** a test draws one (point, object) on two pages with different company and gets byte-identical metric values.

## C3

**Without data the reference is the page's first curve, named by its label.** · P1 · confirmed · overlaps I-155

`page.py:446`: `reference = data if data is not None else curves[0]`; `page.py:375` the same for `normalise = "reference"`. `table.py:68` writes the reference column as the data's label or the first curve's label. `[stats].reference` as a filter moves a point first in every set (`measure.py:148-157`), so it holds only where the filter matches a point on that page; otherwise each page's first curve, by the set's curve order, is the reference.

**A user sees:** on a generator-vs-generator study, a reference chosen by curve order; and (I-155) two cells against different data with the same label ranked as one.
**Closed when:** a reference is resolved per object from a declared rule, written as an identity (its YODA path and object, or a bins hash), never by position.

## C4

**Pool metrics and pool costs pool over the page.** · P2 · confirmed

- `table.py:109`: `metrics.evaluate(name, curves[i], pool=curves)`: the pool is the page's curves. `consensus_dev` (`metrics.py:552-570`) takes the median of that pool.
- `ranking._cost_column` (`ranking.py:286-312`) normalises `median`, `mad`, `minmax` over one page's observations.

**A user sees:** splitting a page in two (`split = 8`) moves every pool-dependent number; the pool is whatever fitted on a page.
**Closed when:** a pool is a declared ensemble (the statistics set's points on that object), named in the method record.

## C5

**`curves.stack` reaches the measurement.** · P2 · confirmed

`page.py:397-403` replaces each curve by the cumulative sum before `statistics` (`:448`). `STATS_PAGE_KEYS` (`measure.py:125`) has no `stack`, so `[stats]` cannot turn it off. Band envelopes (`:386-395`) also replace a banded curve by its envelope's centre before measuring.

**A user sees:** a stacked figure's points scored on their running sums. Unlikely today (stack is set per figure), certain once a set stacks.
**Closed when:** the measurement takes no drawing transform but those its lens names.

## C6

**A ranking a plot set.** · P2 · confirmed · overlaps I-155

`statstable.write_set` ranks a set's rows alone (`statstable.py:307`). `ranking._flat` (`ranking.py:725-734`) bands the leaderboard by cell unless every cell has the same (object, reference label). A Run has as many leaderboards as measured sets, none over every point unless a set holds them all.

**A user sees:** "the best point" depends on which set's summary they read; a cell split by `split` or by a page filter ranks within itself.
**Closed when:** a ranking is over a declared selection of points, with banding only where declared (`within`).

## C7

**A point in two cells of one set ranks twice.** · P2 · plausible

`pages = [{ beam_e = "all" }, { beam_p = "all" }]` (plots-sets § Named sets) puts each point in one cell of each filter. `ranking.rank` groups by `(cell, point)` (`ranking.py:522-524`), so the point is two `PointLoss`es; when the cells share objects and reference the leaderboard is flat and holds it twice.
**Closed when:** a probe on the fixture work dir with such a set shows it, or shows it cannot happen; either way the new model keys a point once.

## C8

**One (point, object) is measured once for every set that holds it.** · P2 · confirmed, cost not measured

Each set's pages are built and read by the engine (`plot._computed(todo)`, `measure.py:184`), and a point drawn in `totality` and three named sets is loaded, aligned, normalised and compared four times, to possibly four different answers (C2). The stamp (`statstable.stamp_of`, `:52-75`) is a set's: one new point re-measures every set holding it, bar graphs and summary included.
**Closed when:** measurements are keyed by (point, object, lens, reference) and made once; a new point measures only itself.
