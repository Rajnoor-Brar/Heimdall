# 06 · Design spec

## Today, in the code

- A set is a `SetSpec` (`sweep.py:266`), from `set_entries` (`:294`), with keys `SET_KEYS = ("name", "points", "pages", "curves", "merge", "reference", "look", "ranking")` (`:171`). `pages` is shaped by `_pages_shape` (`:443`): a table, or `"none"`.
- `set_cells` (`:663`) resolves each filter's values through `resolve(errand, q, what, where)` (`:558`) into value indices, and matches members by `values(m)` (`values_of`, `:551`: quantity → value index). A swept quantity that neither `pages` nor `curves` names pages too, unless `pages = "none"` (`:668-669, :725`).
- `errand` here is the plot document's view of the errand (`plotdoc.load` builds `Quantity(name, values, tags=…)`, `plotdoc.py:293`), not the planner's. So adding to its quantities touches no identity.
- The document writer's header rule: `HEADERS` (`plotdoc.py:168-170`); a table not listed is written inline under its parent.

## P1 · `[plot.derived]` in the loader

**Schema** (`framework/schema/run.toml`, under `[plot]`): `[plot.derived.*]` with `from` (str, a quantity), `part` (int ≥ 0), `tag` (str, a format, optional), `label` (str, a format, optional). Plot-only.

**Made in `plotdoc.load`,** after the document's quantities are built:
1. For each `[plot.derived.<name>]`: refuse if `<name>` is a quantity; refuse if `from` is not one.
2. For each value of the source: take `value[part]`, refusing (naming the value's tag) if the value is not a list or the index is out of range.
3. The derived values: the distinct parts, in first-appearance order. Their tags are `tag.format(part)`, their labels `label.format(part)`. Two parts with one tag are refused.
4. Add a `Quantity(name, parts, tags=…, labels=…)` to the document's quantities, marked `derived_from = <source>` (a field with default `None` on the class).
5. For each member, add `values[name] = index of value[part]`, computed from the member's own index into the source. A member without the source (a combined group that leaves it out) gets none, as `values_of` already allows (`:554-555`).

Everything downstream that reads quantities and value indices sees the derived axis as a quantity.

**Where it must not reach:** `[ranking].by`. `ranking` resolves its `by` against the quantities. A derived quantity there is refused with the message of [Functional](Functional.md) §1, through the `derived_from` mark. The plot document's `[axes].vary` is unchanged, so nothing about the Run says it varied `beam1`.

## P2 · Using it, and the label

- `pages`, `curves`, `look` and `reference` need no change: `resolve` finds the derived quantity, and `values(m)` gives its index.
- **The curve label.** `label_of(plan, full, folded_members)` (`plot.py`, used at `:967`) makes a curve's label from what varies among the page's curves. New rule: when a source quantity varies on the page and some of its derived axes are in the set (named in `pages`, `curves` or `where`), the label shows the derived axes that vary on the page, and not the source. The implementer reads `label_of` and adds the rule where it chooses the quantities to show.
- **Tests:** the fixture work dir needs a quantity with list values. If none exists, the test builds a small plot document in scratch (fixtures change only with the test that needs them).

## P3 · `where` and a list of `pages`

- `SET_KEYS` gains `"where"`. `SetSpec` gains `where: dict`, shaped as a filter (`_filter_shape`, `:453`).
- `set_cells`: `where_ = {q: resolve(...)}`, and `picked = [m for m in picked if matches(m, where_)]` before the pages filter. The quantities of `where` join the set of names that keep a swept quantity from paging by itself (near `:725`).
- `pages` may be a list of tables. `_pages_shape` accepts a list. `set_cells` makes the cells of each entry in turn, appending cells not yet made, keyed by the cell's name.
- `check_set` (`:796`) validates `where` as it validates `pages`, and refuses a quantity named in both `where` and `pages` or `curves` ("a quantity has one role in a set", as today).

## P4 · Short figures inline

- `plotdoc`'s writer: a `[plot.figures.<f>]` is written inline under `[plot.figures]` when `len(f) + 3 + len(inline TOML of its table) <= 100`, else as its own header. That is a test in the writer where `HEADERS` is consulted, for that one path. The writer's round trip (read, write, read) must stay the identity: a test holds it.

## What this does not touch

The planner, identities, `[members]`, Paint, the statistics (derived cells are cells; the numbers are per page, as always).

## Overlaps

I-41 (retire `plot_points` in favour of sets): `totality`'s automatic curve axis may want derived axes later. I-42 (figure classes as a table): the sets code may move under it, which this plan does not wait for. I-133 (five ways to merge). Q3.3's issue: marginals by a derived axis.
