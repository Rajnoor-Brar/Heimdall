# Issues

Pending work, one issue a task: what, why, done when. Rules: [work](../docs/rules/work.md), whose pipeline ends every round here and in [Notes](Notes.md). Rebuilt 2026-11-02, each checked against the code; round 1's leftovers merged 2026-11-09; the restructure rounds' 2026-11-29, re-checked at `176de36`; the five reviews of rounds 01–12 filed 2026-11-29 (I-186–I-200; the verdicts are the reviews of 2026-11-29, in git at the close of the wrap-up's reviews (`.plans/design_plans/13_wrap_up/reviews/<X>_verdict.md`)).

**Status:** `open` · `decision` (waits for the developer) · `blocked` · `held` (ask first) · `idea`. **Priority:** P1 this cycle · P2 next · P3 when convenient.

**Next:** the wrap-up's rounds 13 to 20, in its [design plan](design_plans/13_wrap_up/00_Plan.md)'s order; each issue's round is there. **Order of phases:** 2 safety net (I-13, I-76, I-77, I-129, I-138, I-164, I-170, I-178, I-183) → 4 retirements (I-25, I-29, I-30, I-68) → 5 session and CLI (I-100, I-101, I-131, I-132, I-139, I-160, I-166, I-167, I-172, I-184) → 6 plot model (I-41, I-44, I-48, I-97, I-99, I-133, I-162, I-169, I-185) → 7 packages (I-50–52) → 8 stack (I-55–66, I-88) → 9 roots, cluster images (I-75, I-86) → 10 throughput (I-95, I-96, I-98, I-67, I-102, I-168) → 11 physics (I-103, I-104). Phase 3 (one dialect) is done by the restructure rounds (2026-11-23 to 29). Their record: `git show 85ce241:.plans/Notes.md`. Parked: I-80, I-82, I-85, I-87, I-81.

**Decided (2026-10-25), standing:** drop v2 (a work dir's `configs/legacy/` stays as history) · `plot.toml` stays a drawing's source · retire `plot_points`, old documents still draw · delete the yoda backend, mpl may drift from mkhtml · `[heimdall]` keeps preference switches only · `editor/` stays · doctor's row goes to Himinbjorg, published on purpose · downloads to `<root>/downloads/` · identity golden file approved · `--logs` and `--journal` stay as shorthands · plan inside the image · Herwig for MadGraph, plus MG5aMC_PY8.

## Next pieces

### I-150 Update work dir 2's cards for final configs · P3 · held
Work dir 2's Lambda card (its copy of the Decay fixture's card) sets `HeavyIon:SigFitNGen` twice (`= 200`, then `= 0`), which a `free` folder now refuses at `--plan` (V269). The developer chose 200 for the Decay fixture and left work dir 2 for later (2026-11-09). It has no records, so nothing is remade. **Done when:** on the developer's order, the card is backed up and its `= 0` line deleted, and `heimdall run … --plan` of its configurations plans.

### I-130 The points library on a real work dir · P2 · decision
`adopt` ran on 2026-11-09 over a real work dir's 42 Runs (886 entries; its 274 duplicates were byte-identical, same seed, and pruned): `verify` clean, every Run's `status` and drawable points the same as before ([identity](../docs/stable/internals/identity.md)). A first try that day broke `plot` and the Run numbering and was reverted from its snapshot; the fixes are V263, V267. Left: `library = "only"` keeps a Run's `logs/` and `run.jsonl` in `records/<A>/<E>/<R>/` (the plan said no folder). **Done when:** the developer has confirmed where an `"only"` Run's log lives.

### I-136 The scoring, read by the developer · P1 · decision
Built 2026-11-07 and never read by the developer. Yours: read one real Run's `statistics/<set>/summary.pdf`; accept or reject each rule the implementer chose alone, defaults first: weights precedence (figure `weight` > first glob > 1), data pages beating curve-measured pages in a mixed table, an Errand's row over only the pages every Run has; then the opt-in ones (`mad`'s floor at 10 % of the good-to-bad span, `median` floored at \|good\|, `promethee` q = 0.1 and p = 1.0, `topsis` as 1 − closeness, `fisher`'s p capped at 1e-300, no renormalisation of a merged file, marginals over (cell, point) scores). Also: `[figure].weight` is checked but the summary never reads it (read it, or refuse the key); keep or drop the `<metric>:crossed` table and `statistics.csv`'s `area` column. **Done when:** each rule is a decision note or an issue, and the summary is read. In part answered by the Grand Ranking (2026-11-11, its record in `git show 85ce241:.plans/Notes.md`): figure weights read, the crossed table opt-in, marginals redesigned. To read: B1–B4 rescored into `~/Himinbjorg/forge/scratch/grand-ranking/after/<B>/` (each `summary.pdf`, `.html`), a report of B1 and B4 in `report/out/report.pdf`; the comparison with each Run's old summary in that record.


### I-155 A flat leaderboard judges "the same reference" by its label · P2 · decision
**Cause:** `ranking._flat` (`stats/ranking.py:655`) compares each cell's (object, `reference` label); the label is "data" or the first curve's, not which histogram. **A user sees:** cells measured against different data under one label (two beams, two energies) ranked as one order, a point's rank saying more of its cell than of itself, and the record saying "the same reference", untrue. `test_plot_stage.py`'s em and ep cells are a case. **Urgency:** medium: a multi-beam study gets a wrong order silently. **Size:** a proper plan: the reference's identity (its path, or a hash of its bins) as a table column (`stats/table.py`), a format-4 table and sidecar, today's label rule kept for older tables and said in the record. **Done when:** two cells with different data under one label are banded, and the record says why.

### I-178 `test_the_runs_together_by_their_marks` fails in the fast suite and passes in its file · P3 · open
Seen in round 09's full suite and round 10's fast suite; `tests/integration/test_plot_stage.py` alone passes, and the test alone passes. The failing line compares page documents after the mark is cleared with never-marked ones, so an earlier file leaves state it reads (a scratch root, a plot document, `Demo`'s across document). The fast suite deselects it. **Done when:** the pair is rerun until it fails, the two dicts diffed, the cause fixed and the deselection gone.

### I-154 An errand's Run row counts its vetoed points · P3 · open
**Cause:** `rankcmd.runs_of` (`runner/rankcmd.py`, its `good` list) takes every point with a finite loss, vetoed or not, for the Run's loss and its best. **A user sees:** with `gates = true` only, `rank` over an errand's Runs can name a vetoed point a Run's "best" and average vetoed losses in, while the leaderboard calls it vetoed. **Urgency:** low: gates on and an errand-level `rank`. **Size:** quick fix and one decision: the best is the rank-1 point, the loss over passing points, the vetoed counted beside. **Done when:** a vetoed point is never a Run's best.

### I-156 The per-metric detail tables average with their own mean · P3 · open
**Cause:** `bars._ranking`, `_crossed`, `_table_of` (`plot/figures/bars.py:375`, `:406`, `:461`) average pages with `bars._mean`, unweighted; their notes (`RANKING_NOTE`, `TABLE_NOTE`, `CROSSED_NOTE`) state the rule in prose, where the engine's record should. **A user sees:** with figure weights or `[ranking].weights`, a metric's own section gives a point a number weighted unlike the leaderboard's, and its "Made by" does not say page weights are left out. **Urgency:** low: detail is opt-in, weights rare. **Size:** light planning: the engine returns each point's per-metric mean over pages with page weights, as it returns `values`, and records it; bars draws that and drops `_mean` and the three notes. **Done when:** the detail tables read the engine's numbers.

### I-159 Retune the thresholds on real studies · P3 · decision
V254's thresholds were kept by the Grand Ranking. On B1–B4 every ordinary point is past bad on χ²/ndf and tilt; `poisson_dev` owns 20–41 % of an ordinary point's squared loss and `tilt` 26–31 %; `pull_autocorr` 0.2–1.1 % and `log_ratio_roughness` 3.2–5.5 %, so neither of those needs a retune. `log_dev_shrunk`'s τ is nearly mute against data with 10–20 % errors (2–5 %). **Yours:** the target a threshold is tuned to (a true curve's percentile, a study's spread). **Done when:** decided, and the registry's `why` says the target.


### I-180 Work dir 2's conflicts · P3 · held
Work dir 2 (a git repository, `workdirs.toml`'s second since 2026-11-29) had uncommitted changes in its `Makefile` and three configurations when round 03 rewrote it; three files stay unreadable (round 03's P1 log, git `b0459bc`). One configuration, restored in round 09 from its backup, keeps its old non-look keys and fails `heimdall check`. **Done when:** the developer resolves the conflicts in their own git, then `forge/rewrites/03/rewrite.py --files …`, round 04's and `forge/rewrites/09/rewrite.py --files …` are run on those files alone.

### I-181 Work dir 1's files that fail `heimdall check` · P3 · held
The study's own: 16 errand files (round 03); three plot documents refused for `backend = "yoda"` and a `color` key; `configs/legacy/*` (v2, `[prelim]`, imported by v3 files); 7 comment lines naming old options; a missing import. Seen again by round 04's `--verify` (2026-11-29, `forge/rewrites/04/verify.txt`): 47 configurations in an untracked assignment folder name another assignment in `[errand].assignment`, 12 name a pdf that is no value of `[quantities.pdf]`, 8 a missing import. **Done when:** the developer fixes or deletes them; they are not Heimdall's to change.

### I-182 Work dir 1's round 09 backup was partial · P3 · held
Round 09's seam overwrote the backup; it was rebuilt for 408 of 415 files and is deleted with the other backups (2026-11-29, G19). The 7 not recovered (two configurations, two snapshot configs, three plot documents) are listed in `forge/rewrites/09/workdir-1-unrecovered.txt`. **Done when:** the developer accepts them as written, or restores them from the study's own git.

### I-183 A rewrite of a work dir checks for live runs · P2 · open
Round 09 wrote a work dir under a live run; no `forge/rewrites/<round>/rewrite.py` checks. Review A and C (2026-11-29): `forge/rewrites/03/rewrite.py` no longer runs (`ImportError: migrate`), and its text pass rewrites a file of merge-conflict markers and prose inside a `"""` string; `09/rewrite.py` lets a second `--dry-run` empty `before-<n>.json`, so `--verify` then passes on 0 files; its `--files` writes in place, with no backup and no live-run check (I-180 names it). **Done when:** `work.md`'s rewrite procedure says a write first reads `heimdall runs` and refuses a work dir with a live run in it, refuses a file no TOML parser reads, backs up whatever it writes (`--files` too), never lets a later dry run overwrite an earlier record, a seam never shares a path with a real backup, and a dry run calls no command whose `--plan` writes (I-187).

### I-184 `status.jsonl`: one file a run · P3 · open
`--journal`'s `status.jsonl` is appended run after run, and `watch --file` scans it for its last run; `run.jsonl` is one file a run already, with its window (round 02). **Done when:** `status.jsonl` follows `run.jsonl`, and the roughly ten tests that read it are moved.

### I-185 Secondary axes in both backends · P3 · open
`axes.secondary = { x = "<expr>" }`, drawn by matplotlib's `secondary_xaxis(functions=…)` and Paint's `TGaxis` (Q5.3 of the restructure audit; round 08's Postponed). **Done when:** both backends draw it, with tests in both.

## From the reviews of rounds 01–12 (2026-11-29)

Each proven by its review, with the proof in its verdict (reviews of 2026-11-29, in git at the close of the wrap-up's reviews (`.plans/design_plans/13_wrap_up/reviews/<X>_verdict.md`)). Its round is the wrap-up plan's.

### I-186 A queue ask overwrites a pending one: a cancelled job runs · P1 · open
`runs.ask_queue` replaces a waiter's `<id>.queue.json` whole; `queue_run` and `queue_sweep` with `--priority` (`session_queue.py:135`, `:234`) and `stop --hold` (`cli_runs.py:59`) write it without looking, where only `jobqueue.prioritise` refuses a pending ask (`jobqueue.py:76-79`). Review E ran it: `runs --cancel` said the job leaves unrun, a `--priority` ask came within the 5 s poll, and the job ran, `verdict done`. **Done when:** no writer replaces a pending ask (it is refused, or the asks are kept in order), and a test with real workers cancels then prioritises.

### I-187 `--plan` writes: `cluster`, `report --init`; `clean --plan --yes` taken · P2 · open
Against V434. `cluster.submit` (`cluster.py:250-319`) makes `records/<A>/<E>/<R>/cluster/<stamp>/` and its scripts under `--plan`, which also moves the next Run's number; `cmd_report`'s `--init` branch (`cli_plot.py:56-67`) writes the recipe before `--plan` is read; `cmd_clean` (`cli_house.py:156`) never refuses `--plan` with `--yes`, as `library` does. **Decided (2026-11-29):** `cluster --plan` writes nothing and prints each script's text with the sbatch lines. **Done when:** so, and a test runs every command's `--plan` under a read-only work dir.

### I-188 `[errand] stages = ["plot"]` is a job where `--stages plot` is a look · P2 · open
Whether a run only looks is decided three times: `session_plan.looks` (`:130-132`) and `session.run_command` (`:93`) read `--stages` alone, `run_one` (`:343-346`) the configuration too. So the key configures, registers a job and rewrites `config/snapshot.toml`, and takes `--detach` and `--queued-to`, which the flag refuses. Also `run_stages`' verdict (`stages.py:218`) names the stages asked, not run: `combine done` and `pre, post done` where nothing ran. **Done when:** one function decides a look from both, the key and the flag behave alike, and the verdict names what ran.

### I-189 A queued sweep draws a compare figure once per member · P3 · open
A member worker keeps `compares=True` (`stages.py:52`, `:163-164`), so once all are complete each member draws it; an in-process sweep draws it once (`session.py:211`, `:223-224`). **Decided (2026-11-29):** once a job: the sweep's last member draws it; `plot-stage.md:50`'s "each of its configurations' stages" is corrected. **Done when:** so, tested on a queued sweep, not on `draw_compares`.

### I-190 The live view is taller than a terminal below about 72 columns · P2 · open
`LiveView.render` (`watch.py:399-431`) counts a tool row as one line, but rich wraps a `Table.grid` that does not fit, so a frame takes 35 rows of 24 at 56–68 columns, `crop` cuts the bottom and the keys row goes first; at 40 columns the summary wraps too. The tests render at 100. **Done when:** a row never wraps (below its width the bar goes, then the rate), the keys row is always last, and tests render at 40, 60 and 80.

### I-191 A refusal names the wrong file: an import's nested keys, a `-D` key · P2 · open
`config_imports._form` (`:25-35`) checks an imported file's top-level tables only; the walk runs once on the merged tables (`config.py:197`), so `[cfgs.x.typo]`, `[plot.bogus]`, `[quantities.q.bogus]`, `[stats.bogus]` or an unknown key in an imported file are refused naming the importer, against V421; the loader's `origins` know the file. Alike, `-D errand.tag=x` is refused as `where: <file>: [errand]`. No fixture file imports another. **Done when:** each names the file, or the command line, that wrote it, with a fixture that imports.

### I-192 `[stats] centres` is accepted and read by nothing · P2 · open
`run.toml:1094` and `plots-statistics.md:30` offer `"mid"` or `"barycentre"`; the one call of a metric, `stats/table.py:98`, never passes `centres_mode`, so `tilt` and `log_ratio_roughness` always use `mid` (`metrics.py:265`, `:440`). Its test asserts only that it is stored. **Done when:** it reaches the metrics, with a test whose number moves, or the key goes.

### I-193 Hints that name removed or refused forms · P2 · open
- `stages.run_plot` (`:166-169`) says `heimdall plot <A>/<E> --across`; `plot` takes `<A>/<E>/across`. Printed on every run with `[plot.across]`.
- The curves-alike note (`sweep_sets.py:750-752`) advises a set `style = { curves = { palette = … } }`, which a set refuses; `test_sweeps.py:257-258, 311-312` pin the text.
- `plot_style.py:270` `heimdall plot --style` (it is `overlay`'s); `tools_folders.py:3` `heimdall tool new` (`tools`); `cmd_report`'s docstring `--list` (`--plan`); `cli_parse.py:242`'s `explain` example `plot.y_gutter` (`plot.axes.y.gutter`), so `docs/reference/commands.md:130`; `data-model.md:12`'s `tag` (`mark`).

**Done when:** each says a form that works, and a test parses every `heimdall …` text in `framework/` against `cli_parse.parser()`.

### I-194 An old record's `tag` file is ignored; `[labels] tag` becomes a label · P3 · open
`record_snapshot.read_labels` (`:220`) reads only `mark`, so a pre-round-10 record's `tag` file loses its mark and labels with nothing said, and `tag` passes `check_label_key`. No work dir holds such a file (checked 2026-11-29); a copied or cluster `records/` could. **Decided (2026-11-29):** both are refused when read, naming the file. **Done when:** so, tested.

### I-195 The runner takes style values Paint refuses · P3 · open
`check_style` (`plot_style.py:80`) bounds only the alphas, `axes.symlog_linear` and `output.aspect`; Paint's `readStyle` (`Style.hh:281`, `:315-317`) refuses `frame_width` ≤ 0, `dpi` or `size` ≤ 0, `ratio.heights` ≤ 0 and `ratio.gap` < 0, so such a configuration passes `check` and `--plan` and fails at its drawing, in both backends. Paint's message still names `page` (now `output`). **Done when:** the bounds have one source both read, refused at `check`.

### I-196 What no test pins · P2 · open
- An identity's hash and a seed's value: the golden file pins `identity_parts` only, not `identity()`'s dump and sha256, nor `seed_basis` or `seed_of` (review D; a change to either passes every test).
- `jobqueue.wait_turn`'s exits "the entry is gone" (`:172-174`) and "left the queue and was its head" (`:185-187`): either made `continue` hangs a queued run, and the fast suite passes.
- `test_plot.py:1234-1249` (round 04) fakes the errand, figure and configurations with `SimpleNamespace`, against the fakes invariant.
- `test_gates_p1.values`' histogram and profile branches meet no object of the references (all `Estimate`).

**Done when:** each has a test that fails when it breaks; the fakes are the real types; the dead branches go.

### I-197 The registry on a shared or killed Himinbjorg · P3 · open
`runs.queue_lock` (`runs.py:590`) is one `<runs>/.queue.lock` the first user owns, so a second user's `--queued-to` raises `PermissionError`; queues never cross users, so a lock a user is enough. `runs._write` (`:268`) leaves `<id>.json.<pid>.<tid>.tmp` when killed mid-write, and `prune` (`:418-440`) never removes one; `_write` is `record.write_atomic`'s body again. `jobqueue.ask_dispatch`, `ask_cancel`, `ask_hold` differ in one word. **Done when:** a lock a user, `prune` takes old `.tmp` files, one atomic writer, one ask writer.

### I-198 A full disk is a traceback, and nothing checks free space · P2 · open
On 2026-11-29 a full `/` made `heimdall plot <A>/<E>/<R>` die in `stages.drawing` (`open(folder / ".drawing.lock", "a+")`, `stages.py:352`) with three chained `OSError: [Errno 28]` tracebacks. Nothing in `framework/runner/` checks free space (`statvfs`, `disk_usage`: none). **Done when:** `ENOSPC` anywhere is said as one line naming the path and the free space, exit non-zero; a run or a drawing refuses to begin below a floor (`machine.toml`, default 1 GB) and says what it needs.

### I-199 Writes past `write_atomic` · P3 · open
`plotdoc.write_across` (`:752`) writes the across document in place; `stats/table.py:134`, `:139` write `statistics.csv` and its sidecar one after the other (a kill between leaves a csv `table.sidecar` refuses as format 1); `cluster.py:269, 280, 286` the scripts; `measure.py:83` a set's stamp (harmless: a torn stamp mismatches). **Done when:** each is written whole, the csv and sidecar as one.

### I-200 The reviews' dead and duplicated code · P3 · open
- **Dead:** `swept` (`config.py:388` reads a key the schema refuses, so `Configuration.swept`, `config.py:446-448`, `config_model.py:359, 368` and `--show-config`'s `swept: True` are dead); `plot_style.without_look`; Paint's integer branch of `curves.palette` (`Style.hh:249`); `complete.CD_DIRS`; `config_check.CLUSTER_JOB_KEYS`; read by tests only: `knowledge.PAGE_CAP`, `ROW_CAP`, `CONTEXT_CAP`, `plotdoc.KNOWN`, `report_sources.HEADLINE`.
- **Twice:** the keep words (`cli_parse.KEEPS`, `paths.KEEP_WORDS`, `KEEP_HELP`); `library`'s actions in `choices` and its help; `schema.FIGURE_OWN` and `TABLES`, hand copies of `run.toml`; `config_check.DENSITIES`; defaults in code and `run.toml` (a tool's `shards`, a figure's class, the ranking's `cost`, `aggregate`, `trim_min`); the colour pattern (`sweep_sets.COLOUR`, `palettes.COLOUR`, `Draw.hh:93`, `Style.hh:233`); `plotdoc.py:402-408` and `:712-718`.
- **Said nowhere:** `setup --git`'s help omits `yes`; `bifrost --shell`'s and `image`'s choices are in no help.
- **Placed wrong:** `plot.py`'s `metric_label`, `metric_pages` are the stats stage's (`measure`); `labels = "none"` in `figure_classes.toml` relies, unchecked, on a `refuses` or `only` rule.

**Done when:** each is gone, made one, said, or moved.

## Safety net

### I-07 Task L's checks by hand · P1 · open
By hand on the lab PC: a run, `d`, close the terminal; `heimdall runs`, `watch` (`q`), `runs` again; the same over ssh. And after a real reboot, `heimdall runs --resume-queue` on a sweep's queue: its test fakes the relaunch, so a sweep member's own command (`--sweep-member KEY --queued-to ID --detach`) has never run. **Done when:** the verdict shows in each, and the requeued sweep finishes in order.

### I-13 Static checks · P2 · open
No `pyproject.toml`, ruff or mypy. **Done when:** ruff (report-only, then enforcing) and mypy on new modules, first `runs.py` (`RunEntry`, `RunState`) and `record.py`, where a wrong key costs most, and `make check` = ruff + import layers + fast suite.

### I-129 Tests that list live runs see the machine's own · P2 · open
`heimdall runs` finds a run by its watch socket, which no test directory scopes, so a run of the user's that is live on the machine is `[1]` in a test's listing. `test_detached_runs.py` now finds its own block by its pid; `test_cluster.py:298` and the first listing of `test_detached_runs.py` read the whole listing. **Done when:** the sockets a test's runs open and read are the test's own (a root variable `conftest` sets), or each such test names its run by pid, and none depends on the machine being idle.

### I-135 Fixture identities hash an absolute cache path · P2 · decided
`{prepared}`, a prepare step's absolute `.cache/` path, is in the argv of `sherpa`, `herwig` and `madgraph` (`framework/tools/*/tool.toml`), so it is in their identities: a moved work dir or another checkout reruns every such point, and two clones' library entries never pool. The library key is the identity, so the key cannot drop it alone. **Decided (2026-11-29):** nothing now; `{prepared}` hashes as a token with the next identity change that reruns these points anyway. **Done when:** that change lands, and the golden file says so.

### I-76 Tests independent of their order · P2 · open
Every test shares one scratch work dir whose records accumulate. **Done when:** a writing test has its own copy, and `pytest -n` works.

### I-77 Tests a conda-base root skips · P3 · open
Seven shell tests know only a venv. `test_v3`'s schema test needs `jsonschema`. `test_the_old_way_is_apt_and_a_venv` fails on a conda root, as it asserts "pixi" appears nowhere and the path holds it. The old-way test is skipped on a conda root until the base is decided. **Done when:** they run on the base, or go with I-80.

### I-124 Figure paths no test covers · P3 · open
`derive.scan_value`'s `integral`, `mean`, `entries`; `projection-y`; a sheet's error paths. **Done when:** each has a test.


### I-164 `tests/integration`'s unmarked tests run in no round's suite · P2 · open
A round's fast suite is `tests/runner -m 'not slow'` and its full suite `-m slow`, so the unmarked tests of `tests/integration` (154, 61 of them `test_plot_stage.py`'s) run in neither. A stale golden from round 05b and two of round 08's faults passed every round's checks and were found only when they were run on 2026-11-15. **Done when:** `work.md`'s round end names a suite that holds them (the fast suite from the repo's root, about 25 min more), or they are marked.

### I-170 Python's locale can be ASCII partway through a test session · P3 · open
In `tests/runner tests/integration -m "not slow"`, `test_the_summary_is_scored_by_category` failed decoding `pdftotext`'s output (`'ANSI_X3.4-1968' codec`), and in another joint run five summaries failed on `pdfinfo`'s `·`. Each passes alone. Nothing in Heimdall sets the locale; the cause was not found. Every call rounds 05a and 05b added reads UTF-8 explicitly, but `plot._paint` (`plot.py:1762`) still reads Paint's output in the locale's encoding. **Done when:** the cause is found, or every subprocess Heimdall reads passes `encoding="utf-8"`.
## Retirements

### I-25 Retire what is left for retired names · P2 · open
Rounds 03 to 05 removed `migrate.py`, the probes, `paths.RETIRED`, the rename tables and the old top-level `[master]` table's refusals. (`[file].master`, the assignment master, is live and stays: `run.toml`'s `[file.master]`, `config.py:183`; review B found this text said otherwise.) Left: `recipes/machine.py`'s adopt; `recipes/build_by_hand.txt` (drifted: 404s, no base); the shell's `heimdall_status`, `heimdall_stash`, `heimdall_forge`, `heimdall_stack` (`env/heimdall_env.sh:199`, "kept for a release"); `strict=False`. **Done when:** gone.

### I-29 Leftover names and stale hints · P3 · open
`plot.BACKENDS` beside `report_sources.BACKENDS`; `tools.ENV` (the shipped tool folders, under a name that reads as the environment); wrappers `plot_data.objects_of`, `raws_of`, two `_sha` (`plot_data.py`, `report_place.py`); `{repo}` in `recipes/build_stack.py:136`. **Done when:** gone or named for what they are.

### I-30 Mark unproven toolkits · P3 · open
`proven = [...]` in a toolkit file after a recorded build; `--toolkits` shows "unproven". **Done when:** listing says so.

### I-68 Live-state files keep a reader for old forms · P2 · open
`workdirs.toml`, `.stamps/` carry no version. **Done when:** a `format` key, a reader kept per change, and a backup beside itself before a rewrite.

## Session and CLI

### I-132 TAB completion goes silent after `=` or `:` · P2 · open
`env/complete.bash` passes `COMP_WORDS`, which bash splits at `COMP_WORDBREAKS` (`=` and `:` among them). So `heimdall run Demo/jets --set a=b <TAB>` reaches `complete.py` as `--set a = b` and offers nothing, where unsplit it offers all 13 configurations, and `runs --state=ru<TAB>` offers nothing (seen 2026-11-09 by `heimdall __complete` on the fixture work dir). The tests set `COMP_WORDS` unsplit, so they never meet it. **Done when:** the words are rebuilt from `COMP_LINE` and `COMP_POINT` (or `_get_comp_words_by_ref -n =:` where bash-completion is loaded), and a test drives bash with a split line.

### I-139 Round 1's review nits · P3 · open
`house_status._states` is read across modules (`session_jobs.py:109`, `cli_runs.py:295`); `complete.NAMES` is module state rewritten on every call; `:files:` with an empty pattern lists folders twice (`compgen -d`, then `-f`). **Done when:** each is gone.

### I-131 TAB completion, by hand · P2 · open
Tested by a driver and 22 tests, not in a terminal on a real work dir, nor under a cluster login node's bash (its `compopt` is unchecked: bash before 4 gets no `nospace`). **Done when:** TAB after `heimdall `, `heimdall run `, `heimdall plot Demo/…/` and `heimdall runs --resume-queue ` answers in the lab PC's shell and on the cluster's, or a note says which bash lacks what.

### I-160 Command forms in the agent's context · P3 · open
`heimdall context` lists each command by its help sentence, with no arguments (the retired ones are gone since round 03). Wanted, and set aside by the developer on 2026-11-13: each live command in its minimal working form and most likely use; the dry form first for one that writes or costs (`run … --plan`, `clean --plan`). A form written by hand drifts, so the forms should sit beside `cli.parser()` with a test that parses each. Two arguments have no help text (`help [command]`, `image [action]`). After the run-reference rule, which changes `watch` and `stop`. The design and the drafted forms: the audit's file 08, in git at the close's parent (`.plans/Audit/08_Context_Command_Forms.md`). **Done when:** every live command has a form in `heimdall context`, a test parses every form, and `CONTEXT.md` stays under 16 KB.


### I-166 A worker can run two versions of the code · P2 · open
`cli.py` imports `report` (and others) inside the functions that use them, so a long run's worker loads them from the checkout as it is when it gets there. On 2026-11-15 a run started before `7cedbfc` finished its 96 points and failed at its plot: `AttributeError: module 'runner.plotdoc' has no attribute 'unpreset'`, its `plotdoc` the old one and its `report` the new. The points were safe; a redraw fixed it. A mixed version could decide wrongly too, not only crash. **Done when:** a worker uses one version from start to end: it imports at start every module its stages use, or it refuses a stage when its checkout's commit moved, naming the command that redoes it. With I-167, which wants the opposite for short commands. Alike (review B, unproven): `schema.spec`, `figure_classes`, `style_keys`, `look_keys`, `tree` and `quantities.shipped_vocabulary` are cached for a process, so a long-lived one (a queue's waiter, `runs -w`) does not see a checkout's schema change.

### I-167 Lazy imports for short commands; the daemon shelved · P3 · open
Measured 2026-11-15 at a load of 23–24, warm: `heimdall where` 324–341 ms, `heimdall runs` 343–355 ms, `heimdall __complete heimdall run ''` 303–309 ms, about half of each the imports (`runner.cli` 160–169 ms; `runner.cluster` 74–79 and `runner.setup` 21–22, the latter pulling in `urllib.request` and `http.client`). On 2026-11-14, idle, the same calls took 197–301 ms. A daemon that keeps the imports loaded was designed and shelved by the developer on 2026-11-15, an idea for another day: it saves at most the imports and risks old code deciding what reruns; look again only if a trivial call costs over 300 ms on an idle machine after lazy imports. The design is the audit's file 07, in git at the close's parent. **Done when:** `cluster` and `setup` are imported by the commands that use them, `python -X importtime framework/bin/run where` shows neither, and completion's time is measured again idle. A worker must still take its modules at start (I-166).

### I-172 A mistyped Run is reported as a missing config · P3 · open
`heimdall plot <A>/<E>/<R>` with an `<R>` that names no Run falls from `plotdoc.find` to `configmod.load`, which says `no errand file '<A>/<E>/<R>'` with `configs/`'s hint; a `results/…/plot.toml` that does not exist reads the same (found by the developer, 2026-11-15). **Done when:** a three-part name or a `plot.toml` path that names nothing says `no Run <A>/<E>/<R>` and names the Runs of `<A>/<E>` nearest it.
## Plot model

### I-41 Sets as the one grouping; retire `plot_points` · P2 · decided
`[cfgs.x] plot = [...]` and `totality` carry what it said; a file with it is refused with the set that says the same. **Done when:** so.

### I-44 One HTML index writer · P3 · open
Five writers today: `plot.write_index`, `write_sets_index`, `report._index`, `figures/webpage.py`, `viewer.py`. **Done when:** one page helper, one `<!DOCTYPE` in framework Python.

### I-133 Five ways to merge points · P2 · decision
`combine` (recorded, rivet-merge `-e`), the `merge` post tool (rivet-merge of every point), `plotmerge` (every point in one file, merging nothing), the `merged` figure, and a set's `merge` and `band`. Proposed: a set's `merge` is the one merge at drawing time, the `merged` figure becomes a set (with I-41), `combine` stays the recorded merge. Yours: is there a use of the `merge` post tool `combine` does not cover; is `plotmerge` renamed `bundle`. **Done when:** a decision note names one mechanism a job, the rest front ends or gone.

### I-48 Known plot limits · P3 · idea
A scan's x must be numeric; sheets have no shared title or legend. (Heat maps are drawn by both backends since round 08.)

### I-162 Paint places a top title beside an out-right legend by its margin · P3 · open
Beside an out-right legend, Paint places `top_right` and `top_center` by the style's right margin (`src/Apps/Paint/Draw.hh`, `sideRoom`), over the legend's column, where mpl anchors them to the frame; placing Paint's by the frame changes every such page. (mpl draws `curves.errors = "band"` since round 08.) **Done when:** both place it alike, or the difference is said in the style's reference.

### I-168 The bar graphs are 86 % of a statistics pass · P2 · open
Profiled 2026-11-15 on a copy of a real study's Run (288 points, 492 pages with statistics, under load): `--stats-only` 334–368 s, of it `bars.page` 317 s and the summary 48 s; Paint 1.7–2.9 s, the metrics 0.9–1.2 s, the ranking 0.1 s. matplotlib is 65 % of all self time: each page builds and clears about 11 axes and looks up a font about 1500 times. So a statistics store saves under 1 s a drawing and is not worth building. The fixes, by measured saving: the bar graphs in parallel processes (about 250 s at 4 workers, the scaling unmeasured); one figure reused per layout (about 35 s); one format, PDF or PNG, not both (20–35 s, a change a user sees: yours); fonts looked up once (about 15 s). `plot/figures/bars.py` (1040 lines) is the one entry of `tests/runner/test_sizes.py`'s `LEFT`: a plugin loaded by its path, its tests reaching its private names; its cut rides with this rework. The profile and its copy are in `~/Himinbjorg/forge/scratch/stats-profile/`. **Done when:** each fix is built or declined, each with its PNGs byte for byte and its time measured, and `bars.py` is off `LEFT`.

### I-169 The documents' layout leftovers · P3 · open
Each found by round 05b and blocking nothing: `heimdall rank`'s marginal table is 120 wide (the robustness mark, `×0.23 (n = 2: not robust)`, is 25 characters), so no header brings it under 80; the registry's notes write powers with a caret, printed as `e^0.6` and `^¼` (`stats/metrics.py:682, 692`); a "Made by" may leave one line alone on a page, since each of its sentences is a paragraph that no widow penalty binds. **Done when:** each is fixed.

## Packages

### I-50 `runner/` as subpackages · P2 · decided
Round 11 made every runner file one job, named the families each package takes (`docs/live/code-health.md`) and made the rank check read dotted names. Left: the moves, one at a time: `core/`, `stack/`, `config/`, `plan/`, `run/`, `draw/`, `session/`, `machine/`, `cli/`. `record.py`'s identity is apart already (`identity.py`). After the split, only numpy, yoda, matplotlib and `stats` import lazily. **Done when:** moved, `test_imports` by package.

### I-51 The plugin loader for tool folders only · P2 · blocked on I-50
`bars.py`, backends, `build_stack.py` load as plugins though `tomli_w` is imported anyway. **Done when:** imported normally, the dependency set pinned by a test.

### I-52 `env/` into `shell/` and `framework/make/` · P3 · blocked on I-50
**Done when:** moved; `pth.py` puts only `runner` and `heimdallkit` on the path.

## Stack

### I-55 The stack builder as a library · P2 · open
**Done when:** a `stack` package with exceptions; `build_stack.py` a thin CLI; `--dry-run` byte-identical for `@primary`, `@core-conda`, `packages=all`.

### I-56 One stack registry · P2 · blocked on I-55
Four say what a package is. **Done when:** recipes gain `flags`, `version`; `heimdall_env.sh` reads `.stamps/folders`; `env/stack.toml`, `stack.py`, `packages.sh` go.

### I-57 Downloads out of `forge/` · P2 · decided
`forge/` may be emptied, losing 3.3 GB. **Done when:** `~/Himinbjorg/downloads/`, old place read for a release; the move done with the developer's yes.

### I-58 Which checkout built `apps/` · P2 · open
**Done when:** `apps/.source` records checkout, revision, `src/` digest; `run` and `doctor` warn on a mismatch.

### I-59 `stack doctor --record` into Himinbjorg · P3 · decided
It writes into the checkout (`doctor.py:160`), and `recipes/support/`'s one row is a removed system's. **Done when:** `~/Himinbjorg/support.toml`, `--publish` copies it, the old row dropped or dated.

### I-60 Download progress · P3 · open
**Done when:** bytes, rate and ETA live; a line per file when plain; pixi's too.

### I-61 A recipe's helper scripts in its digest · P3 · open
**Done when:** changing `recipes/helpers/*` rebuilds; yoda's recipe checks `plain-h5cc` first.

### I-62 A base change marks only what it touches · P3 · open
**Done when:** a digest takes compilers, runtime, and the base libraries a package builds against.

### I-63 Geant4's data through the downloader · P3 · open
**Done when:** resumed, checked, kept; CMake pointed at them.

### I-65 A test that CMake on the base ignores `/usr` · P3 · open
**Done when:** the test exists.

### I-66 MadGraph: the MG5aMC_PY8 interface, Herwig's paths · P3 · open
**Done when:** both work in a shower through `main164`.

### I-67 Sherpa's integration over MPI · P3 · idea
`mpirun -n N` in the prepare step, in no identity.

### I-88 The conda base's phase 3 · P3 · open
**Done when:** physics compared against the old stack; a tracked multi-platform lock; a bootstrap for Python < 3.11; ROOT's and Geant4's GL viewers opened once.

## Roots and machine

### I-75 A `WorkDir` value · P2 · open
Eight root variables, `os.environ` mutated for a record's configs. **Done when:** resolved once and passed down; the variables go.

### I-80 Retire `base = "system"` · P3 · blocked on I-82
**Done when:** the venv, apt and Homebrew paths are gone.

### I-81 `editor/`'s roadmap · P3 · idea
Stays here (decided); check the icon bank's Vecteezy licence before any public repository. Left: `.cmnd` PDG subscope, C++ string injection, snippets; theme's ROOT tokens; new packages `pythia-hover`, `hep-snippets`, `hep-tasks`, `hep-statusbar`, `yoda-syntax`.

### I-82 The Mac on the conda base · P2 · held
Unproven on macOS. **Done when:** rebuilt there, suites run, a support row recorded.

### I-85 A real Apptainer image · P2 · held
Fake runtime only; `apptainer` is now on this machine. Name downloads first. **Done when:** built and run.

### I-86 `[cluster] image` plans inside · P2 · decided
**Done when:** planning runs in the image and writes a `submit.sh` the host runs.

### I-87 `heimdall cluster` on a real Slurm · P3 · open
Also whether `flock` (`PointLock`, the library, the prepare cache) holds across nodes there: on Lustre's `localflock` or old NFS it may not, then `lockf` or an `O_EXCL` lock file with host and pid. **Done when:** `--dry-run`, then a submission, on a real site, and two nodes contend for one library entry.

## Ideas

- **I-95** Per-group identity and skip: changing yd2rt's `select` reran a 16.1 s point instead of 0.2 s.
- **I-96** Shared generation for analysis-option sweeps; needs I-95.
- **I-97** Weight variations as a band: scale and PDF uncertainty without extra generations. Not a set's `band`, which is drawn from separate points: this one reads one point's weights.
- **I-98** Shards beyond Rivet; K from threads. Parallel-points timing unmeasured.
- **I-99** `heimdall plot --suggest-data-map`: lines matched by name, to check and paste.
- **I-100** `heimdall run --check`: each tool's cheap preflight, never opening a FIFO.
- **I-101** `--explain KEY`: the layer that set a value.
- **I-102** Products that identify themselves; a SQLite index of provenance.
- **I-103** Physics set-ups: an ep Delphes card (ATLAS's finds a jet in 0.9 % of events), Herwig photoproduction, a Geant4 module.
- **I-104** A tool's private dependencies (BeAGLE): `private = [...]`, set aside 2026-10-15.
- **I-105** Leftovers: HTCondor and PBS; "F8 `--more`", undescribed: confirm or drop; `--plan`'s "note: folder 01" wording is cryptic.
- **I-140** One ask channel to a running worker: `runs/<id>.ask.json` and one signal for every non-destructive ask (jobs, dispatch, forget, pause), where today stop, pause and jobs are signals and dispatch a file polled every 5 s; then a two-way watch socket could carry the same asks.
- **I-141** One wait helper, `runs.wait_for(predicate, every, deadline)`, for the ten polling loops that wait on the registry.
- **I-142** `heimdall docs --drift` flags a code cite of a superseded `V<n>`.
- **I-143** `heimdall runs --queued-to M` on a run already queued: move it within or between queues.
- **I-144** `notify = "command"`: a run detached over ssh notifies by the user's own command (mail, ntfy, a webhook); `notify-send` needs a desktop.
- **I-145** Cost estimates from the records: the median duration and size of complete points with the same tools, scaled by events, in `--plan`, `runs` (an ETA) and `status`.
- **I-146** The library beyond generation points (combine groups, post stages, across Assignments), and its follow-ups: whether `results/` links are still needed, `record.FORMAT` 1 (an older Heimdall takes a library point as stale), an adopted Run's plot document naming the old identities.
- **I-147** `heimdall du`: the sizes of `records/`, `results/`, `.cache/` and the library, per Assignment and Run, with what `clean` and `library prune` would free.
- **I-148** Paint's statistics totals, now that `stats/` computes the same from the measured bins: drop them, or keep them as the check. Review C (2026-11-29): the five shared numbers agree within 1e-9 on six pages; Paint's always win (`stats/table.py:63-79`).
- **I-173** `heimdall plot --queued-to N`: a drawing waits its turn after a run, as `heimdall run --queued-to` does (Q2.4 of the audit of 2026-11-13).
- **I-174** Marginals by a derived axis: `[ranking].by` refuses a `[plot.derived]` axis today, naming its source quantity (Q3.3).
- **I-175** Library merge and import (G7). Parked on evidence: a tool's `argv` holds `{work}/configs/<A>/<card>` and the build's `exe` hash, so two Assignments, or two machines, never share a key, and merging pools nothing. The one case that could: another work dir on this machine with the same Assignment name and the same builds. The audit's conflict table and commands are in git at the close's parent (`.plans/Audit/01_…`). Before any design, a probe showing a shared key between two real libraries.
- **I-176** Queueing as a policy: `queued-to = true` meaning "after whatever runs", not an index that names a different run each time the file is run. The developer chose the index form (2026-11-13); the policy was the audit's recommendation.
- **I-177** `heimdall run <config> --why` lists the parts of a matching Run's baseline (`serials.baseline_parts`' keys, each tool's parts), as auto serial's Functional §3 says; today it names only the nearest Run's differing parts.
