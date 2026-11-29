# Review B's verdict: the configuration model (rounds 06, 07)

Stage 4, by a session that implemented neither round. Brief: [B](B_model.md). Reviewed at `591cf8c` (HEAD; the code is `8e43556`'s), 2026-11-29.

## The commit map

| Commit | Round | What |
|---|---|---|
| `a98d698` | 06 P2.1 | slots on the four model classes |
| `57f8384`, `8fcb149`, `e3f746d`, `2bfb4a9`, `668bf80`, `7f3be1b` | 06 P2.2 | `events`, `vary`, `fixed`, `folder`, `chain`, `seed` |
| `54e636e`, `8082899`, `42066f1` | 06 P2.3 | `Errand.configuration`/`pick`, `fixed`; `Tool.uses`, `card`, `output`; tests |
| `cb03a1f` | 06 P3.1, P3.2 | `parse` reads the file's own tables |
| `a1cd417` | 06 P3.3 | `--show-config`'s places |
| `756db8c` | 06 P3.4 | `v3.py` deleted |
| `1364802` | 06 P4.1, P4.2 | one `run.toml`, `v3.toml` and `run.v3.schema.json` gone |
| `30e56e0` | 06 P5 (untagged) | `plotdoc.known`'s stale `"tools"` string (Implementation_Issues) |
| `021c7e8` | 06 P5.1 | messages name the file's key path |
| `ed06939` | 06 P6.1 | I-91, the fixture's prose |
| `de6f5e2` | 06 P6.2 (untagged) | an unknown top-level table refused in the file that writes it (V402, V419) |
| `fb57b73` | 06 P6.3 | the live doc's last state |
| `3622b25` | 07 P1 (untagged) | the walk and its trees |
| `51a0211` | 07 P2 (untagged) | `figure_classes.toml`, `check_figure` |
| `5a897af` | 07 P3 (untagged) | figures parsed once; `_cached` |
| `b173eec` | 07 P4.2 | the live doc's last state |

`8db84ce` and `3d5a32e` sit between the two rounds in history. They belong to the live view (round 02's, on the developer's word; Progress of round 06 says so), so they are review E's.

The code read is HEAD's. Round 11 split `config.py` into `config_model.py`, `config_chain.py`, `config_check.py` and `config_imports.py`, and round 08/09 split `plot.py`, so the lines below are HEAD's.

## The suites

**Review A's counts, at `8e43556`** ([A's verdict](A_verdict.md)), each suite run alone:
- fast: 2908 passed, 11 skipped;
- integration, not slow: 206 passed;
- slow: 182 passed.

A's commit, `591cf8c`, adds only its verdict file, so the code is the same and the suites were not run again.

**This review's own tests,** run alone after A's sessions had ended (`ps` showed no pytest), at `591cf8c`: `test_identity_golden.py`, `test_library_key.py`, `test_schema_walk.py`, `test_figure_classes.py` and `test_ranking_settings.py`. 252 passed in 8 s. That they pass does not answer B1 or B3: `test_ranking_settings` asserts only that `centres` is stored, and `test_schema_walk` has no import.

**On the machine meanwhile:**
- review A's pytest sessions, while this review's planning probes ran; this review ran no pytest then;
- a user's run in a real study's work dir, 24 points ongoing, from 17:10. Load average 45 to 51 on 24 cores.

## Claim 1: the model changed no identity · holds

**Method.** I made two scratch worktrees, at `54b773c` (round 06's parent) and `b173eec` (round 07's last commit). Each one planned its own frozen fixture, copied into one scratch work dir (`forge/scratch/review_B/plan/`, the tests' shadow machine read only) through its own `config.load`, `sweep.points` and `tools.plan_point`. For each point I compared the full unmasked `identity`, `identity_parts`, `seed_basis`, `seed_rule`, the library key, and the plan's `seed_type` and `manual_seed`. Then I did the same at HEAD.

**Result.**
- 193 points at both commits, the same set, and no field of any point differs.
- At HEAD, 198 points (the five probes below included): none differs from `b173eec`.
- `tests/golden/` has no commit from `54b773c` to HEAD.

**Beyond the fixture.** Every fixture point has the seed rule `generator`, so `7f3be1b`'s merge of `seed_type` and `manual_seed` into one `seed` was not exercised by the golden file. Three configurations were added to the scratch `Demo/jets.toml`: `seed = 4242`, `seed = "random"`, and `seed = "manual"` over the `replica` quantity. They plan the same at all three commits:
- `["manual", 4242]`;
- `random`;
- `["manual", 1]`, `["manual", 2]`, `["manual", 3]`.

**My own first attempt** used a scratch root per checkout, and 8 points differed: Herwig, Sherpa and MadGraph, whose argv holds the prepare step's absolute `.cache/` path. That is I-135, as decided, and not this round's. With one root they are equal.

## Claim 2: every key allowed is read, every key read is allowed · two defects

**Method.** For each key of each `run.toml` table, I searched `framework/` for it as a string, then read each key no reader names. In the other direction, I took every `.get("k")`, `["k"]` and `.pop("k")` in `config*.py` and `plot_figures.py` and compared them with the schema's keys and tables. The figure classes' fields were compared with `check_figure`.

The keys no reader names as a string are read some other way:
- `heat`, `gutter`, `range` and `between` by dotted path (`plot_checks.py:348-350`, `plot_style.py:167`, the backend's style);
- the ranking keys by `stats/ranking.py:73-127`.

The keys read but not in the schema are almost all made by the loader itself:
- a quantity's `key`, `target`, `tags`, `values`, `styles` and `silent` come from `points` and `to` (`config_model.py:82-167`);
- `serial`'s `auto_mode` is checked by `config_chain._serial`.

Two keys are neither:

### B1 · `[stats] centres` is accepted, and nothing reads it · medium
- **Where:** `framework/schema/run.toml:1094`; the only call of a metric, `framework/stats/table.py:98`; the defaults it never overrides, `framework/stats/metrics.py:265`, `:440`.
- **What it promises:**
  - the schema's doc says "where a bin sits in x for tilt and roughness: its middle, or the centre of gravity";
  - `docs/stable/guide/plots-statistics.md:30` shows `centres = "mid" # or "barycentre"`.
- **What happens:**
  - `parse` stores it (`tests/runner/test_ranking_settings.py:71-77` asserts only that `errand.stats` holds it);
  - `metrics.evaluate(name, curve, pool=curves)` is the only call, and it never passes `centres_mode`;
  - so `tilt` and `log_ratio_roughness` always use `"mid"`.
- **Consequence:** a study that sets `barycentre` gets `mid` numbers, and nothing says so.
- **Proof:** `grep -rn 'centres_mode' framework` finds only the two signatures and their bodies, and `grep -rn 'metrics.evaluate(' framework` finds only `table.py:98`.
- **Origin:** older than these rounds (the key came with `fcab471`). Round 06's schema rewrite (`1364802`) carried it over, and claim 2 is where it shows.
- **Overlaps:** I-138's "keys read then ignored".

### B2 · `swept` is read, and the schema refuses it · low
- **Where:** `framework/runner/config.py:388` reads `table.get("swept", True)`, but `swept` is not a key of `[cfg]`.
- **Probe:** `swept = false` in a scratch `[cfgs.single]` is refused with `unknown key 'swept'`. Round 03 made it unknown (`a1c9913`), and round 06's rewrite of `parse` (`cb03a1f`) kept the read.
- **What is dead because of it:**
  - `Configuration.swept` is always True;
  - the check at `config.py:446-448` can never be reached, and its message names a key that is refused;
  - `config_model.py:368`'s filter `if c.swept` keeps everything;
  - `runs()`' docstring (`config_model.py:359`) says "every configuration not `swept = false`";
  - `--show-config` prints `swept: True` for a key the user cannot write (`session.py:256`).
- **Overlaps:** review A's round 03; I-138's dead branches.

## Claim 3: an unknown table is refused in the file that writes it, imports included · broken below the top level

### B3 · An imported file's nested unknown tables and keys are blamed on the importer · medium
- **Where:**
  - `framework/runner/config_imports.py:25-35` (`_form`) checks only an imported file's top-level tables;
  - every deeper check is the walk, run once on the merged tables (`framework/runner/config.py:197`), so its `where` is the importer's.
- **Contradicts:**
  - V421 ("A table the tree does not place is refused where it is written", `docs/stable/design/decisions/errand-file.md:46`);
  - `_form`'s own docstring ("refused where it is written, in this file or the one it imports").
- **Probe:** a scratch `Demo/probe.toml`, `Demo/jets.toml` with `[file] import = ["common"]`, and a scratch `Demo/common.toml`. Results:

  | In `common.toml` | Refusal | `where` names |
  |---|---|---|
  | `[prelim] a = 1` | `unknown table [prelim]` | `common.toml` ✓ (V419) |
  | `[cfgs.zz_base.typo] a = 1` | `unknown table [cfgs.zz_base.typo]` | `probe.toml: [cfgs.zz_base]` ✗ |
  | `[plot.bogus] a = 1` | `unknown table [plot.bogus]` | `probe.toml: [plot]` ✗ |
  | `[quantities.zz_q.bogus] a = 1` | `unknown table [quantities.zz_q.bogus]` | `probe.toml: [quantities.zz_q]` ✗ |
  | `[stats.bogus] a = 1` | `unknown table [stats.bogus]` | `probe.toml: [stats]` ✗ |
  | `[cfgs.zz_base] zz_unknown = 1` | `unknown key 'zz_unknown'` | `probe.toml: [cfgs.zz_base]` ✗ |

  The user is sent to a file that does not hold the key. The loader already knows which file gave each configuration, quantity and tool (`_imports`' `origins`), and the walk does not use it.
- **Untested:** `tests/runner/test_schema_walk.py` walks the fixture's files, and no fixture file imports another (`grep` finds no `import =` under `tests/fixtures/work/configs`).

## Claim 4: `figure_classes.toml` and `check_figure` apply the old rules · holds

**Method.** I made scratch worktrees at `3622b25` (the last `check_plot` with its `kind` branches) and `51a0211` (the classes as data). Both checked the same 6,234 figures with `config.check_plot`: 234 with a single key over one valid object, for each class and for no class, and 6,000 random combinations of 14 keys and their values.

**Result.**
- The same 86 figures pass and the same 6,148 are refused at both commits.
- Each of the 128 distinct message differences is a figure with two faults or more. The new order (only, the others' `own`, refuses, `pages_by`, needs, values, objects, labels) names another of its faults first. For example, a sheet with `objects` and no `pages` was "a sheet needs pages" and is now "a sheet takes no objects".
- No single-fault refusal changed but the article ("an overlay"), as the round logged.
- The metric class's `band`, `normalise` and `ratio` are refused with the same words at both commits. At HEAD they are `curves.band`, `curves.normalise` and `ratio`, round 09's paths (review C's).

## The sweeps (I-138), over the files the rounds touched

**Files:** `config.py` and its round-11 parts, `schema.py`, `run.toml`, `figure_classes.toml`, `plot_figures.py`, `plotdoc.py`, `tools.py`, `session.py`.

**Dead.**
- B2's `swept`.
- No function in `config*.py`, `schema.py` or `plot_figures.py` goes unused: each `def` has a caller in `framework/`.

**Duplicated** (low, none wrong today):
- `schema.FIGURE_OWN` and `schema.TABLES` (`framework/runner/schema.py:36-42`) are hand copies of `run.toml`'s `[figure]` keys and its key tables. They are equal today (compared by a script), but no test compares them.
- `config_check.DENSITIES` (`config_check.py:96`) is the list `run.toml:1092`'s doc spells out by hand.
- Defaults given twice, in code and in `run.toml`:
  - a tool's `shards` 1 (`config.py:291`);
  - a figure's class `"defined"` (`config_check.py:312`);
  - the ranking's `cost`, `aggregate` and `trim_min` (`stats/ranking.py:120-127`, a file these rounds did not touch).

**Design.**
- B1, a key read and then ignored; B3, a refusal that names the wrong file.
- `schema.write_json_schema` (`schema.py:562`) writes with `write_text`, not `write_atomic`. It is a generated checkout file, written by hand as `docs.py`'s pages are, so not a defect.
- `labels = "none"` in `figure_classes.toml` does nothing by itself. It relies on each such class having a `refuses` or an `only` rule for `labels`. All five such classes have one today, but no load-time check holds it.

**Silent fallbacks.** No `.get(…, default)` in the readers stands in for a key that should be refused. The defaults that remain are `run.toml`'s own, or the loader's for keys it derives (`uses` = the table's tag, by the schema's word).

**Stale module caches.**
- `schema.spec`, `figure_classes`, `style_keys`, `look_keys`, `tree` (`schema.py:49`, `:99`, `:158`, `:165`, `:228`) and `quantities.shipped_vocabulary` (`quantities.py:28`) are cached for the process, over shipped files only. A long-lived process (a queue's dispatcher, `runs -w`) would not see a checkout's schema change. Whether any of them loads an errand file in-process was not checked, so this stays unproven.
- `plot_figures._PARSED` compares a deep copy, so a changed table parses again: sound.

**Also found.** I-25 says rounds 03 to 05 removed `[file].master`. It is live: it is in `run.toml` (`[file.master]`), read at `config.py:183`, and resolved at `quantities.py:145` and `record_snapshot.py:42`. Either the issue's text is wrong or the removal was not done.

## What stays unproven

- **The library key:** no fixture point has one (`plan.library` is empty for all 193), so claim 1's comparison does not cover it. The evidence is `tests/runner/test_library_key.py`, green at HEAD. It was not compared across the rounds' commits.
- **The work dirs:** round 07's P4.1 found "0 new" refusals. This review read no real work dir.

## The verdict

**Not sound: three defects.**
- **B1, medium:** `[stats] centres` is ignored.
- **B3, medium:** an imported file's nested unknown table or key is refused naming the importer, against V421.
- **B2, low:** `swept`, a dead read and an unreachable branch.

The model's rename changed no identity or seed, the extra seed forms included, and the figure classes keep every single-fault rule and message. The I-25 contradiction is reported for the close to settle.
