# Implementation round 08: presets, and an errand's name from its configurations

Status: planned 2026-11-14 against the code at `e6c695a`. Implemented 2026-11-15, every step done; waiting for review (stage 4).

Stage 3 of [work](../../../docs/rules/work.md). Source: [design plan 08](../../design_plans/08_config_defaults/00_Plan.md), its [Functional](../../design_plans/08_config_defaults/Functional.md) (the forms and the cases, not restated here) and [Design](../../design_plans/08_config_defaults/Design.md). Where this file and a design file disagree, this file is the later decision.

The implementing agent cannot ask. Every decision is below.

## The gate

| # | Question | Decided |
|---|---|---|
| Q1.1 | no stats options | a drawing measures nothing and only redraws; older statistics stay (2026-11-13) |
| Q1.2, Q1.3 | the preset | in Heimdall, laid under every config by default; `[file] presets = false` turns it off; a list names others; the config's own tables win, key by key (2026-11-13) |
| Q1.5 | `cfgs.<x>.name` | keeps its name; no new key (2026-11-13) |
| G9 | a Run's plot document | names its presets; a redraw reads them as they are now; the snapshot keeps a copy for `reproduce` (2026-11-14) |
| G12 | the report's default | listed in the preset as `[[report.section]]`, by two recipe features: `set = "*"` and a `stats` section's first set measured (2026-11-14) |
| A1 | approval of design plan 08 | yes (2026-11-14) |

**Assumptions that stand:**
1. No identity changes: a preset holds only `[stats]`, `[ranking]`, `[report]` and `[plot]`, none of which is in an identity (the golden test is in 1.2's check).
2. Every fixture config, unedited, gives its `--show-config`, plan, drawing and report as before: the fast suite unedited is the byte-for-byte check, with the exceptions each step names (a `--show-config` line naming `heimdall:default`).
3. Nothing in Himinbjorg changes; no work dir is written.
4. 03a's "no report recipe" row (its R10) is built here, in 2.2.

## Found while planning (verified at `e6c695a`)

- **`Metric.default` has more readers than the design lists.** Besides `statstable.metric_names` (`runner/statstable.py:74`) and `ranking.settings_of` (`stats/ranking.py:92`): `stats/table.py:30-33` (`default_metrics`, which is **default or shown or a gate**, so the preset's `[stats] metrics` must hold all three to keep the columns), `:77`, `:123`, `:105` (the sidecar writes `"default": m.default` for each metric), `ranking.TOLD` (`:463`), `bars.default_names` (`plot/figures/bars.py:141`, the per-page bar graphs' panels), and `heimdall explain metric` (`runner/house.py:211, 221`). → R3: each reads the preset's lists through one function; the sidecar's `default` key stays, computed from the preset, so the sidecar's format does not change.
- **`[file]` is read as `[config]`** (`config.py:512-516`), and the schema's keys are `[config.import]`, `[config.drop]`… (`schema/run.toml:37-86`); a v3 file's are described in `schema/v3.toml:16-17`. → `presets` is `[config.presets]` in `run.toml` and `presets` in `v3.toml`.
- **`_imports` returns early when a file imports nothing** (`config.py:847-851`), and refuses `drop` then. With a default preset, every file imports one. → R2: the early return is taken only for `presets = false` and no `import`.
- **`--show-config` names sources for quantities, tools and configurations** (the `origins` of `_imports`, `config.py:884`; read by `cli.show_config`, `cli.py:1458`). It does not name a source for `[stats]` or `[ranking]` keys today. → 1.2 extends `origins` with the preset's top tables, and `show_config` prints them; the log says what it changed.
- **The report's default** is `_sections` / `default_sections` / `default_recipe` (`report.py:313-337`), with `HEADLINE` (`:56`) and `_drawn_sets` (`:302`). The preset's three sections reproduce `_sections` exactly, which 2.2 checks as data before it checks the reports.
- **`[errand.name]` is `required = true`** (`schema/run.toml:99-101`), and `errand.name` is read in 41 lines of `framework/runner/` (`grep -n "errand.name" framework/runner/*.py`). 4.1 classifies each.
- **`_assignment_of`** (`config.py:808`) takes a file's folder under `configs/`, else its `[errand].assignment`, else the importer's; a preset has neither, so it gets the importer's with no code. **`_rebased`** (`:817`) rewrites path keys only; a preset holds none. 1.1's test shows both.

## Execution map

Test command, with the stack loaded: `taskset -c 0-5 nice -n 10 python -m pytest -q <files>`. One pytest session at a time; integration tests alone.

| # | Phase | Verified when | Blocked by | Size |
|---|---|---|---|---|
| 0 | [Baseline](P0_baseline.md) | rounds 05a and 05b closed; the fast suite's counts | rounds 05a, 05b | XS |
| 1 | [The resolver and `presets`](P1_presets.md) | `heimdall:` names resolve; `presets` is imported first; `--show-config` names it | 0 | S, 1.1–1.2 |
| 2 | [The preset's contents](P2_contents.md) | the registry flag gone; the fixtures' outputs as before; the report's sections from the preset; `presets = false` measures nothing | 1 | M, 2.1–2.3 |
| 3 | [Plot documents](P3_plotdoc.md) | a new document names its presets; an older one draws as before | 2 | S, 3.1 |
| 4 | [`[errand].name` optional](P4_errand_name.md) | Functional §2's rows; live doc; full suite | 0 | S, 4.1–4.2 |

Frontier: in order. Phase 4 needs only 0, and may run before 1.

**Milestones.** None mid-round. The round ends at 4.2.

## How a step is done

- **One concern per commit, staged by path.** Never `git add -A` or `-a`. Never push. The model's `Co-Authored-By:` line ends the message.
- **A test that proves a change fails on the old code first;** its first failing line goes in the log.
- **The live doc** is `docs/live/presets.md` (`affects: errand-file, settings-errand, settings-report, reports, plots-statistics`), begun at 1.1.
- **Mark the source** with ` · closed <step>` in the design file.
- **Write the log**; off-plan decisions to [Implementation_Notes](Implementation_Notes.md), findings to [Implementation_Issues](Implementation_Issues.md).

## When something does not fit

- A fixture's output changes where no step names it: the step is `blocked`, with the diff in Implementation_Issues.
- Fix inside the step's scope: fix it, note it. Outside it: an Implementation_Issues entry, the step `blocked`, go on.
- A test run fails or is interrupted: restore nothing; record the state.

## Decision log

| # | Decision | Chosen | Why |
|---|---|---|---|
| R1 | The resolver | in `_import_path` (`config.py:731`): a name starting `heimdall:` is `paths.heimdall_root() / "framework" / "presets" / f"{rest}.toml"`, refused when absent, listing `framework/presets/*.toml`; `[report].template` resolves through it too | Design P1 |
| R2 | `presets` | `[config.presets]` (`bool \| list`), absent = `["heimdall:default"]`; in `_imports`, `names = presets + imports`; the early return only for `presets = false` and no imports | Design P1, Found while planning |
| R3 | One owner for the defaults | `framework/presets/default.toml` holds `[stats] metrics` (today's `default_metrics()`: default, shown and gate metrics, in registry order) and `[ranking] metrics` (the `default` ones); `Metric.default` is removed; `defaults() -> dict`, read once a process, in a module both `framework/stats/` and `framework/runner/` may import (`framework/stats/presets.py`, since `stats` already imports only `runner.errors`; `tests/runner/test_imports.py` holds it) gives the lists to `explain`, `bars.default_names`, `ranking.TOLD` and the sidecar's `default` key | one fact, one owner; the sidecar keeps its format |
| R4 | What a preset may hold | `[stats]`, `[ranking]`, `[report]`, `[plot]`; anything else refused naming the preset and the table | Design P1 |
| R5 | `set = "*"` | in the recipe reader, a section with `set = "*"` is expanded over the sources' drawn sets (`_drawn_sets`), in order, `{set}` filled in its title; a `stats` section with no `set` takes the first set measured (`[stats] sets`, else the first drawn) | G12 |
| R6 | The default report's path | `default_recipe` and `default_sections` are removed once 2.2 shows the preset's sections give the same recipe for every fixture; `HEADLINE` stays, held equal to the preset's Leaderboard `stats` by a test | G12 |
| R7 | No sections | `presets = false` and no `[[report.section]]`: `heimdall report` refused, `no report sections: [file] presets = false and no [[report.section]]`, hint `write [[report.section]], or leave presets out`; `[plot] make_report` (03a) says `make_report: no report recipe; [report] or a preset gives one` and skips | Functional §1; 03a R10 |
| R8 | A plot document's presets | `[source] presets` (the resolved list, or `false`), written by `plotdoc`; `plotdoc.load` lays the presets' four tables under the document's own by the same merge `_imports` uses (factored into a function if it is not one); no key = `["heimdall:default"]` | G9 |
| R9 | An errand's name | `[errand.name]` loses `required`; with none, every configuration needs `name`, else refused naming it; `errand.name` is the shared name when all agree, else `None`; an errand-level reader with `None` raises Functional §2's refusal naming the command | Design P4 |
| R10 | `heimdall check` | lists every configuration with neither name | Functional §2 |

## Always / Never

- **Always:** a config that says nothing about presets gets what it got before; `--show-config` names `heimdall:default` as the source of what it gave.
- **Never:** a layer beyond the one preset (none from Himinbjorg, none from the work dir); a preset in Himinbjorg; a file's stem used as its errand's name.

## Progress

| Step | Status | Commit |
|---|---|---|
| 0.1 | done | b8f808c |
| 1.1 | done | b8f808c |
| 1.2 | done | 0ac4fe4 |
| 2.1 | done | 6dcf912 |
| 2.2 | done | 2188a90 |
| 2.3 | done | ca678b9 |
| 3.1 | done | 7cedbfc |
| 4.1 | done | 82515ab, f6e9d3f |
| 4.2 | done | (this commit) |

## The ledger

| Source | Item | Homed in |
|---|---|---|
| Functional §1 | `presets` absent, `false`, a list | 1.2 |
| Functional §1 | the preset's contents | 2.1 (lists), 2.2 (sections) |
| Functional §1 | the two recipe features | 2.2 (R5) |
| Functional §1 | every row of its table | 2.1–2.3 |
| Functional §1 | `--show-config` names the preset; `template = "heimdall:default"` | 1.2, 1.1 |
| Functional §1 | a Run's plot document records its presets | 3.1 |
| Functional §2 | every row | 4.1 |
| 03a R10 | "no report recipe" | 2.2 (R7) |
| Design § Overlaps | `make_report` in the preset | not this round (not asked) |
