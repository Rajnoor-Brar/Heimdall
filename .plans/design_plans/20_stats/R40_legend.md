# Round 40 · Legend names and quantity labels

[Plan](00_Plan.md). The developer's, 2026-12-04: which of the varied quantities a legend entry mentions is a choice of its own, independent of how the curves look. Decided 2026-12-04 (L1–L4, as recommended). The first round, as it touches only plot (L4). The developer's, 2026-12-04, later: `[quantities.<q>] label`, so a quantity shown to a reader (a stats axis, a legend line) is not its slug (§ Quantity labels).

## Today (checked 2026-12-04)

- **A curve's legend label names the quantities that differ among the page's curves.** For `plot_points` and V159 sets, these are the page's `page_groups + curve_groups` that take more than one value on it (`runner/plot_pages.py:483`). For a V163 set, they are its curve axes that differ (`sweep_sets.set_cells`, `derived_shown`). When none differ, it is every group. There is no key to change this.
- **How a curve looks is chosen apart from its label:** a set's `look = {colour = q, line = q}`, or automatically, by `sweep_sets.set_cells`.
- **The page's fixed quantities already have a key:** `[legend] quantities = "none" | "header" | "corner"` (`plot/style/base.toml:141`). It shows each quantity that is the same on every curve of the page as a line "name = value".
- **`[legend]` is a page key,** so it layers as every page key does: base.toml, the style files, `[plot]`, a set's own keys (`set_page_keys`), a figure's.

## The design

One key beside `quantities`: **`[legend] names`**, the varied quantities a curve's entry mentions.

```toml
[legend]
names = "auto"                 # today's: every quantity that differs among the page's curves
names = ["E_e", "Q2_min"]      # only these, in this order, wherever they differ
names = { hide = ["pdf"] }     # every differing quantity but these
```

- **Independent of the look.** `names` changes only the text. A quantity left out keeps its colour or line if the set's `look` gives it one.
- **A quantity named that doesn't vary on a page is left out of that page's entries,** as today. A name that isn't one of the errand's quantities is refused at `check`, naming the key and the quantities there are (`did_you_mean`).
- **Two entries that would read alike.** If a hidden quantity is the only difference between two curves:
  - **It carries a look** (a colour or a line by `look`): the legend gets a key line for it, e.g. "pdf: — CT18 · – – NNPDF4.0", so the reader can still tell the curves apart. Asked: L2.
  - **It carries none:** the plot stage says so, naming the page and the curves. The entries are drawn as asked.
- **`names = []`** names no varied quantity. The entries are then blank, and the curves are told apart by their looks and the key lines (L2). When two curves share a look as well, the plot stage says so.
- **An errand page key** (N1), in `schema/run.toml` beside `legend.header` and `legend.metric`, since it is decided before drawing and `base.toml` holds only what matplotlib draws (`test_style_read.py`). It layers as every page key does (`plot_style.chosen`): `[plot.legend]` for every set, a set's own, a figure's. It is not set in a `style.toml`. Per set, the named form (V167):

  ```toml
  [plot.sets.by_pdf.legend]
  names = ["E_e"]
  ```

  or inline, `[plot.sets.by_pdf] legend = { names = ["E_e"] }`, or in a `[[plot.sets]]` table's `legend`.
- **A name matches a group** of entangled quantities when the group contains it (N2); the group's labels are shown together, as today.
- **The key line** (L2, N2): after the curves' entries, a line with the hidden quantity's label, then one entry per value, its handle in `legend.key_colour` (a look in `base.toml`, `#000000`) with that value's dash (a `line` role) or its colour (a `colour` role). Only a set's look roles (`Cell.roles`) get key lines; a value's own style (V67, `[plot.looks]`) does not. `legend.key = false` (a look) drops them.
- **Derived quantities** (`derived_shown`): naming a derived quantity shows it, and hiding its source hides the source as today's rule shows it.
- **Redrawing:** it's a look key, so with G5–G7 ([R41](R41_drawing.md)) changing it redraws exactly the pages it touches.
- **Views ([R42](R42_stats.md)) follow the same rule.** A view's legend naming points by their values uses `[stats.views.<id>.legend] names`, over the same layers.

## Quantity labels (the developer's, 2026-12-04)

**Today (checked 2026-12-04):**
- A quantity has a `description` and its points have `label`s (`schema/run.toml:500`, `:535`), but **the quantity itself has no label**: wherever it is named to a reader, its slug is printed.
  - the legend's fixed lines, `"{name} = {value label}"` (`runner/plot_pages.py:616`);
  - a derived axis's default value label, `"{name} = {part}"` (`runner/derived.py:75`);
  - the landscape's axes and title, `axis.quantity` (`plot/figures/landscape.py:73`, `:138`) and its CSV head (`:194`);
  - the summary's groups, `"{quantity} = {value}"` (`plot/figures/summary_model.py:437`);
  - the report's "against the curve q = t" (`runner/report_sources.py:151`).
- The vocabulary (`schema/quantities.toml`) gives some quantities a `unit` (energies, `sqrts`), never a label.
- **A label is safe for identities:** `identity.identity_parts` hashes the rendered tools' parts, not the quantity table, so a label (like `description` and the points' labels) moves no identity and reruns nothing.

**The design:**

```toml
[quantities.ptmin]
label  = '$p_T^{\mathrm{min}}$'      # LaTeX, the one label language (as a point's label)
points = [{ tag = "5", value = 5.0 }, …]
```

- **`[quantities.<q>] label`**, in LaTeX, checked as a point's label is (TLatex refused with its LaTeX as the hint). Left out: the vocabulary's label, else the slug, so nothing changes until it is set.
- **The vocabulary gives defaults:** `label` in `schema/quantities.toml` for its words (`sqrts` → `$\sqrt{s}$`, `energies` → `$E$`, …), which an errand's `label` overrides.
- **Used wherever a quantity is named to a reader:**
  - plot: the legend's fixed lines and key lines (L2), a derived axis's default value label, a page's axis title when an axis is a quantity;
  - stats (round 42): every view's axis and its tiers (Q3), section headings (`forest`, `rank_spread`, `strata` rows), panel titles (`pdf = CT18NLO`), `parallel`'s axes, footers ("averaged over …", Q3b);
  - documents (round 43): headings, tables' heads in the PDF and on the web page (`webpage.text_of` renders it as HTML), the explorer's controls.
- **An axis title adds the unit:** `label [unit]` when the vocabulary gives one and the label does not already hold it. A user's own quantity writes its unit into its label.
- **A derived axis** takes `[plot.derived.<d>] axis_label` (its `label` is already the parts' format); left out, its source's label with the part (`$E$ (part 1)`). Its default part label becomes `<label> = <part>`.
- **Never the label:** folder and file names, tags, config keys, CSV column names (a view's CSV keeps slugs, its sidecar maps each to its label), the terminal's and log's messages, `--plan`. Those stay the slug, the word a user types.
- **Redrawing:** a label is text on a drawing, so it is in a drawing's stamp (round 41), never the numbers stamp, the method record or an identity.

## Steps

| Step | What | Size | Verified when | Blocked by |
|---|---|---|---|---|
| L-1 | `legend.names` in `base.toml` and the schema; `plot_pages._cells` and `set_cells` take it | S | a fixture set with two varied quantities: `"auto"` gives today's labels byte for byte; a list keeps only those; `hide` drops one; the colours are unchanged in all three | answers |
| L-2 | The key line for a hidden quantity with a look; the line said when two entries read alike | S | the fixture with `pdf` hidden and on `line`: the key line drawn; with no look: the line said, naming the page | L-1 |
| L-3 | `[quantities.<q>] label` in `schema/run.toml`, checked as a point's label; `Quantity.label`; vocabulary labels in `schema/quantities.toml`; `values.quantity_label(quantity, axis=False)` (with the unit for an axis) | S | unit tests: an errand's label, the vocabulary's, the slug when neither; TLatex refused; the identity of a fixture point unchanged by adding a label (its `identity.json` byte for byte) | L-1 |
| L-4 | Every reader-facing site on it: `plot_pages.fixed_lines`, the key lines, `derived` (`axis_label`, the default part label), `landscape` axes, title and its sidecar, `summary_model`'s groups, `report_sources` | S | the fixture with no labels: every page, landscape and summary byte for byte as before; with a label: it appears at each site, and no file name, tag or CSV column changes | L-3 |
| L-5 | Docs: `plots-style.md`, the errand file's quantity page, the generated reference | XS | `test_docs`; `test_style_read.py` sees the key read | L-2, L-4 |

## Decided (2026-12-04)

- **L1** `[legend] names`: `"auto"` (the default, today's), a list to show, or `{ hide = [...] }`; text only, looks untouched.
- **L2** A hidden quantity that carries a colour or a line gets a key line in the legend, on by default; `[legend] key = false` drops it.
- **L3** How a value is written stays today's; a key for it is later work.
- **L4** Built first, as its own round.

## Answered (2026-12-04, with the quantity labels): every one as recommended

- **L5** Quantity labels built in this round, so rounds 42 and 43 use them from their first view. Recommended: yes.
- **L6** The vocabulary gives default labels for its words. Recommended: yes.
- **L7** An axis title adds the vocabulary's unit, `label [unit]`. Recommended: yes.
- **L8** A derived axis's label as `axis_label`, defaulting to its source's label with the part. Recommended: yes.
- **N1** `legend.names` an errand page key, not a look (found in the code). **N2** The key as a title line and an entry per value; a name matches an entangled group containing it.
