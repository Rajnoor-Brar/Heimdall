# P2: the `points` grammar (design P5, suggestion 3)

Live doc: `docs/live/points-grammar.md` (`affects: sweeps, errand-file, plots-sets, run-flow`, `issue: I-201`). It holds the grammar (below), the short forms, filling and naming, collapsing, and the decision notes:

- "a configuration's points are one expression, `{}` a product and `[]` a sum";
- "a term's missing quantity takes its fixed value";
- "a point is named by every quantity the expression names";
- "`vary`, its rows and `exclude` are retired".

```
expression := sum | product | name
sum        := [ product | name, … ]          the union, in order; a point twice is kept once
product    := { <quantity> = values, … }    every combination, the first key slowest
values     := a value spec (values.resolve)  a sum of one quantity's values
name       := "<quantity>"                   is { <quantity> = "all" }
```

## P2.1 The parser and the schema (M)
- **Acceptance:**
  - `config_chain._points(expression, where, quantities) -> Listed | None` reads the grammar above:
    - a name not a quantity is refused with `did_you_mean`;
    - a product key not a quantity is refused;
    - a product inside a product's values is refused, naming Q7's rule: "a product holds no product: write the quantities that move together as a compound quantity";
    - `[]` or a missing key means one point (None).
  - Rows come in the order written: a sum's terms in turn; a product as `itertools.product` over its keys, the first slowest; values as `values.resolve` gives them.
  - Names are in first-appearance order across the terms.
  - The schema:
    - `[errand.points]` (inherited) and `[cfg.points]` are added, of a list, table or string;
    - `[errand.vary]`, `[cfg.vary]` and `[quantity.exclude]` are deleted.
  - `config._axes` reads `points`. `plot_points` names must be among the names, and each row must set them (the old listed-row rule). `combine` must be among the names.
  - `config._check_used` counts the expression's names.
  - `Implementation_Notes.md` records assumption 5 (the schema's own hint) for the developer's yes.
- **Files:** `framework/runner/config_chain.py`, `config.py`, `config_model.py` (`vary`'s comment), `framework/schema/run.toml`; `tests/runner/test_config.py`, `tests/runner/test_sweeps.py`; the generated `reference/` and `run.schema.json` (by its own generator: `grep -rn "run.schema.json" framework Makefile`).
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_config.py tests/runner/test_sweeps.py tests/runner/test_docs.py`.
- **Seam:** `config.load` of files written in the test. These forms make the same rows: `points = "pdf"`, `["pdf"]`, `{ pdf = "all" }` and `[{ pdf = "all" }]`. A `vary` key is refused as an unknown key.
- **Blocked by:** P1.
- **Log:**
- 2026-11-30: blocked on assumption 1 (a grid became one listed group); the developer chose product → axes (Implementation_Notes). **done**: `_points`, `_axes`, the schema; the four forms make the same axes; runner tests pass.

## P2.2 Rows, filling, names and collapsing (M)
- **Acceptance:**
  - `sweep.points` builds its points from the group's rows.
  - **Filling:** a name a row leaves out takes `quantities.static_values`' index for it, when it has one. With none, the row leaves it out, and the card's own value stands.
  - **Names:** a point's name is its tags in the names' order, a silent quantity's left out as now, filled ones included.
  - **Collapsing:** two rows with equal choices are collapsed into the first. The plan says "`<n>` point(s) given twice, kept once: `<names>`".
  - The `RESERVED` and clash checks are kept.
  - `sweep.kept` and its callers are deleted.
  - Test: the design plan's example `[{ pdf = ["a","b","c"], ptref = ["e","f"] }, { pdf = ["g","h"], pthat = ["i","j"] }]`, with `ptref` fixed at `e` and `pthat` at `i`, plans exactly 10 points. In order:

    ```
    a_e_i a_f_i b_e_i b_f_i c_e_i c_f_i g_e_i g_e_j h_e_i h_e_j
    ```
- **Files:** `framework/runner/sweep.py`; `tests/runner/test_sweeps.py`.
- **Check:** `python -m pytest -q tests/runner/test_sweeps.py tests/runner/test_run_sweep.py tests/runner/test_identity_golden.py tests/runner/test_identity_order.py`.
- **Seam:** `sweep.points` over a real `Errand` from `config.load`.
- **Blocked by:** P2.1.
- **Log:**
- 2026-11-30: **done**: rows, filling from fixed, names, collapsing; `sweep.kept` deleted; the design plan's example plans its 10 points in order.

## P2.3 The readers of `vary` (M)
- **Acceptance:** each of the 13 sites (00_Plan, Found while planning) is read and left right:
  - `tools.py:254`'s `together` skips a `Listed` (assumption 3), and V151's hint names `points` (`quantities.py:266-268`);
  - `totality` reads a `Listed` group's quantities as axes of their own (assumption 4);
  - `serials._swept` gives the names in first-appearance order;
  - `post.py:169`, `plot_data.py:204`, `report_plan.py:111`, `:366`, `plotdoc.py:154`, `:417` and `session.py:257` take a `Listed` as names, which each already does. Each gets a test only where none covers the `Listed` case (`grep -ln Listed tests/runner`).
  - Ranking marginals over a non-grid (the design plan's open question) get a test: a two-term expression's `statistics.csv`, ranked by `heimdall rank --by pdf`, gives a marginal per pdf value over the points that have it.
- **Files:** `framework/runner/tools.py`, `quantities.py`, `sweep_sets.py`, `serials.py`, and any of the others whose test fails; their tests.
- **Check:** `python -m pytest -q tests/runner -m 'not slow' -k "sweep or totality or serial or combine or post or rank or report_plan or plotdoc"`.
- **Seam:** each at its own function, with real plans and members.
- **Blocked by:** P2.2.
- **Log:**
- 2026-11-30: **done**: the readers take a product's axes as before and a sum's `Listed` as names; V151's hint names `points`. A two-term sum ranked by pdf gives a marginal per pdf value over its own points (test_sweeps).

## P2.4 Strings, hints and the live doc (S)
- **Acceptance:**
  - Every message, hint and docstring naming `vary`, listed rows or `exclude` names `points` or the grammar: `grep -rn "vary\|exclude" framework --include=*.py --include=*.toml`. The plot document's own `[axes].vary` key stays, as the document's.
  - `docs/live/points-grammar.md` is complete. Its "Stable pages need" names `sweeps.md` (rewritten in the grammar), `errand-file.md`'s example, `plots-sets.md`'s totality, `scale.md`, `validation.md`'s C3, and `client/CONTEXT.md`.
- **Files:** the strings found; `docs/live/points-grammar.md`.
- **Check:** `heimdall build --framework docs && python -m pytest -q tests/runner/test_docs.py tests/runner/test_config.py`.
- **Blocked by:** P2.3.
- **Log:**
- 2026-11-30: **done**: messages, hints and docstrings name `points`; `docs/live/points-grammar.md` (V453–V455).

## P2.5 The rewrite script, and the fixtures (M)
- **Acceptance:**
  - `forge/rewrites/cf03/rewrite.py` follows `work.md`'s six rules and round 04's script's modes: `--dry-run`, the write, `--verify`, `--files`, `--out`, `--work`. It rewrites in `configs/**/*.toml` and in records' snapshot configs (their `snapshot.toml` digests recomputed):

    | Old form | New form |
    |---|---|
    | `vary = ["a", "b"]` | `points = { a = "all", b = "all" }` |
    | a zip `["a", "b"]` | its rows `[{ a = "t1", b = "u1" }, …]` |
    | `vary = [{ points = [rows] }]` | its rows, a row's indices as tags |
    | `exclude = [2, 5]` | `"!<tag2>", "!<tag5>"` in each product naming that quantity, or `{ q = ["!…"] }` where `vary` named it bare |
    | `vary = []` | removed |

    A file it cannot rewrite on the parsed TOML and the text alike is listed by hand, and the write does not start.
  - Its `--verify` loads each rewritten file with today's `config.load`, plans every configuration with `--plan` (which writes nothing; I-187's list is read first), and compares with the dry run's `before-<time>.json` (taken by the old code at the dry run):
    - point names and order;
    - each point's identity;
    - the baseline digest.
  - **The fixtures:** the script runs on `tests/fixtures/work` (`--work`). Its 8 files are rewritten, and `--verify` passes on them. `tests/runner/test_identity_golden.py` passes unchanged. The fixtures are committed with the test that pins their rewrite (assumption: `tests/runner/test_sweeps.py`'s new test plans one of them and asserts its names).
- **Files:** `forge/rewrites/cf03/` (not committed), `tests/fixtures/work/configs/**`; `tests/runner/test_sweeps.py`.
- **Check:** `python forge/rewrites/cf03/rewrite.py --dry-run --work tests/fixtures/work --out forge/scratch/cf03 && python forge/rewrites/cf03/rewrite.py --work tests/fixtures/work --out forge/scratch/cf03 && python forge/rewrites/cf03/rewrite.py --verify --work tests/fixtures/work --out forge/scratch/cf03 && python -m pytest -q tests/runner/test_identity_golden.py tests/runner/test_sweeps.py`.
  - The dry run's `before-<time>.json` must be taken by the old code. So the script's dry run on the fixtures runs at the commit before P2.1. The step writes the script first, runs that dry run on a checkout of that commit (`git worktree add forge/scratch/cf03-old <commit>`), and keeps the record.
- **Blocked by:** P2.4.
- **Log:**
- 2026-11-30: **done**: the script written, the record taken at 01204a3, the 8 fixtures rewritten, `--verify` passes; test_identity_golden passes unchanged.

## P2.6 ⏸ The dry run over the work dirs (S)
- **Acceptance:**
  - At the commit before P2.1 (the worktree of P2.5), `rewrite.py --dry-run` runs over each work dir of `~/Himinbjorg/workdirs.toml`. It reads files only. It refuses a work dir with a live run (`heimdall runs`), and names each record by its time.
  - Its report names every file and change, and is given to the developer with the round's state.
  - **The round pauses here** for the write's order. Without it, P2.7 stays `not started`, and P3 goes on.
- **Files:** `forge/rewrites/cf03/report-<time>.txt`, `before-<time>.json`.
- **Check:** the report exists and lists each work dir's count of files and changes.
- **Blocked by:** P2.5.
- **Log:**
- 2026-11-30: **reported, paused for the write's order.** Record 20261130-133458, at ce4b7d4 (`forge/scratch/cf03-old`); report `forge/rewrites/cf03/report-20261130-133458.txt`. The first record (124442) was void (every plan failed: $HEIMDALL named this checkout) and is deleted; the script now runs the old code with $HEIMDALL its own. Fixes to the script, each found on the work dirs: a quantity's tags and exclude are read after its imports merge (`merged_of`), a file of configurations alone through its importers (`importers_of`), a compound's tags from its rows, a comment inside a `vary` kept above the new `points`, a bracket in a comment not counted, rows of one quantity each written as a product (a grid stays a grid). Work dir 1: 155 files (16 configs, 139 record snapshots, 138 digests), 6 by hand; work dir 2: 1 file, 1 by hand. Each file by hand is one the old code already refuses (legacy `[prelim]`, a pdf tag the quantity lacks, a file that does not parse). A check in scratch (the rewritten configs/ planned by today's code, `HEIMDALL_CONFIGS`): 78 of 79 configurations keep names, order, baseline and identities; one keeps its identities but renames 48 points (a sum names by first appearance; the old code by group). **Asked of the developer.**

## P2.7 The write, on the developer's order (S)
- **Acceptance:**
  - On the order, the script backs up exactly the files the report names (`forge/backups/cf03/`), refuses a work dir with a live run, and writes.
  - `--verify` passes against P2.6's record: names, order, identities and baselines.
  - `heimdall check` on each errand lists no new refusal.
- **Files:** the developer's work dirs, on order; `forge/backups/cf03/`.
- **Check:** `python forge/rewrites/cf03/rewrite.py --verify --work <each work dir>`.
- **Blocked by:** P2.6 and the developer's order.
- **Log:**
- 2026-11-30: **done**, on the developer's order (both work dirs). `--files` named the 156 files of record 20261130-133458 (a file by hand outside them no longer blocks). Backups `forge/backups/cf03/workdir-{1,2}-20261130-133458.tgz` (293 and 1 files: the rewritten and the snapshot digests). `--verify`: every file reads back as the dry run expected; 79 configurations keep names, order, identities and baseline but `eic2/zeus_validation:validation`, whose 48 renamed points the developer accepted. `heimdall check`: work dir 1 11 ok, 13 refused; work dir 2 1 ok, 3 refused; each refusal one the old code gives (`eic/h1_diffraction`'s set checked by the old code on the backup's file). The 7 files by hand are left as they were.

## P2.8 Pages of the new points, end to end (S)
- **Acceptance:** a slow integration test, at most 5,000 events a point, runs the design plan's example on the Demo fixture with its real quantities (four points at most), and draws its totality set. The test asserts the points' names and the pages' cells.
- **Files:** `tests/integration/test_sweep_points.py` (new, `slow`).
- **Check:** `python -m pytest -q tests/integration/test_sweep_points.py`.
- **Blocked by:** P2.5.
- **Log:**
- 2026-11-30: **done**: a two-term sum of 4 points (200 events each) runs, fills pT0Ref and pT̂min from fixed, and draws a page per PDF of two curves each; passes in 20 s.
