# Round 04: the stages as units

Stage 3, for an agent that cannot ask. Source: [the restructure audit](../../audits/restructure/00_Index.md), file 01 (all), with 2.2 (`plot`'s one target form), 6.4 (statistics configured in one place), 7.1 (`stage/` out of `cli.py` and `plot.py`), 7.4 (`_draw_stage`, `cmd_plot`), G1, G2, and the issues I-46 and I-70 (its stage-selector part). Written 2026-11-16 against `fc70439`. **Approved:** 2026-11-16 ([the index](../00_Index.md)). Built on the developer's order, after round 03's close.

## The gate

From the index:
- **Q1.1:** stages as units, with `heimdall stats` back as a command.
- **Q1.2:** one stage key, `[errand] stages`, and `--stages`. The old switches go: `[errand] plot` and `stats`, a configuration's `plot` and `stats`, `[plot] statistics`, `[plot] make_report`, `--no-plot`, `--no-stats`, `--only` and `--stats-only`.
- **Q2.3:** `plot RUN… [--with FILE.toml]`, with the metavar `AE|AER` (G3). `--across` becomes a target, and `--style-sync` becomes `--with FILE --keep style` (N5).
- **G1:** flags only. `plot`, `stats` and `report` each run their own stage, `--stages` widens that, and the errand keys are read by `run` alone.
- **G2:** a stage is one step of a job, seven in order: `pre, points, combine, post, plot, stats, report`. The default is all but `report`.
- **G5:** the work-dir rewrite closes the round.
- **N5:** `--style-sync` becomes `--keep style`, because `plot` has a `--keep` already.
- **N7:** a registry entry whose recorded command line no longer parses is refused by `runs --resume` and `--again`, with no translation. This round is the first to delete a `run` flag, so it builds the refusal.

## Found while planning

- **`run_one` is the chain** (`cli.py:1886-2085`).
  - **Stops:** five `if halted(stage): return 6` copies, at `:2003`, `:2010`, `:2023`, `:2036` and `:2049`.
  - **Verdicts:** "pre failed: no point ran", "pre done", the points' count, "post failed" and "post done".
  - **The `finally`:** eight unsubscribes (`:2061-2085`).
  - **Their sources:** `STAGES` (`:986`) holds five names, and `stages_of` (`:989`) reads `--only` and `--stages`.
- **Each stage's work is already a function,** returning its own shape:
  - `post.run_pre` gives a bool;
  - `execute.run_points` gives `(done, failed, stopped)`;
  - `post.run_combined` gives the failed groups;
  - `post.run` gives a bool;
  - `draw_run` gives the failed pages.

  So a stage is an adapter to one `Outcome`.
- **Measuring without drawing exists:** `plot.measure` → `_measure` (`plot.py:2206-2257`) reads the pages with `Paint --ranges-only`, then `_tables` and `_metric_figures`. The plot stage decides between measuring in the same Paint pass (`table=True`), calling `measure`, or the metric figures alone (`plot.py:1903-1911`). Splitting them costs one more Paint pass, about 2–3 s of a 334–368 s statistics pass (I-168).
- **The metric figures are statistics' outputs** (`FIGURE_PLANS["metric"]`: `statistics/<set>/figures/…`), so they move with the stats stage.
- **The report draws for itself into its own cache** (`report.py` docstring, `:14-18`; `_draw_for`, `:2294`): whatever a source has not drawn or measured, and every section with `plot = {…}`, through `plot.draw(..., fallback=…)` and `plot.measure`. It never writes the source's `results/`. That is coordination already; the change is that it calls the stage functions, not `plot`'s internals.
- **`make_report`** is `report_after` (`cli.py:673-700`), called from `draw_document` inside the drawing's lock.
- **Compare figures** are drawn at the end of each configuration's `_draw_stage` (`plot.py:1913-1933`), so a sweep of N configurations draws one up to N times (I-46).
- **`plot` already has `--keep WHAT`** (`cli.py:146`; `cache` keeps the card checks). Q2.3's `--with FILE --keep` would give `--keep` two meanings, so it becomes the word `style` of the one `--keep` (N5, I-70).
- **`[errand] plot` and `[errand] stats` take a list of sets** as well as a bool (`schema/run.toml:198-219`). The list is the document's `[plot].draw` or `[stats].sets`. The rewrite moves the list there.
- **`[plot.statistics]`'s notes define metrics** by their old column names (`run.toml:998-1010`). `[plot.legend_metric]`'s `choices` list nine names by hand (`:1012-1015`).
- **`cmd_stats`** (`cli.py:2478`) is what `plot --stats-only` calls today. It is the stats stage's command.

## The design: the stage contract

`framework/runner/stages.py` (rank 4, beside `rankcmd`). The runner is one flat package until I-50 (round 11), and `test_imports` reads only `runner/*.py`, so a `stage/` subpackage would escape the rank check. The contract:

```python
STAGES = ("pre", "points", "combine", "post", "plot", "stats", "report")
DEFAULT = frozenset(STAGES) - {"report"}

@dataclass(frozen=True)
class Outcome:
    stage: str
    code: int        # 0 done, 1 failed, 6 halted (a stop or a pause)
    verdict: str     # the line the run says: "12 done, 0 failed, 3 skipped", "plot: 2 pages failed", "stats: kept"
    failed: int = 0  # the units that failed: points, groups, pages, sets

@dataclass
class Context:       # one job's: what every stage reads
    planned: Planned; stopper: execute.Stopper; bus: Bus; logs: bool
    rerun: bool; force: bool; narrowed: str | None; tally: runs.Tally

def run_stages(ctx: Context, names: frozenset[str]) -> list[Outcome]:
    """Each stage of STAGES in `names`, in order; a halt stops the walk (its Outcome code 6, the pause's verdict);
    a failed stage does not stop the later ones but `pre` (no point runs after a failed pre)."""
```

`stages.py` holds seven adapters, `run_pre(ctx)` … `run_report(ctx)`, each `-> Outcome`, each a few lines around the stage's work function:
- `post.run_pre`, `execute.run_points`, `post.run_combined` and `post.run` for the first four;
- `plot.draw` for `plot`;
- `measure.measure` for `stats`;
- `report.planned` and `report.build` for `report`, imported inside the function, as `cli.report_after` does today.

The statistics pass moves out of `plot.py` into `framework/runner/measure.py` (rank 4, importing `plot`, never imported by it):
- `own_stats`, `measures_nothing` and `NOTHING_MEASURED`;
- `_tables`, `_summary_work`, `STATS_PAGE_KEYS`, `measured`, `measure`, `_measure` and `_metric_figures`.

`cli.run_one` builds the `Context`, subscribes the views, calls `run_stages`, says the verdicts, and tears down. Its target is under 60 lines. `report` calls `plot.draw` and `measure.measure`, the stages' work functions, never `stages`, so there is no cycle.

## The execution map

| Phase | Verified when | Blocked by | Size |
|---|---|---|---|
| [P1 the contract](P1_contract.md) | `run_one` walks `run_stages`; every queue, pause and execute test passes unchanged | round 03's close | M |
| [P2 plot never measures](P2_split.md) | `plot` writes nothing under `statistics/`; the `stats` stage measures; `heimdall stats` is a command | P1 | M |
| [P3 one stage key](P3_one_key.md) | `[errand] stages` and `--stages` are the only selectors; the old keys and flags are unknown | P2 | M |
| [P4 plot's one target form](P4_targets.md) | `plot AE\|AER… [--with FILE] [--keep style]`; `<A>/<E>/across` a target; one positional form | P3 | M |
| [P5 report, compare, sheets](P5_report_compare.md) | the report reads the stages; a compare figure is drawn once a job | P4 | S |
| [P6 the rewrite](P6_rewrite.md) | the work dirs say `stages`, or nothing needed it | P5 | S (⏸ if non-empty) |

## How a step is done, the stop rule

As in [the index](../00_Index.md#how-a-step-is-done), with these:
- **The live doc** is `docs/live/stages.md` (`id: live-stages`, `affects: model, run-flow, plot-stage, plots, plots-statistics, reports, glossary, everyday`, issue `I-70`).
- **Regenerate** at every step that changes the schema or the parser.
- **The model page's row** "stage" is rewritten through the live doc's **Stable pages need** (G2). The stable page itself is not edited.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| `Outcome.code` | 0, 1, 6 as `run_one` returns today | the exit codes users and `runs` already read |
| A failed stage | the later stages still run, except after `pre` (as today: no point runs after a failed pre) | today's behaviour; a failed page does not stop the statistics of the pages that drew |
| `stats` after a `plot` that failed | measures the pages Paint read | as `_draw` with `table=True` does today |
| `--restat` | kept, on `run`, `plot` and `stats`; it means `Context.force` and acts only when `stats` is a stage of the job | it is the stats stage's own option, not a selector |
| `--only` | gone; `run CONFIG --stages post --rerun` reruns the post tools | Q1.2; `--rerun` with one stage does what `--only` did |
| `presets = false` with no `[stats]` | the stats stage says `stats: nothing measured: presets = false and no [stats]` and is `Outcome(code=0)` | the previous audit's Q1.1, which this keeps; a rule of the stage, not a switch |
| `--keep style` | writes the `--with` file's `[plot]` and `[stats]` into the Run's document, then draws | N5: one `--keep`, with `style` as one more word |
| `--replot` | gone: `--keep style` draws; `--keep style --plan` writes nothing and says what would change | one flag a meaning |
| `heimdall stats` | `stats AE\|AER… [--sets S] [--restat] [--plan] [--detach]`: an AER, or an AE (each of its Runs) | Q1.1, G3 |
| `[heimdall.<command>]` keys `no_plot`, `no_stats`, `only` and `stats_only` | gone with their flags; the rewrite turns `no_plot = true` into `stages` | they mirror the flags (`heimdall_flags`) |
| Where compare figures are drawn | once per job, after the last configuration's `plot` stage (`run`, a sweep), or after the last target (`plot`) | I-46 |

## Always / Never

- **Always:**
  - `stages.py` and `measure.py` never import `cli`; the `Context` carries what a stage needs;
  - `test_imports`' ranks hold;
  - the fixture Run's pages are byte for byte as before P2: PNG and PDF checksums under `results/`, compared before and after on the fixture work dir.
- **Never:** change what Paint draws, what a statistics table holds, or what the identity of a point hashes.

## Progress

| Phase | Status |
|---|---|
| P1 | done (before this session's P3) |
| P2 | done |
| P3 | done: 6d05b16, 299ca09, 680cd48 |
| P4 | done: 74ad20e |
| P5 | done: 6bfe480, de13e31 |
| P6 | P6.1 dry run done, the write ⏸ for the developer's word; P6.2 docs 522c350, suites run at the close |

## The ledger

| Audit item | Step |
|---|---|
| 01 1.1 the stages call each other | P1.1, P2.1, P2.2 |
| 01 1.2 measuring and drawing share a Paint pass | P2.1 (the cost measured) |
| 01 1.3 `run_one`'s copies | P1.2 |
| 01 1.4 ten switches in three places | P3.1, P3.2 |
| 01 1.5 compare figures and sheets | P5.2 |
| 02 2.2 `plot`'s target by flag | P4.1, P4.2 |
| 06 6.4 statistics in four places | P3.1 (`[plot] statistics`), P3.3 (`legend_metric` from the registry) |
| 07 7.1 the stages out of `cli.py` and `plot.py` (`stages.py`, `measure.py`) | P1.1, P2.1 |
| 07 7.4 `_draw_stage`'s branches, `cmd_plot`'s refusals | P2.1, P4.1 |
| I-46 compare figures once | P5.2 |
| I-70, the stage selector | P3.2 (`--keep` and `--plain` are round 05's) |
