---
id: live-points-grammar
summary: points is one expression, a product {} or a sum [] of value specs; a product is axes, a sum one listed group filled from fixed; vary and exclude retired
affects: sweeps, errand-file, plots-sets, run-flow
issue: I-201
---

# The points grammar (live)

## Now holds

- **`points`** in `[errand]` (inherited) or `[cfgs.<name>]` is one expression:

  ```
  expression := sum | product | name
  sum        := [ product | name, … ]          the union, in order; a point twice is kept once
  product    := { <quantity> = values, … }    every combination, the first key slowest
  values     := a value spec (values.resolve)  one quantity's values, in the order the spec gives
  name       := "<quantity>"                   is { <quantity> = "all" }
  ```

  `points = "pdf"`, `["pdf"]`, `{ pdf = "all" }` and `[{ pdf = "all" }]` make the same points. `[]` or no key is one point.
- **A product is axes** (`config._axes`): one axis per quantity, taking the values its spec chose (`Configuration.chosen`), a compound quantity's fields one entangled group. Bands, totality, merges and reports read it as the grid it is.

  ```toml
  points = { pdf = ["NNPDF23lo", "MSTW08lo"], seed = "all" }     # 2 × every seed, pdf slowest
  points = { pdf = "!*_qed" }                                     # every pdf but the QED sets
  ```
- **A sum of two or more terms is one group of listed points** (a `Listed`, V154's rules): its rows in the order written, its names in first-appearance order. A name a term leaves out takes its `fixed` value; with none fixed, the point sets nothing for it and the card's own value stands. A row given twice is kept once, and the plan says so. A point is named by the tags of every quantity the expression names, filled ones included.

  ```toml
  # with ptref fixed at "e" and pthat at "i": 10 points, a_e_i a_f_i … g_e_j h_e_i h_e_j
  points = [{ pdf = ["a", "b", "c"], ptref = ["e", "f"] }, { pdf = ["g", "h"], pthat = ["i", "j"] }]
  ```
- Refused at load: a name or a product key not a quantity (with a did-you-mean); a product inside a product's values ("a product holds no product: write the quantities that move together as a compound quantity"). `plot_points` and `combine` must be among the names; each row of a sum must set a `plot_points` quantity; a sum's quantity is not a set's band or merge axis (write `points` as one product).
- The plot document writes a product's chosen values as `[axes].chosen = { q = [tags] }` when they are not every value in order; an older document's `[quantities.q].exclude` reads as its chosen values. The document's own `[axes].vary` key stays.

## No longer holds

- `vary = ["a", ["b", "c"]]`, its zip lists, its `{ points = [rows] }` entries, and `[quantities.q].exclude`: each is an unknown key. The fixtures and both work dirs were rewritten by `forge/rewrites/cf03/rewrite.py` (the work dirs on the developer's order, 2026-11-30), their names, order, identities and baselines unchanged but one sum's 48 point names, by first appearance (the developer accepted them); a file the old code already refused was left as it was.

## Decisions

- **V453** A configuration's points are one expression, `{}` a product and `[]` a sum, every value chosen by the one value spec (V451).
- **V454** A single product compiles to the sweep's axes, a quantity each with the values it chose; a sum of terms compiles to one listed group. A grid stays a grid for bands, totality and reports (the developer's answer, 2026-11-30).
- **V455** A term's missing quantity takes its fixed value, and a point is named by every quantity the expression names: the points of different terms are told apart, and their identities are what the same choice made before.
- **V462** Off the plan: a retired `vary` is refused by the schema's own unknown-key check, its did-you-mean by spelling (`vars`), not `points`. A hint naming `points` would be a one-line alias table, if wanted.

## Stable pages need

- `sweeps`: rewritten in the grammar; `vary`, zips, rows and `exclude` gone.
- `errand-file`: the example's `points` (done with the test that reads it).
- `plots-sets`: totality and bands over a product's axes and a sum's group.
- `scale`, `validation` (C3 refuses a product in a product), `chains`, `sherpa`, `model`, `everyday`: their `vary` examples.
- `client/CONTEXT.md`: the key.
