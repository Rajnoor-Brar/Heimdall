---
id: live-plot-tree
summary: Round 09: [plot] is one tree by object, the look's keys in its tables at base.toml's paths; [plot.style] is gone; one spelling rule for keys.
affects: errand-file, plots, plots-style, outputs
---

# `[plot]` by object (live)

## Now holds

- `[plot]` is one tree of tables by object. Every key has one home:
  - `[plot]`: `backend`, `draw`, `objects`, `sets`, `split`, `derived`, `across`, `across_from`, `looks`, `titles`, `figures`, and `style_file` (was `root_style`);
  - `[plot.output]`: `formats`, and the look's `size`, `aspect`, `background`, `dpi`, `font` and `margins.*`;
  - `[plot.text]`: the text sizes;
  - `[plot.axes]`: `auto_range`, `range_pad`, and the look's ticks, grid, offsets and frame;
  - `[plot.axes.x]` and `[plot.axes.y]`: `range`, `gutter`, `label`, and the look's `scale` and `ticks`. `[plot.axes.z]`: `scale`;
  - `[plot.curves]`: `band`, `between` (was `fill_between`), `normalise`, `void_empty`, `min_entries`, and the look's palette, lines, widths, errors, fills and alphas;
  - `[plot.data]`: `use` (was `use_data`), `file`, `legend`, `map`, and the look's colour, marker, size, alpha and x bars;
  - `[plot.ratio]`: `show` (was `[plot] ratio`), and the look's heights, range, limits, divisions, decimals and gap;
  - `[plot.legend]`: `header`, `metric` (were `legend_header`, `legend_metric`), and the look's position, inset, spacing, symbol and gap;
  - `[plot.heat]`: `map`.
- A **look key** is a key `src/Apps/Paint/base.toml` holds at the same path; base.toml's tables are the tree's (`output`, `text`, `axes` with `axes.x`, `axes.y`, `axes.z`, `curves`, `data`, `ratio`, `legend`, `heat`). The walk knows them from base.toml (`schema.look_keys`), and `plot_style.check_style` checks their values. A style file (`style_file`, a `style.toml`) holds look keys alone, in the same tables.
- A set and a figure take the same tables, laid over `[plot]`'s key by key (`plot.layered`; each end of a range on its own). What concerns the whole Run is `[plot]`'s alone: `backend`, `objects`, `style_file`, `output.formats`, `data`'s `file`, `map` and `legend`. A figure's `style` table is gone: `[plot.figures.f.axes.y] scale = "log"`.
- `axes.x.label` and `axes.y.label` (were a figure's `x_label`, `y_label`) are page keys: `[plot]` and a set may set them too.
- The look is laid in Paint's order: the machine's and the work dir's `style.toml`, `[plot].style_file`'s file, `[plot]`'s look keys, a set's, a figure's (`plot.look_of`, `plot_style.lay_under`).
- Paint's page document is its own and stays flat (`x_range`, `y_gutter`, `ratio`, `legend_header`, `fill_between`): `plot.page_settings` writes it from the tree. Its `[style]` holds the look at the tree's paths, which `Style.hh` reads.
- `heimdall explain plot.<path>` answers a path of the tree, look keys too, and refuses any other with the nearest paths. An old path is refused as unknown; no table of old names is kept in `framework/` (`tests/runner/test_plot_tree.py`).
- A look key in the wrong table is sent to its own: `'errors' belongs in [plot.curves]`.
- **The spelling rule** (`docs/rules/code.md`, Names): keys are snake_case in whole words; an object's property is a key of its table, never an axis prefix; a switch is a noun or adjective, never `use_`, `do_` or `no_`. `tests/runner/test_key_spelling.py` walks `run.toml`, `report.toml`, `figure_classes.toml` and `base.toml`, with no allowlist.
- The work dirs' files were moved by `forge/rewrites/09/rewrite.py`, through the test's `OLD_TO_NEW`, backed up in `forge/backups/09/`.

## No longer holds

- `[plot.style]` and a figure's `style`; `root_style`, `formats`, `ratio = true`, `x_range`, `y_range`, `x_gutter`, `y_gutter`, `auto_range`, `range_pad`, `band`, `fill_between`, `normalise`, `void_empty`, `min_entries`, `use_data`, `legend_header` and `legend_metric` directly under `[plot]`; a figure's `x_label` and `y_label` (errand-file, plots, plots-style, plots-curves, plots-data, plots-figures, plots-sets, plots-statistics).
- base.toml's `page` table, and `axes.scale.<a>`, `axes.ticks.<a>`: now `output`, `axes.<a>.scale`, `axes.<a>.ticks` (plots-style, paint).
- `[plot.style] curves.errors` as a style key's home hint (validation).
- The mpl backend refusing `root_style` and style keys alone (plot-backends).

## Decisions

- **V423** `[plot]` is one tree by object: what is drawn and how it looks share a table, and base.toml holds the look's defaults at the same paths. Paint's page document stays its wire format, written from the tree.
- **V424** A look key is base.toml's at the same path: the walk and the editor schema read base.toml, so a key added there is a key of `[plot]` with nothing else written.
- **V425** `ratio` is a table: `show` switches the pad, the look shapes it.
- **V426** Axis labels are page keys, as every other key of an axis.
- **V427** One spelling rule for keys, checked by a test over every schema file, with no allowlist.

## Stable pages need

- done: the guide's plot pages, errand-file, validation, plot-backends and paint, with the tree's names (this session may edit stable pages).
