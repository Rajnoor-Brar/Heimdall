# P4 · One value resolver, and bundles (suggestion 4)

## Wanted

Named lists of a quantity's tags, usable wherever a quantity's values are chosen:

```toml
[quantities.pdf.bundles]
lo     = ["NNPDF23lo", "NNPDF40_lo", "MSHT20lo_as130"]
qed    = ["*_qed"]
nnpdf  = { include = ["lo", "qed"], tags = ["!MSHT20lo_as130"] }   # lo and qed, without MSHT
no_mc  = { include = ["all"], tags = ["!*MC*"] }                   # every value but the MC sets
```

`pdf = "lo"` works as `pdf = "all"` does. `"all"` is a bundle the runner reserves. A bare `"pdf"` is `{ pdf = "all" }`.

## Context

There are two resolvers today:

- `quantities.select` (`quantities.py:159`) reads a tag, an exact value or `#N`, and gives one index. It serves `fixed` and `--points`.
- `sweep_sets.resolve` (`sweep_sets.py:473`) reads `"all"`, a tag, a glob, a number, a list or `"!tag"`, and gives indices in the order written. It serves sets' `where`, `pages`, `curves`, `merge` and `reference`.

`exclude` is a third way of choosing values, by 1-based place (`sweep.kept`, `sweep.py:92`).

## Shape

- **One module** (`values.py`, rank 1) resolves a value spec to indices:
  - `"all"`;
  - a bundle's name;
  - a tag;
  - a glob;
  - `"!tag"`;
  - a number;
  - `#N`;
  - a list of those.

  `select` becomes "resolve, and exactly one". Sets, `fixed`, `--points` and P5's grammar all call it.
- **Bundles are read with the quantity** (`config._read_quantity`), checked at load: each tag or glob names a value, `all` is not a bundle's name, and no bundle is named like one of the quantity's tags.
- **The plot document** writes a quantity's bundles with its `[quantities.<q>]`, so a document's sets resolve them without the errand file.

## Decision (Q8), answered 2026-11-30

- **A bundle may include others:** `<bundle>.include = [<other bundles>]`, as the developer amended.
- **Two forms:** a list is the bundle's tags; a table is `{ tags, include }`.
- **Its values, in order:**
  1. each include's values, in the order the includes are named;
  2. then its own tags.

  A value is kept once, where it first comes. A `"!tag"` among its tags removes that value from what the includes gave. `"all"` may be included.
- **Refused at load, each naming the bundle and the quantity:**
  - an include naming no bundle of the same quantity;
  - a cycle (`a` includes `b` includes `a`), with the cycle named;
  - a bundle named `all`, or named like one of the quantity's tags;
  - a bundle whose values come out empty.
- A bare quantity name (`"pdf"`) is `{ pdf = "all" }` wherever an expression stands (P5), never inside one quantity's value list. There, a string is a tag, a bundle or a glob.
- `"pdf:lo"` as a short form of `{ pdf = "lo" }` is not added: one spelling.
- **I-133** drops its proposed `bundle` rename for `plotmerge`. The word is taken here.

## Check

`tests/runner/test_sweep_sets*.py`, `test_quantities*.py`, `test_config*.py`. A new test: a set's `curves = { pdf = "lo" }` and `--points pdf=lo` choose the same points; a bundle named like a tag, one naming no value and a cycle of includes are each refused; `nnpdf` above resolves to its includes' values, in order, without MSHT.
