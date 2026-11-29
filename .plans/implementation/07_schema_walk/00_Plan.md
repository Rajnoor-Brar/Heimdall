# Round 07: one walk of the schema, figure classes as data

Stage 3, for an agent that cannot ask. Source: [the restructure audit](../../audits/restructure/00_Index.md):
- 6.2 (the schema checks what it is handed);
- 6.6 (the figure classes and `FIGURE_PLANS` as one TOML);
- 7.4 (`check_plot`'s chain);
- the issues I-42 and I-161.

Written 2026-11-16 against `fc70439`. Round 06 rewrites `schema/run.toml` into v3's tables first, so each step names functions and tables by their round-06 names, and P1.1 re-reads the call sites at pickup. **Approved:** 2026-11-16 ([the index](../00_Index.md)). Built on the developer's order, after round 06's close.

## The gate

From the index:
- **Q6.1:** scorched earth, so a document that was wrongly accepted is now refused;
- **G5:** a rewrite for a key that moves.

This round moves no key. What it adds is strictness: a key that was ignored is refused. So its rewrite (P4.1) is a dry run that lists each refusal in the work dirs. It moves a misplaced key only to the one home the schema names, and only on the developer's word.

## Found while planning (at `fc70439`)

- **`schema.check(values, table, where, *, subtables, extra, only)`** (`schema.py:126`) checks one table that it is handed. It is called 20 times by hand-written checkers:
  - `config.py`: the `[config]` file table, `[errand]`, `[prelim]`, each quantity, each tool (`extra=True`: a tool folder's own options pass through), cluster (and `cluster.<job>` with `only=CLUSTER_JOB_KEYS`), stats, ranking, report, each report section, `[plot]`, `[plot.data]`, `[plot.across_from]`, each figure;
  - `config._layers`, each configuration (`:209`);
  - `sweep.py:358` and `:360` (a set's ranking, and a set's page keys, `only=page_keys`);
  - `plotdoc.py:885` (a document's `[from]`).

  A table no caller hands it is not checked.
- **I-161 is that gap:** a plot document's `[plot]` is checked by nobody. `config.check_plot` runs at a config's load (`config.py:1354`, `:1653`, `:1914`), and `plotdoc.load` does not call it. `plot.validate` checks only the style layers and the backends' limits. So `errors = "band"` under a document's `[plot]`, which belongs at `[plot.style] curves.errors`, is ignored (seen in a real study's work dir, 2026-11-15).
- **`schema.home_of(key, here)`** names the schema tables that hold a key. It does not look into the style layers (`plot.style`, read against Paint's `base.toml`), so for `errors` it would find nothing.
- **`check_plot`'s figure loop** (`config.py:1988-2072`) holds every class rule as code, 25 `kind` branches:
  - a sheet takes only `class`, `name`, `pages` and `columns`, and needs `pages`;
  - a metric needs `metric` and takes `sort`, and refuses `labels`, `over`, `op`, `x`, `y`, `configurations`, `band`, `ratio` and `normalise`;
  - merged, scan and compare refuse `sets` and `split` (they page by `plot_points`);
  - a scan needs `x` and a `y` matching `sigma|entries|integral|mean|bin:N`. Its objects are optional when `y` is `sigma` or `entries`, and else there is exactly one. It refuses `labels`;
  - a defined figure refuses `labels` and `name`;
  - only a compare figure takes `configurations`, and its labels count its configurations;
  - a derived figure needs `op`, and takes one object for an op starting `projection`, else two. It refuses `labels`;
  - a merged figure needs `over` and refuses `labels`;
  - every class but sheet needs `objects` (but a counted scan), and refuses `pages` and `columns`;
  - every class but compare needs one label per object.
- **The tests that pin these messages:** `tests/runner/test_plot.py:410-440` asserts the phrases `figure needs objects`, `takes no labels`, `takes no name`, `is a merged figure's`, `merges nothing`, `is a compare figure's`, `is a derived figure's`, `derives nothing`, `figure needs x, and y one of`, `a sheet needs` and `takes no logy`, and `tests/integration/test_plot_stage.py:379` asserts `merges nothing`.
- **`FIGURE_PLANS`** (`plot.py:1936`) says each class's outputs, for `--plan`.
- **`plot.figures(errand)`** parses the figures again at each of 21 calls, and 16 sites filter it by `f.kind`.
- **Five stamp-and-rebuild sites** in `plot.py` (`:482`, `:523`, `:743`, `:847` and `:902`) each compare a sha256 stamp beside a target, rebuild, and write the stamp, each by hand.

## The execution map

| Phase | Verified when | Blocked by | Size |
|---|---|---|---|
| [P1 one walk](P1_walk.md) | every table of an errand file and a plot document is checked because it is there; an unknown key at any depth is refused, naming its place and its home | round 06's close | M |
| [P2 figure classes as data](P2_classes.md) | `framework/schema/figure_classes.toml`; `check_plot` and `FIGURE_PLANS` read it; no `kind ==` in `check_plot` | P1 | M |
| [P3 one grouping, one cache](P3_grouping.md) | figures parsed once a drawing; one `_cached` helper for the five stamps | P2 | S |
| [P4 the work dirs, the doc](P4_close.md) | the work dirs' refusals listed and settled; the live doc's last state | P3 | S |

## How a step is done, the stop rule

As in [the index](../00_Index.md#how-a-step-is-done), with these:
- **The tests that pin messages** (`test_plot.py`, `test_report.py`, `test_set_merge.py` and `test_merge_yoda.py`) pass with their asserted phrases unchanged. A rule moved into data keeps its message word for word.
- **The live doc** is `docs/live/schema-walk.md` (`id: live-schema-walk`, `affects: errand-file, validation, plots-figures, outputs/schema`, issues `I-42`, `I-161`).

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| The tree | `run.toml` gains `[tree.errand]` and `[tree.document]`: a dotted path pattern (`*` for one name) → the schema table for it, with optional `only` and `extra`. See P1.1 for the full table | the walk follows the schema's own data, not a caller's memory |
| The walk | `schema.walk(data, tree, where) -> dict[str, dict]` checks every table of `data` at its path, refuses a table at no path (naming its place and home), and returns each `extra` table's unknown keys keyed by path, for the tool folders' check | one entry point; the cross-key rules stay in their checkers |
| The checkers | keep their cross-key and value rules (a figure's class rules, a quantity's values, the cluster's jobs). Their shape checks (`schema.check` calls) are deleted, because the walk did them | 6.2: a table is checked because it is there |
| `home_of` | also searches the style keys (`plot.validate`'s `base.toml` layer), so `errors` → `[plot.style] curves.errors` | I-161's own case |
| The figure classes | `framework/schema/figure_classes.toml`, read by `schema.figure_classes()` (cached). Each class's `needs`, `own`, `refuses`, `only`, `labels`, `pages_by`, `objects`, `plan` and `texts`, as P2.1 sets out | 6.6, I-42: the rules as data |
| A message | its fixed words in `check_figure`'s templates, its class's words in `texts` | the pinned phrases stay; one template per kind of rule |
| `plot._pages` (272 lines) and `plotdoc.load_across` (143) | not here: [Postponed](Postponed.md), to round 11 (7.1) | I-42's "stages named" is a function split, not a table |

## Always / Never

- **Always:** run `tests/runner/test_identity_golden.py` too, because a figure's keys reach a plot's identity nowhere, and the test proves it.
- **Never:** let a table pass because no rule names it. The walk refuses what the tree does not hold.

## Progress

| Phase | Status |
|---|---|
| P1 | done (3622b25) |
| P2 | done (51a0211) |
| P3 | done (5a897af) |
| P4 | done: P4.1 nothing refused (0 new in each work dir); P4.2 the live doc (b173eec). Fast suite 2981 passed, 11 skipped; slow 180 passed, 2 xfailed (31 min). Golden and library-key green at every commit. Round 07 built; next its review by another session, then its close. |

## The ledger

| Audit item | Step |
|---|---|
| 06 6.2 one walk from the root | P1.1, P1.2 |
| 06 6.2 check: an unknown key at every depth, a config and a plot document | P1.3 |
| 06 6.2 the class rules as schema data | P2.1, P2.2 |
| 06 6.6 the figure classes' rules and `FIGURE_PLANS` in one TOML | P2.1, P2.3 |
| 06 6.6 the colours | round 08's P4.3 (`palettes.toml`, `[terminal]`) |
| 06 6.6 the rename tables | deleted by round 06 |
| 06 6.6 the timings | left as constants (the audit's own word) |
| 07 7.4 `check_plot` | P2.2 |
| I-42 the class table and one dispatcher | P2.1, P2.2, P3.1 |
| I-42 one `_cached` helper (five stamp sites) | P3.2 |
| I-42 `figures(run)` parsed repeatedly | P3.1 |
| I-42 `_pages`' near-duplicate loops; `_pages` and `load_across` stages named | [Postponed](Postponed.md) → round 11 |
| I-161 a document's `[plot]` checked | P1.2 |
