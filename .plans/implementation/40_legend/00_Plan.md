# Round 40 · Legend names and quantity labels

Stage 3. Written 2026-12-04 from [design plan 20](../../design_plans/20_stats/00_Plan.md)'s [R40](../../design_plans/20_stats/R40_legend.md) (approved 2026-12-04), against `81fc7fa`. Not ordered built yet: the developer's order starts it. No pause inside: a milestone is a checkpoint, its state written in Progress (A16, R3).

## The gate

Design 20's gates, every item as recommended (2026-12-04). What binds this round:
- **L1** `legend.names`: `"auto"` (the default, today's), a list (those, in that order, where they differ), or `{ hide = [...] }`; text only, looks untouched. `names = []`: blank entries.
- **L2** A hidden quantity that carries a set's look role gets a key in the legend, on by default; `legend.key = false` drops it. One with no role, when it is the only difference between two entries: said, naming the page.
- **L3** How a value is written stays today's.
- **N1** `legend.names` is an errand page key in `schema/run.toml`, beside `legend.header` and `legend.metric`, layered by `plot_style.chosen`; never in a `style.toml`. `legend.key` and `legend.key_colour` are looks in `base.toml`.
- **N2** The key: after the curves' entries, a title line with the quantity's label, then an entry per value, its handle in `legend.key_colour` (`#000000`) with that value's dash (role `line`) or colour (role `colour`). Only a set's roles (`Cell.roles`). A name matches an entangled group when the group contains it.
- **L5** `[quantities.<q>] label` built here. **L6** The vocabulary gives default labels. **L7** An axis title adds the vocabulary's unit, `label [unit]`, when the label does not hold it. **L8** `[plot.derived.<d>] axis_label`, defaulting to `<source's label> (part N)`; a derived axis's default part label becomes `<its label> = <part>`.

Assumptions standing: today's pages with nothing set stay byte for byte (every check below holds it); no identity moves (P2.3's test); the slow integration seam `tests/integration/test_plot_stage.py` (its `stage` fixture: `lepton` × `pdf`) runs on this machine (`App_yd2rt.exe` built).

## Found while planning (at `81fc7fa`)

- **A curve's entry is its groups' value labels joined by ", "** (`plot_checks._curve_label`, `plot_checks.py:526-540`), with no quantity names; with no group it falls back to the errand's name (`:540`). So `names = []` needs an explicit blank, not an empty list.
- **Which groups label a page's curves** is decided in one place for both paths: `plot_pages._cells` (`plot_pages.py:462-486`). A V163 set's cells come from `sweep_sets.set_cells` (`sweep_sets.py:700-702`, `Cell.labelled`, `derived_shown`); others from `differ or every` (`:482-484`). Both pass through `_cells`' last loop, which is where `names` applies. Its 7-tuple drops `Cell.roles` (`:505-506`), which the key needs.
- **The legend is drawn** by `backend._legend` (`plot/mpl/backend.py:1149-1185`) from the handles and labels assembled at `:809-818`; the fixed lines ride in `doc["quantities"]` (`plot_pages.py:554-555`, `backend.py:815-820`).
- **`legend.header` and `legend.metric` are run.toml page keys** (`schema/run.toml:1160-1180`), resolved before drawing; `base.toml`'s `[legend]` holds only looks, each proven drawn by `tests/runner/test_style_read.py` (its `CHANGED` table, `page:<key>` rows for document fields).
- **A quantity has no label of its own:** `Quantity` (`config_model.py:236-251`) has `labels` per value and `description`. `config._quantity` (`config.py:265-287`) builds it; `config_model._read_quantity` passes the table's other keys through (`config_model.py:113`), and a compound's later fields take only `description` and `bundles` (`:162`). Point labels are checked by `config_check.no_tlatex` (`config.py:285`).
- **The identity never sees the quantity table:** `identity.identity_parts` (`identity.py:23-38`) hashes the rendered tools' parts, threads, events, groups, prelim, seeds.
- **The vocabulary** is `schema/quantities.toml`, read by `quantities.shipped_vocabulary()`; a tool folder may declare `DECLARING = ("shape", "unit", "doc", "per_beam", "unnamed")` (`quantities.py:39`). `unit` exists for `energies` and `sqrts`.
- **Slugs shown to readers today:** `plot_pages.fixed_lines` (`:616`); the scan figure's x title `figure.x` (`:99`); `derived.py:75`'s default part label; `landscape.py:73` (axis titles), `:138` (title), `:194` (its CSV's first cell: a sidecar-free text, kept a slug); `summary_model.py:437` (groups); `report_sources.py:151`.
- **Decision numbers:** the last is V536; this round takes V537–V541.

## The execution map

| Phase | What | Verified when | Blocked by | Size |
|---|---|---|---|---|
| [P1](P1_names.md) | `legend.names`: the key, its resolution in `_cells`, blank entries | `python -m pytest -q tests/runner/test_legend_names.py`; `tests/integration/test_plot_stage.py -k names` | — | M |
| [P2](P2_labels.md) | `[quantities.<q>] label`, the vocabulary's labels, `values.quantity_label` | `python -m pytest -q tests/runner/test_quantity_labels.py` | — | S |
| [P3](P3_key.md) | the key for a hidden quantity with a role; the "reads alike" note | `tests/integration/test_plot_stage.py -k key`; `tests/runner/test_style_read.py -k legend` | P1, P2 | M |
| [P4](P4_sites.md) | every reader-facing quantity name on its label; `axis_label` | `python -m pytest -q tests/runner/test_quantity_labels.py tests/runner/test_derived_axes.py tests/runner/test_landscape.py tests/runner/test_summary_layout.py`; `tests/integration/test_plot_stage.py -k "fixed or scan"` | P2 | M |
| [P5](P5_close.md) | docs; the fast suite, then the slow suite | `tests/runner/test_docs.py`; both suites | P1–P4 | S |

## How a step is done

Read the code at the line given; write the test that fails on the old code; build; run the step's check under `taskset -c 0-5 nice -n 10`, with the stack loaded (`source gjallarhorn.sh`), pytest directly (never `make test`). Write the live doc in the same commit: `docs/live/legend.md` (P1, P3) and a new `docs/live/quantity-labels.md` (P2, P4). One commit a phase, staged by path; never `git add -A` or `commit -a`; never pushed.

**Stop rule:** a check failing outside the step's scope gets an entry in `Implementation_Issues.md` with its output, the step is marked `blocked`, and the work goes on. A fixture that would have to change for a reason other than the step's test is not changed: an issue.

## Decision log

- 2026-12-04: `names` applies in `_cells`' last loop, the one place both paths pass, not inside `set_cells` (which would leave the plot_points path out).
- 2026-12-04: a label is text in a drawing, so this round touches no stamp: round 41 makes drawing stamps over the resolved look and the document.
- 2026-12-04: the landscape's CSV keeps slugs in its cells; a label goes to its drawing only (R40: never in CSV columns).

## Always / Never

As [design 20](../../design_plans/20_stats/00_Plan.md)'s. And:
- **Always** today's bytes when nothing is set: every page, landscape, summary and report of the fixtures.
- **Never** a label in a folder or file name, a tag, a config key, a CSV cell or column, a terminal or log message, `--plan`'s lines.
- **Never** a change to `identity.py`, `tests/reference/`, a work dir, or Himinbjorg's live state.
- **Never** stats views, the summary's new layout or round 41's stamps: rounds 41–43.

## The ledger

| Source item | Home |
|---|---|
| R40 § The design: `names` (auto, list, hide, `[]`), layering, derived quantities | P1 |
| R40 L2, N2: the key line; the "reads alike" note | P3 |
| R40 L3: how a value is written | closed: unchanged by decision |
| R40 L4: built first | this round |
| R40 § Quantity labels: the key, the vocabulary (L6), identity safety | P2 |
| R40 § Quantity labels: plot's sites, today's stats drawings and documents' sites, the unit (L7), `axis_label` (L8) | P4 |
| R40 § Quantity labels: stats views (round 42), documents (round 43) | design 20's R42 (its rule "Quantities by their labels"), R43 |
| R40: views' `[stats.views.<id>.legend] names` | design 20's R42 |
| R40 § Steps L-1–L-5 | P1 (L-1), P3 (L-2), P2 (L-3), P4 (L-4), P5 (L-5) |

## Progress

- 2026-12-04: written. Not started.
- 2026-12-04: built, P1–P5. Commits `bb588d2` (P1), `ef1df95` (P2), `62eb692` (P3), `790232b` (P4), `ebbc4e6` (P5 docs); nothing pushed. Fast suite 4044 passed, 7 failed (none the round's: see `Implementation_Issues.md`), 3 skipped in 9 min 17 s; slow suite 162 passed in 17 min 6 s. Waiting for review by another session.
