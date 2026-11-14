---
id: live-derived-axes
summary: "[plot.derived]: an axis cut from the parts of a quantity's list values, built when a plot document is loaded"
affects: plots-sets, settings-plot
---

**Now holds:** `[plot.derived.<name>]` makes a plot-time quantity out of another whose values are lists:

```toml
[plot.derived.beam_e]
from  = "energies"     # a quantity whose values are lists
part  = 1              # which element of each, from 0: the part's meaning is the quantity's own
tag   = "e_{:02d}"     # Python's format of the part; left out, the part as text
label = "$E_e$ = {} GeV"   # left out, "<name> = <part>"
```

Its values are the distinct parts of the source's values, in the order they first appear. Each member that has the source gets the index of its value's part; a member without the source has none. It is built by `plotdoc.with_derived` when a plot document is loaded (`plotdoc.load`, a single Run's and the Runs together), and it is a `Quantity` whose `derived_from` names its source. It is in no identity and no `[members]` or `[axes]` table. As a key of `[plot]` it is written into the Run's plot document and carried by `--style-sync`.

**Refused** at plan time (`plot.validate`, which a run calls before it plans) and at load (`derived.axes`, a module of rank 1), each refusal naming the source and the value by its tag:
- a name that is already a quantity's;
- a `from` that is no quantity;
- a value that is not a list, or whose list is too short for `part`;
- a `tag` or `label` format that fails on a part (`{:02d}` on `27.5`);
- two parts whose tags format the same;
- a key other than `from`, `part`, `tag` and `label`, and a `part` that is not a whole number from 0.

**In a set,** a derived axis is named as a quantity is, in `pages`, `curves` and `reference`: `pages = { beam_e = "all" }, curves = { beam_p = "all" }` makes a page per `beam_e` value. A set that names a derived axis names its source too, so the source does not page by itself (`sweep.set_cells`, `sweep.derived_sources`). When a source varies among a page's curves and the set names some of its derived axes, the curves are labelled by those of its derived axes that vary on the page, not by the source (`sweep.derived_shown`); with none varying, by the source. At plan time (`plot.check_figures`), the set's filters are checked against the derived axes built from the config's `[plot]`, each point's index found from its source's value. A derived set draws, file for file, the pages that explicit sets of its values draw (their curves the source's values with that part), but for their folder: `plots/<set>/root/<cell>/` against `plots/<set>/root/`.

**`where`**, a set's key: a filter, `where = { pdf = "X", generator = "py8" }`, that keeps the points it matches before `pages` and does nothing else: no page per value, nothing in a cell's name, and its quantities do not page by themselves (`SetSpec.held`). A set of `where` alone draws its points, its curves by what varies. A quantity in `where` and in `pages`, `curves` or `merge` is refused: "a quantity has one role in a set". A one-valued `pages` filter still names the cell; `where` is the form that does not.

**A list of `pages`**, `pages = [{ beam_e = "all" }, { beam_p = "all" }]`: each filter makes its cells in turn, as a set of that filter alone would (`SetSpec.page_groups`); the set's cells are the union, in order, a cell never made twice. With `curves` left out, a cell's curves are its points, labelled by what varies among them (on `e18`, `beam_p`). `"none"` in the list is refused.

**`heimdall plot … --plan`** names a set's derived axes and their sources once, on the set's line: `set by_beam ([plot]): 4 page cell(s), 8 curve(s), from [plot.derived] beam_e (energies, part 1) and beam_p (energies, part 0)`; its cells and their curves are listed as any cells.

**Short figures stay inline.** A Run's plot document writes a figure on one line under `[plot.figures]`, `d01 = { objects = ["d01-x01-y01"], y_range = [0, 1000] }`, when that line is `plotdoc.INLINE_WIDTH` (100) characters at most; a longer one gets its own `[plot.figures.<name>]` block, as before. The writer cannot see how the config wrote it (TOML's reader keeps no layout), so the width alone decides. A document read and written back is the same text.

**Refused in `[ranking].by`** (the errand's, a set's own, `heimdall rank --by`): `<name> is a derived axis; marginals take quantities (<from>)` (`derived.refuse_in_by`). It is checked at plan time (`plot.validate`), where a drawing ranks a set (`statstable.ranking_of`) and where `heimdall rank` reads a table's settings (`rankcmd.settings_for`, with the Run's `[plot.derived]`).

`--style-sync` checks the config's sets against the config's derived axes, not the document's.

A Run's plot document writes `[plot.derived]` as a table of its own, an axis a line.

**No longer holds:** a swept quantity a set does not name always pages by itself (a derived axis's source does not); a set's `pages` is one filter; a figure in a Run's plot document always has a block of its own.

**Decisions:**
- **V356** A derived axis is a quantity of the loaded document, built at load, never written into `[quantities]` or `[members]`: a document stays what its run wrote.
- **V357** Its values are the distinct parts in first-appearance order; its tag and label are Python formats of the part, defaulting to the part and `<name> = <part>`.
- **V358** A set naming a derived axis names its source: the source pages with it, never by itself.
- **V359** A page's curves read by the derived axes that vary on it, when the set names some of the source's derived axes.
- **V360** `where` keeps points and does nothing else; a quantity has one role in a set.
- **V361** A list of `pages` makes each filter's cells in turn, a cell once.
- **V362** `[ranking].by` refuses a derived axis for now: marginals are over a sweep's quantities.
- **V363** A figure stays inline in a plot document when its line is at most 100 characters; the width decides, since the layout of the config is not read.

**Stable pages need:** [plots-sets](../stable/guide/plots-sets.md): `[plot.derived]`; [runner](../stable/internals/runner.md): `derived` at rank 1; [settings-plot](../reference/settings/plot.md) is generated.
