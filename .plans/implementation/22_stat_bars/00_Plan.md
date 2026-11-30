# Round 22: statistics without bar graphs; workers by affinity

Stage 3, for an agent that cannot ask. Written 2026-11-30 from [design plan 16](../../design_plans/16_mpl_only/00_Plan.md) (phase B: [P6 § B](../../design_plans/16_mpl_only/P6_statistics.md), [P4.1](../../design_plans/16_mpl_only/P4_mpl_native.md)), against `909c126`. The shared rules are in [mpl_common.md](../mpl_common.md). **Built only on the developer's order.** No identity, seed or rebuild is in it, so no step pauses.

## The gate

From design plan 16's gates (2026-11-30, all as recommended):

- **Q21.** `--no-stat-bars` skips the per-page bar graphs only: the images in `statistics/<set>/bars/`. The tables, the summary (with its TeX bars inside the ranking tables) and declared `metric` figures stay.
- **Q22.** The key is `[stats] bars = true | false` (default true); the flag is `--no-stat-bars` on `plot`, `stats` and `report`. The flag beats the key for that job.
- **Q23.** This round runs first, alone.
- **Q25.** mpl's pool takes `min(pages, cores of the affinity, [plot] workers)`, with `[plot] workers` defaulting to 4.

**Assumptions written for this round:**
1. The flag's value travels by a context variable of its own, `statstable.BARS: ContextVar[bool | None]` (None: the key decides), set in `cli._main` beside `flagged`. It is not put in `statstable.FLAGS`, because FLAGS are ranking keys: they go into the ranking's settings and its method record (`statstable.py:173-176`), and `bars` is not a ranking key.
2. Whether bars were drawn enters the set's stamp (`stamp_of`'s body gains `"bars"`). Turning bars on after a measure without them re-measures that set once, with no `--restat`.
3. A set measured without bars has no `bars/`, because `_tables` already clears the set's whole folder before measuring (`measure.py:58`, `plot._clear(numbers)`). Nothing new removes it.
4. `[plot] workers` is a plain integer ≥ 1, refused at `check` otherwise.

## Found while planning (at `909c126`)

- **The bar images' readers:** none but a person. Reports draw bars in TeX from `statistics.csv` (`report_plan.py:653`, `report_place.py:324-331`); the summary's ranking bars are TeX (`typeset._bar`); the plot stage's `--plan` line names `bars/` (`plot.py:371`), to be worded per the setting.
- **`bars.draw`** (`bars.py:1018-1040`) draws each page's image, counting each, then the summary. `write_set` calls it (`statstable.py:179-181`).
- **The stamp:** `stamp_of(pages, errand, set_, formats, measured)` (`statstable.py:50-65`); `_tables` calls it (`measure.py:52-53`).
- **The commands:** `plot` (`cli_parse.py:154`), `stats` (`:179`), `report` (`:221`); `cli.HEAD_TO_HEAD` (`cli.py:407`) names the same three, and `_main` sets `flagged` there (`:429-431`). A detached job re-runs its own argv (`cli_plot.py:221`, `:233`), so the flag reaches it with no work.
- **Completion** lists each command's flags (`complete.py:60-61`).
- **The pool:** `mpl/backend.draw` takes `os.cpu_count()` workers (`backend.py:87`), so a drawing started under `taskset -c 0-5` still forks one worker per core of the machine.
- **The last ids:** V467, I-204.

## The execution map

| Phase | Design | What | Verified when | Blocked by | Size |
|---|---|---|---|---|---|
| [P1](P1_bars_off.md) | P6 § B | the key, the flag, the stage honouring them, docs | a set measured without bars has its csv, json and summary and no `bars/`; bars on again redraws them without `--restat` | none | S |
| [P2](P2_workers.md) | P4.1 | the pool by affinity, capped by `[plot] workers` | a drawing under an affinity of 2 starts 2 workers | none | XS |

The fast suite runs at the end of P1, and both suites at the round's end.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| how the flag travels | `statstable.BARS`, its own context variable | FLAGS are ranking keys and land in the method record (assumption 1) |
| a stale `bars/` | left to `_tables`' clearing | it already clears the set's folder (assumption 3) |
| the stamp | gains `bars` | turning bars back on must redraw them |

## Always / Never

As [mpl_common.md](../mpl_common.md), and: never change what a bar graph looks like when it is drawn (the images with bars on are byte-identical to before).

## The ledger

| Source item | Home |
|---|---|
| design 16 § B.1 (key and flag) | P1.1 |
| design 16 § B.2 (the stage) | P1.2 |
| design 16 § B.3 (docs) | P1.3 |
| design 16 P4.1, Q25 (workers) | P2.1 |

## Progress

- 2026-11-30: written, not started. Waiting for the developer's order to build.
- 2026-12-01: built, P1 (`7d11c97`, `0f02ed4`, `c407859`, `a0257c1`) and P2 (`d94b373`). Round's end: fast suite 3322 passed, 3 skipped (7m22s); slow suite 186 passed (17m50s), both under `taskset -c 0-5 nice -n 10`. Lint and types clean. Deviations in [Implementation_Notes.md](Implementation_Notes.md). Waiting for its review by another session.
