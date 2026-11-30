# P5 · One grammar for points (suggestion 3)

## Wanted

A configuration's points as an expression: `{}` is a product, `[]` is a sum.

```toml
[cfgs.scan]
points = [{ pdf = ["a", "b", "c"], ptref = ["e", "f"] }, { pdf = ["g", "h"], pthat = ["i", "j"] }]
# ae af be bf ce cf  +  gi gj hi hj; what a term leaves out takes its fixed value
```

The same grammar is used wherever points are chosen: configurations, `fixed` (a product of single values, one point), and sets.

## Context

- **Today `vary` is a list read as a product.** A string is an axis; an inner list is a zip; `{ points = [...] }` is listed rows (`Listed`, `sweep.py:39`; `sweep.points`, `:107`; `config._axes`, `config.py:407`).
- **Plot sets already use this grammar**: a filter table is the product of its quantities, and a list is the union in order ([plots-sets](../../../docs/stable/guide/plots-sets.md)).
- **`Listed` rows are the general case.** `split_axes`, `group_key` and `group_tag` already page and name them, so an expression can expand to one `Listed` group. The difference: today a row that leaves a quantity out gets the card's own value, and the suggestion gives it the fixed value (Q6).
- **Names:** a grid point's name is its tags in `vary` order (`sweep.py:117`). Point indices follow `itertools.product`, the first quantity slowest, and `--points 1,4` relies on them.
- **The plot document's `[axes].vary`** is written by `plotdoc._sweeps` (`:152`) and read back for pages and the across documents.
- **Work dir 1** uses listed rows in one config and `exclude` in four (counted, read only).

## Decisions

**Q5, the key:**

| | Form | For | Against |
|---|---|---|---|
| A | **a new key `points`, `vary` retired** (recommended). `vary`, its `{ points = … }` rows and `exclude` are refused, each with its equivalent `points` in the hint; the work dirs are rewritten on order | one grammar; no file changes meaning silently | a rewrite of the work dirs |
| B | `vary` keeps its name with the new grammar | no new word | `vary = ["pdf", "energies"]` turns from a 16-point grid into 8 one-at-a-time points, silently, in every file and every record's snapshot |
| C | both: `vary` kept as sugar for a product | old files run | two ways, which this repo retires as a rule |

`points` sits beside a quantity's own `points` (its values). They are in different tables, and both say "the points of this thing". If the developer prefers, `sweep` is the alternative word.

**Q6, a quantity a term leaves out, and a point's name:**

- **Filled from its fixed value**, as asked. With no fixed value, the card's own value stands, as today's rows do.
- **A point is named by every quantity the expression names**, in first-appearance order, filled values included: `a_e_<pthat's fixed tag>`, not `ae`. So a grid keeps today's names and order exactly, and one physics has one name.
  - **Against:** names are longer for sums.
  - **The other form:** each term names only its own quantities, `a_e`, `g_i`. Shorter, but a point equal to another under a fixed value gets two names. The library would pool them, but the plots would show both.
- **Two terms giving the same point** are collapsed into the first, and `--plan` says so.

**Q7, how deep it nests (answered 2026-11-30):** a sum of products of sums, as the developer corrected.

```
expression := sum | product | name
sum        := [ product | name, … ]           the union, in order; a point twice is kept once
product    := { <quantity> = values, … }     every combination, the first key slowest
values     := value | [ value, … ]           a sum of one quantity's values (P4's resolver)
value      := tag | bundle | "all" | glob | "!tag" | number | "#N"
name       := "<quantity>"                    is { <quantity> = "all" }
```

The top is a sum, a product or a name. A product holds no product: a product of a grid and a zip is written as a compound quantity (the guide's advice already), or the shared factor is repeated in each term. The reserved-key form (`"*" = [...]`) is not built.

**Short forms (Q5, amended 2026-11-30: `"<quantity>"` is always `<quantity> = "all"`):**

- `points = "pdf"` is `{ pdf = "all" }`, and so is `"pdf"` as an item of any sum. The parser tells it from a value by where it stands: in a sum or at the top it names a quantity; inside a product's values it is a tag, a bundle or a glob. A name that is no quantity is refused with the nearest quantity.
- `points = ["pdf", "ptref"]` is a sweep of each, the rest at their fixed values: the one-at-a-time study around a reference.
- `points = { pdf = "all", ptref = "all" }` is the grid.

## Shape

- **`sweep.points`** expands the expression into rows, the `Listed` path, in the order written: a sum's terms in order, and a product with its first key slowest, as `itertools.product` does.
- **`plot_points`** stays, checked against the expression's names (round 03; I-41 is the wrap-up's round 14, now after this). Pages are chosen by sets, which already take the grammar.
- **`combine`** names quantities, as now.
- **`[axes]`** in the document holds the single `Listed` group, `{ listed, rows }`, its names in first-appearance order: the form format 2 already has (corrected while writing round 03).
- **The rewrite script** (work.md's rules) turns:
  - `vary = ["a", "b"]` into `points = { a = "all", b = "all" }`;
  - a zip into its rows;
  - `{ points = [...] }` into its rows;
  - `exclude = [2, 5]` into `"!tag"`s in each product naming that quantity.

  Its check plans every configuration before and after, and compares point names, order and identities.

## Not yet specified

- The totality set's curve axis over a non-grid (`sweep_sets.totality`, `:310`): what it picks on the example above. Researched at the phase on a fixture.
- `[errand] points` inherited by configurations, as `vary` is: assumed yes.

## Check

`tests/runner/test_sweep*.py`, `test_config*.py`, `test_plotdoc*.py`, and the rewrite script's own test.

- The example above plans exactly its 10 points with their names.
- `points = ["pdf", { ptref = "all" }]` and `points = [{ pdf = "all" }, { ptref = "all" }]` plan the same points; `points = ["pfd"]` is refused, naming `pdf`.
- Every fixture config, rewritten, plans the same names, order and identities as before.
