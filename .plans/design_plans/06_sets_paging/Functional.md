# 06 · Functional spec

## 1 · A derived axis · closed 1.2

```toml
[quantities.energies]                  # as today: [E_e, E_p] in GeV
points = [{ tag = "18x275", value = [18, 275] }, { tag = "9x130", value = [9, 130] }, …]

[plot.derived.beam1]
from  = "energies"
part  = 0                              # the value's first element: E_e
tag   = "b1_{:02d}"                    # 18 → b1_18, 9 → b1_09 (Python's format, on the part)
label = "$E_e$ = {} GeV"

[plot.derived.beam2]
from  = "energies"
part  = 1
tag   = "b2_{}"
label = "$E_p$ = {} GeV"
```

- A derived axis is used by name wherever a quantity is used in `[plot]`: a set's `pages`, `curves`, `where`, `look` and `reference`, and across sets.
- Its values are the distinct parts of its source's values, in the order they first appear in the source.
- `tag` and `label` are formats over the part: `{}` is the part, `{:02d}` pads it. Left out, the tag is the part as text, and the label is `<name> = <part>`.
- **Refused at plan time**, naming the point and the source: a `part` past the end of a value, a value that is not a list, a name that is already a quantity, a source that is not a quantity, and two parts whose tags format the same.
- **Refused in `[ranking].by`:** `beam1 is a derived axis; marginals take quantities (energies)`.
- It is plot-only: in no identity, carried by `--style-sync`, written into the Run's plot document under `[plot]`.

## 2 · `where`: hold without paging · closed 3.1

```toml
[plot.sets.by_beam1]
where  = { pdf = "MSHT20lo_as130", generator = "py8" }   # only these points; no page per pdf, no name from it
pages  = { beam1 = "all" }                                # b1_18, b1_09, b1_05, b1_10
curves = { beam2 = "all" }                                # E_p = 275, E_p = 130 on each
```

- `where` keeps the points that match it and does nothing else: no page per value, and nothing in the cell's name.
- A quantity named in `where` does not page by itself, even with several values.
- A one-valued `pages` filter behaves as today: it names the cell. `where` is the form that does not.

## 3 · A list of `pages` · closed 3.2

```toml
[plot.sets.by_beam]
where = { pdf = "MSHT20lo_as130", generator = "py8" }
pages = [{ beam1 = "all" }, { beam2 = "all" }]      # b1_18 … b1_10, then b2_275, b2_130
```

- Each entry makes its cells, in turn. The set's cells are the union, in order. A cell is never made twice.
- With `curves` left out, a cell's curves are its points, labelled by what varies among them. On `b1_18` that is E_p, so the curves read `$E_p$ = 275 GeV` and `$E_p$ = 130 GeV`, not `18x275` and `18x130`.

## 4 · What `--plan` shows · closed 3.3

```
heimdall plot <A>/<E>/<R> --plan
by_beam: 6 cell(s), from [plot.derived] beam1 (energies, part 0) and beam2 (energies, part 1)
  b1_18:  2 curve(s)  E_p = 275, 130
  b1_09:  2 curve(s)  …
  …
  b2_275: 4 curve(s)  E_e = 18, 9, 5, 10
```

**Done when.** The real study's six beam sets are one set of at most ten lines. `--plan` lists its cells with their curves. The pages it draws equal, file for file, the pages the six explicit sets draw today, except for their folder.

## 5 · Short figures stay inline (3b) · closed 4.1

```toml
[plot.figures]
d01 = { objects = ["d01-x01-y01"], y_range = [1e-3, 1e3] }
d02 = { objects = ["d02-x01-y01"], y_range = [0, 1000] }
```

A figure written this way in the config stays this way in the Run's plot document, when its line fits in 100 columns. A longer one gets its own block, as today. A document read and written back is unchanged.

TOML 1.0, which Python's `tomllib` reads, keeps an inline table on one line. A figure with many keys cannot be aggregated this way, whatever is built.
