# Implementation round 04: the statistics profile, and skipping what has not changed

Status: planned 2026-11-14 against the code at `e6c695a`. Implemented 2026-11-15, every step done (phase 1 after the developer's choice of the copy); waiting for review (stage 4) and the developer's OK of the profile.

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 04](../../design_plans/04_stats_efficiency/00_Plan.md), its [Functional](../../design_plans/04_stats_efficiency/Functional.md) (the profile report's contents and the skip's table, not restated here) and [Design](../../design_plans/04_stats_efficiency/Design.md). Its P3 (the fixes) and P4 (the store) are fog until the profile reports: they are **not** in this round. Each becomes a step of a later round, planned from `Profile.md` with its measured saving, on the developer's OK.

The implementing agent cannot ask. Every decision is below.

## The gate

| # | Question | Decided |
|---|---|---|
| Q6.1, Q6.2 | evidence | Runs on this machine may be used, on a copy in scratch (2026-11-13) |
| with Q1.1 | the skip | a drawing never clears statistics files it does not remake, and skips measuring when nothing that feeds the numbers changed (2026-11-13) |
| — | the store | decided after the profile (2026-11-13) |
| A1 | approval of design plan 04 | yes (2026-11-14) |
| A2 | which Run is profiled | yes (2026-11-14): the largest Run in points × pages that has statistics, among the work dirs Himinbjorg's `workdirs.toml` lists, chosen by the agent and named nowhere in the repo |

**Assumptions that stand:**
1. The profile changes no code and writes only to `forge/scratch/` and this round's `Profile.md`. A real study is never named in `Profile.md`: it gives sizes, not names.
2. The skip changes no number: a measured set's files are as today's, byte for byte.
3. No identity changes; nothing is rebuilt.

## Found while planning (verified at `e6c695a`)

- **`_tables` is shared** by a drawing (`_draw`, `plot.py:2037`) and the statistics pass (`_measure`, `:1993`), which `--stats-only` and a drawing with its own `[stats]` both reach (`_draw_stage`, `:1699-1700`). So "`--stats-only` always measures" cannot be decided inside `_tables` alone. → R3: `measure(..., force=False)`, set `True` by `cmd_stats`, passed down to `_tables`.
- **Paint's per-page numbers are `<page>.toml.stats.json`**, read by `stats/table.py:50-52`. The stamp hashes these files.
- **Metric figures are drawn after `_tables`, from the same per-page numbers** (`_metric_figures`, `plot.py:1996`), into `statistics/<set>/figures/` (`:1163`). On a skip, their inputs are unchanged, but their style may not be. → R5: on a skip they are drawn as today, so a style change reaches them; the byte-for-byte check of the skip covers `statistics.csv`, its sidecar, the bar graphs and the summary, and not `figures/`. This is the same folder round 03a's A2 decides for `--no-stats`.
- **The stamp's code list names `paper.py`,** which round 05 deletes. → R4: one tuple, `statstable.CODE_FILES`, and a test that every file it names exists, so 05 must change it when it deletes one.
- **The design's `_tables` line is `plot.py:1897`** at this commit (design says `:1895`), and `_clear(numbers)` is at `:1906`.
- **`.plans/` is tracked by git** (`git ls-files .plans`): `Profile.md` is committed, so it names no study.

## Execution map

Test command, with the stack loaded: `taskset -c 0-5 nice -n 10 python -m pytest -q <files>`. One pytest session at a time.

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 1 | [The profile](P1_profile.md) | `Profile.md` holds Functional P1's six items; the copy's statistics are unchanged | none | S, 1.1–1.4, no code |
| 2 | [The skip](P2_skip.md) | Functional P2's table holds on a fixture Run; live doc; full suite | none | S, 2.0–2.3 |

Frontier: 1.1 → 1.4, then 2.0 → 2.3. Phase 2 does not need the profile, but runs after it so the profile measures today's code.

**Milestones.** ⏸ after 1.4: the round reports `Profile.md`'s ranked fixes and goes on with phase 2. ⏸ at 2.3, the round's end: the fixes and the store are planned in a later round, on the developer's OK of the profile.

## How a step is done

- **One concern per commit, staged by path.** Never `git add -A` or `-a`. Never push. The model's `Co-Authored-By:` line ends the message.
- **Go light:** every command of the profile under `taskset -c 0-5 nice -n 10`.
- **A test that proves a change fails on the old code first;** its first failing line goes in the log.
- **The live doc** is `docs/live/plot-command.md`, shared with 03a and 03b (begun by whichever lands first; this round creates it if neither has). It gains the stamp's inputs and the two lines it prints.
- **Mark the source** with ` · closed <step>` in the design file.
- **Write the log**; off-plan decisions to [Implementation_Notes](Implementation_Notes.md), findings to [Implementation_Issues](Implementation_Issues.md).

## When something does not fit

- The copy names the work dir's path (1.1's grep): stop phase 1, write the match in Implementation_Issues, go on with phase 2.
- Any other fix inside the step's scope: fix it, note it. Outside it: an Implementation_Issues entry, the step `blocked`, go on.
- A test run fails or is interrupted: restore nothing; record the state.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | The stamp | `statistics/<set>/inputs.sha256`: the sha256 of a canonical JSON (`json.dumps(…, sort_keys=True, separators=(",", ":"))`) of `{"pages": [[name, sha256 of its stats.json], …] in name order, "stats": [stats], "ranking": [ranking], "own": the set's own ranking, "formats": formats_of(errand.plot), "code": CODE}` | Design P2 |
| R2 | When it is checked and written | in `_tables`, per set, after Paint has run and before `_clear(numbers)`: equal → `stats: <set>: unchanged since <mtime of the stamp>: kept`, the set skipped; else clear, measure, and write the stamp last | a stopped measurement leaves no stamp |
| R3 | Always measured | `--stats-only` (`cmd_stats` → `measure(force=True)` → `_tables(force=True)`) and `--restat` (a new `heimdall plot` flag, `dest="restat"`, in `NOT_PREFERENCES` as a mode) | Functional P2 |
| R4 | `CODE` | `statstable.CODE_FILES`: `framework/stats/*.py` (globbed), `framework/plot/figures/{bars,paper,typeset,webpage}.py`, `framework/runner/statstable.py`; one sha256 over their bytes in path order, computed once a process (`functools.cache`); a test asserts each named file exists | 05 deletes `paper.py` and must say so here |
| R5 | Metric figures on a skip | drawn as today | their inputs are the per-page numbers, unchanged; their style may have changed |
| R6 | A set with no stamp (measured before this round) | measured, and stamped | no stamp is no evidence |
| R7 | Where `Profile.md` lives | this round's folder, `.plans/implementation/04_stats_efficiency/Profile.md` | the design put it in the design folder; the round owns its findings |
| R8 | The profile's scripts | in the session's scratchpad, never in the repo; the report quotes the commands | Design P1 |

## Always / Never

- **Always:** a measured set's files byte for byte as today's; probes on a copy in `forge/scratch/`; going light.
- **Never:** code changed in phase 1; a write into a work dir; a fix of H1–H9 in this round; a store; a study's name in `Profile.md`.

## Progress

| Step | Status | Commit |
|---|---|---|
| 1.1 | done | (this commit) |
| 1.2 | done | (this commit) |
| 1.3 | done | (this commit) |
| 1.4 | done ⏸ | 641df9b |
| 2.0 | done | 3c47914 |
| 2.1 | done | 95053b8 |
| 2.2 | done | bf1fefb |
| 2.3 | done | 0f560a4 |

## The ledger

| Source | Item | Homed in |
|---|---|---|
| Functional P1 | items 1–4 | 1.2 |
| Functional P1 | item 5, the store's two numbers | 1.3 |
| Functional P1 | item 6, the ranked fixes | 1.4 |
| Functional P2 | the stamp; every row of its table; per set | 2.1, 2.2 |
| Functional P2 | the line beside `--no-stats`' | 2.2 |
| Design P3 | the fixes | Postponed: a later round, from `Profile.md` |
| Design P4 | the store | Postponed: a later round or design plan, from `Profile.md` |
