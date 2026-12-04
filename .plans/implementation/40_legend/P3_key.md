# P3 · The key for a hidden quantity

Design: [R40](../../design_plans/20_stats/R40_legend.md) L2, N2. Live doc: `docs/live/legend.md` (V538).

## Steps

**P3.1 The key's entries** (S). `sweep_sets.key_entries(cell_roles, groups_shown, members, looks, quantities, values) -> list[dict]`: for each role (`colour`, `line`) whose quantity is in no shown group and takes more than one value among `members`: `{"title": quantity_label(q), "entries": [{"label": label_of(q, i), "colour": <the value's colour> | "line": <its dash>}…]}`, values in curve order, each value's look read from `looks` (the cell's). `_cells`' tuple carries the cell's roles (V163 sets; `{}` otherwise). `_written` puts the list in `document["page"]["legend_key"]` when `legend.key` is true and the list is not empty.
- Acceptance: the stage fixture's set over `lepton` × `pdf` (the automatic look: `lepton` line, `pdf` colour) with `names = ["pdf"]` writes one key, title `lepton`, entries em/ep with their dashes; with `names = "auto"` none; with `legend.key = false` none.
- Check: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_plot_stage.py -k key`.
- Files: `framework/runner/sweep_sets.py`, `framework/runner/plot_pages.py`, `tests/integration/test_plot_stage.py`.
- Seam: `plot_pages.pages` on the `stage` fixture, the document's `page.legend_key`.
- Blocked by: P1.3, P2.2. Log: 2026-12-04 done in `62eb692`. As built: `sweep_sets.legend_key(roles, shown, members, looks, quantities)`; the cell tuple carries `roles` from `_set_cells` and the legend element is `(shown, blank, key)`; `_object_pages` puts the key in the page, `_written` keeps it only with `legend.key`. No key on a page with a band, nor on an overlay (whose curves take no set look).

**P3.2 Drawn** (S). `base.toml` `[legend]`: `key = true` ("a hidden quantity's key: its label, then an entry per value, by its colour or dash (round 40)"), `key_colour = "#000000"`. `backend` (`:809-818`): after the curves' and fills' handles, for each key a handle-less entry of its title (an empty `Line2D`, `visible=False`, its label the title through `_text`), then a `Line2D` per entry in `key_colour` with its `linestyle`, or in its colour, solid, at `curves.width`. Before the fits' entries.
- Acceptance: a page with a key draws its title and entries in the legend; without one, every page's pixels as before.
- Check: `python -m pytest -q tests/runner/test_style_read.py -k legend` with `CHANGED` rows: `legend.key: (False, {"page:legend_key": [<one key>]})`, `legend.key_colour: ("#ff0000", {"page:legend_key": [<one line key>]})`.
- Files: `framework/plot/style/base.toml`, `framework/plot/mpl/backend.py`, `tests/runner/test_style_read.py`.
- Seam: `test_style_read`'s drawn page; the integration test of P3.1 extended to draw one page (as `test_a_pages_fixed_quantities_are_shown_where_legend_quantities_says` does) and find the title's text.
- Blocked by: P3.1. Log: 2026-12-04 done in `62eb692`; the backend also reads `legend.key` (test_style_read draws a page key directly). The integration test draws the page: its legend reads `legacy`, the four curves, `lepton`, `em`, `ep`.

**P3.3 Entries that read alike** (XS). In `_cells`' last loop: when two members of a cell would get the same entry text (their shown groups' labels equal) and no key tells them apart (the groups differing between them carry no role), append to `p.notes`: `set <s>: on <cell>, <a> and <b> read alike in the legend (legend.names hides <q>, which has no look): give <q> a look, or name it`. Once per set and quantity.
- Check: `taskset -c 0-5 nice -n 10 python -m pytest -q tests/integration/test_plot_stage.py -k alike` (`look = "palette"`, `names = ["lepton"]` on the four curves: the note).
- Blocked by: P3.1. Log: 2026-12-04 done in `62eb692` (`sweep_sets.read_alike`); a quantity with styles of its own counts as having a look.

**P3.4 Live doc** (XS). `docs/live/legend.md`: the key; Decisions V538 (a set's look roles only; a title line and an entry per value; `legend.key`, `legend.key_colour` looks).
- Check: `python -m pytest -q tests/runner/test_docs.py`.
- Blocked by: P3.3. Log: 2026-12-04 done in `62eb692`. Checks: test_plot_stage, test_style_read, test_sweeps, test_legend_names, test_sizes, test_imports, test_key_spelling: 285 passed; test_docs 678 passed.
