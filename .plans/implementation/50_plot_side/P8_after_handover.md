# P8 · After the hand-over: stratum, the fixes, the crystallise

The developer's order, 2026-12-08: "Rename, as per latest conventions. Fix the things. Crystallise the docs."

## P8.1 A stat set's `cell` is its `stratum`

- **What:** the stats engine's `cell` (a point's stratum under `within`, `spec.stratum`, else "") is named `stratum` throughout: the rows' key and the stored column (`statistics.csv`, `leaderboard.csv`, `best_by_value.csv`, `observables/`, `robustness.csv`, `stats.table.STATISTIC_COLUMNS`), `Obs`, `PointLoss`, `Ranking`, the analyses' `(point, cell)` keys, `rank`'s JSON and boards, the summary's.
- **Conventions (code.md):** no rename table, no reader of the old column. The stored tables' format moves (`statstable.FORMAT`), so a table written before is skipped as older, saying `--restat` (V555's line), as round 42's were.
- **Kept:** a grid's cell (tables, heat maps, layout, the terminal's), and the batch.
- **`head_to_head = "<x>/<object>"`:** its first part was matched against the row's `cell`; it is matched against the stratum, its form unchanged, so no old form exists. Its docs say stratum (closes I-241).
- **Check:** the stats, rank, summary, report and view tests; ruff over the files touched.

## P8.2 The fixes

- ruff's four in `framework/` from before the round (`make check`'s scope).
- I-240: the draw-together test asserts what the stats stage writes for that errand since round 42.
- The scratch copy measured on the new stamps (after P8.1's format).
- The rewrite script's real run dropped: its dry run finds no old form in any work dir. Not added: `{cell}`'s and the other refusals stay as Z1 decided (see the finding below).

## P8.3 Crystallise (work.md § Crystallising)

Every live doc, the round's and those before it: verified against the code, merged into its owning stable page, decisions into their area files, the drift pages checked, the live docs deleted but README, `CRYSTAL.toml`'s commit set; one commit.

## To the developer

- **Finding:** code.md says an old form is refused "with no rename table"; round 50's Z1 asked each old form refused naming its new one (`config_check.RENAMED`, `plot_figures.RENAMED`, `groups.RETIRED`, `refuse_over_pages`, `plot_set_named`, `refuse_page_weights`). They stand as built; whether code.md or they change is yours.
- **Work dirs' restat:** with P8.1 every work dir's stat sets are older-format until measured again. Its command per work dir is said at the end; run on the developer's order.

## Progress
- **P8.1 done** (e4921f5): `cell` → `stratum` in the stats engine, its stored tables, rank's JSON, the summary; `stats.table.FORMAT` 5; `measure.stale` keeps to `ROUND_42 = 4` (else a declared-then-dropped set of format 4 would be removed as "before round 42"). A plot set's page rows (`statstable.tables`, reached only by `write_set`, which only tests call) fill it with the batch. Live doc `stratum.md`. Targeted: 748 + 52 passed after four test literals; docs: the two stable cases.
- **P8.2 ruff** (20c5380): clean over framework/. **I-240** (4157d45): asserts `statistics/all/`, passes.
- **P8.2 the scratch copy:** `forge/scratch/round50/` holds no `study_p21` (nor `study_p1`, `bytes/`) any more: nothing to restat. The format's effect is covered by test_statstable's refusal case and the stamp (statstable.NUMBERS_CODE holds stats/**).
- **P8.2 the script's real run:** not run; its dry runs (20261208-092006) found no old form in any work dir.
- **Finding:** `statstable.tables`/`write_set` (the plot-set page path) is reached by tests only since round 50 P1: dead in production. Not removed (outside the order).
- **P8.3 crystallise: done** (b64d9aa); test_docs 643 passed. Pages done:
  - pages done: plots-statistics (rewritten; Metrics moved to new `metrics` page), plots-summary, ranking (`heimdall u-res rank` moved to new `rank` page)
  - plots-style
  - plots, plots-sets, plots-figures, plots-data, outputs, overlay, paths, sweeps
  - plots-curves
  - scale (rewritten; Slurm moved to new `slurm` page), sites (new), setup/cluster (rewritten), setup/images (the shim)
  - errand-file, chains, internals/stages, runner (rank rows), the [cluster]/HEIMDALL_MACHINE names (housekeeping, outputs, layout, model, fresh-machine, environment, testing, stack, run-flow), everyday (groups, slurm, sites), housekeeping (archive)
  - run-flow (units, auto, locks, writers, merged points), identity (merged point, library seed, shard links), tools rivet/merge/delphes, tool-contract (core_weight, [copies], [shard], mergers), connections (copies)
  - run-queue (relaunch --queued-to, the grand queue), live-runs (shedding, --pause), runs-listing (recent first, runs JOB, --clean), events (point_events, requeued, forced, the draw step), watching (time left), provenance (requeued, merge.json)
  - plot-stage (inputs, jobs, stamps, batches and numbers from a set), plot-backends (own figures, layers, parts, jobs)
  - plots-across, engine (a curve measured), extending, data-model (Page, StatSet, Obs…), environment (TAB, roots, image vars), build-fixes (ROOT 6.42, xrootd, lib64), platforms, stack, base (iminuit), cxx-kits, fresh-machine
  - reports (views, bars as strata, default report, batches, its drawing), glossary (batch, cell, sets, observable, lens, stratum vs peer group, views' words, site/twin, shard/copies), validation (C5, C17), layout (sites, inbox, archives, build-images)
  - decisions: 104 notes into their areas (47 shortened to the cap), new decisions/cluster.md; V160, V162, V35, V31, V247, V492, V504 marked superseded. Drift pages: tools overview (mergers, hadd), docs-system (colour maps, views), views (time left), failures (merge counts), caches (the wait); tool folders' other changes were the command respelling
  - the cap: decisions/statistics split into decisions/stat-sets; run-flow's Run inputs moved to provenance; plots, runner, tool-contract trimmed; the card checks' cache into caches; V53 keeps v1's lesson
  - citations: doc:live-concurrency/shards → scale, site-role → cluster, stats-sets → plots-statistics, views → views; sync/twins/plot-off paths → slurm, sites, plots
- **Closed:** the Notes entry written (Round 50's P8).
