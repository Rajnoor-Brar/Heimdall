---
id: live-parallel-paths
summary: the parallel view's lines straight, smooth or as field lines, [parallel] paths and field_fan; its words axes in their numbers' order
affects: plots-statistics, plots-style
issue: none
code: framework/plot/figures/forms/axes.py, framework/plot/figures/views.py, framework/stats/style.toml, framework/schema/look.toml
---

# The parallel view's paths (live)

The parallel view and its `axes` form are [views](views.md)'.

## Now holds

- **`[parallel] paths`** (stats look, `stats/style.toml`; a house `style.toml`'s `[stats]` or the errand's look sets it): how a point's line runs from one axis to the next.
  - `"straight"` (the default): a straight line between its values, as before.
  - `"smooth"`: an S-curve in each gap (smoothstep), leaving and meeting each axis flat, so a line is followed through a node.
  - `"field"`: smooth, and the lines sharing both ends of a gap (a bundle) bow apart between them, pinned at both nodes, like field lines between two charges. A bundle's lines are ordered by their loss, the best lowest, so its colours shade across it instead of hiding under the best; a lone line does not bow.
- **`[parallel] field_fan`** (default 0.6, any number 0 or more; read by `field` alone): the widest bundle's width as a fraction of the space between two neighbouring values on the tighter of the gap's two axes (a words axis' slot; a number axis' distinct values as if even). A bundle of fewer than 8 lines opens in proportion, so its width says how many points it holds. 0 is `smooth`; above 1 a bundle spreads past its neighbouring values' nodes. A bundle's bow is shrunk so it stays inside the axes: a wide fan never rescales the figure.
- **The form's encoding** (`axes`): `paths`, `fan` and `orders` ({column: its words in order}; a word not named follows, as it came). The parallel view's preparer gives them from `[parallel]`, and the CSV's header says the paths and fan where not straight (`paths: field, fan 0.6: a bundle bowed apart by loss`).
- **A words axis in its numbers' order:** the preparer orders each quantity's values by their runs of digits (`views.natural`: dr01, dr02, … dr32), where they came in the leaderboard's order before.
- **Its stamp:** the parallel view's look slice holds `[parallel]` (`views.look_of`), so changing either key draws that view again alone, and the summary that sets it.

## Stable pages need

- `plots-statistics`: the parallel view's three paths, the field lines' fan and order, its words axes in their numbers' order.
- `plots-style`: `[parallel] paths` and `field_fan`.
