# P1 The registry

Part of [design plan 21](00_Plan.md). Every step's check runs with the stack loaded, `taskset -c 0-5 nice -n 10`.

## P1.1 `colormaps.toml` (S)
- `framework/plot/colormaps.toml`: `[crameri]` each map as its 256 `#rrggbb` stops, low to high, with the release's version and licence in the file's head; `[matplotlib] names`, generated from `matplotlib.colormaps` without the `_r` names, by the make target that writes the schema (Q-dependent: Q1, Q2).
- The download: named (file, source, size) and asked before fetching; into its own scratch folder; read with `python -I`; deleted after.
- Settle "Not yet specified": apart from `palettes.toml`, unless it comes out small.
- Check: `tests/runner/test_colormaps.py`: every table at least two stops, every stop a colour, no name in two sources, `[matplotlib] names` equal to `matplotlib.colormaps`' (so a matplotlib upgrade fails the test until regenerated).

## P1.2 `runner/colormaps.py` (S)
- `known()`: every name, by source (matplotlib, crameri, a style layer's), with `_r` for each. `resolve(value, layers)`: a name or a list of stops, each a colour or `{"<position>" = colour}` (the decision log's form) → a matplotlib `Colormap` (`ListedColormap` for a table, `LinearSegmentedColormap.from_list` for stops), `_r` reversed. `check(key, value, layers)`: the schema's and the style's check, without importing matplotlib.
- Python holds no name: the module reads `colormaps.toml` and the layers.
- Check: `test_colormaps`: each kind resolves; `batlow_r` is `batlow` reversed; a mixed list's plain stops spread between their positioned neighbours; a position out of 0–1, falling positions, one stop, a bad colour, an unknown name and the unquoted `{0.3 = …}` (parsed as `{"0": {"3": …}}`) are each refused, naming the key.

## P1.3 `[colormaps]` in style layers (S)
- `plot_style` takes `[colormaps]` in Himinbjorg's and a work dir's `style.toml`, a style file and a config's `[plot]`; a later layer's map of the same name wins, as a look key does; a name already matplotlib's or Crameri's is refused (Q4).
- Verify the context's claim: the page document keeps the layer's `[colormaps]`, and a folder copied away draws the same map.
- Check: `test_plot_style`: a layer's map is known to the next; the refusal; `tests/integration/test_plot_stage.py::test_a_folder_copied_away_draws_from_its_document` with a work dir map.

## P1.4 The keys read it (M)
- `heat.map`: its entry in `plot_figures.py:84` removed; checked by `colormaps.check`; drawn by `resolve`. `curves.colormap`: `plot_style._colormap` and its hint's names removed; checked and drawn the same way (`backend.py:418`).
- `curves.colormap_range = [lo, hi]`, `0 ≤ lo < hi ≤ 1`, default `[0.0, 1.0]` (Q3), in `base.toml`'s `[curves]`: a sweep's values spread over that part of the map (the colour bar shows the same part). A heat map takes the whole map.
- The schema's and style reference's "Acceptable" for both: "a colour map: [colour maps](../reference/colormaps.md)", by the generator.
- Check: `test_plot_style`, `test_mpl_drawing`: a heat map in `batlow`, `vik_r`, inline stops and a layer's map; a 12-curve sweep whose last colour is the map's `colormap_range` end; the copy's pages byte-identical.
