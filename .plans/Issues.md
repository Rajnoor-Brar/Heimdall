# Issues

Pending work, one issue a task: what, why, done when. Rules: [work](../docs/rules/work.md), whose pipeline ends every round here and in [Notes](Notes.md). Rebuilt 2026-11-02, each checked against the code; round 1's leftovers merged 2026-11-09; the restructure rounds' 2026-11-29, re-checked at `176de36`; the five reviews of rounds 01–12 filed 2026-11-29 (I-186–I-200; the verdicts are the reviews of 2026-11-29, in git at the close of the wrap-up's reviews (`.plans/design_plans/13_wrap_up/reviews/<X>_verdict.md`)).

**Status:** `open` · `decision` (waits for the developer) · `blocked` · `held` (ask first) · `idea`. **Priority:** P1 this cycle · P2 next · P3 when convenient.

**Next:** the rounds in [the implementation index](implementation/00_Index.md)'s order; each issue's round is there. Round 13, the safety net, and round 21, the records, closed 2026-11-30; rounds 22–35 of design plan 16 (matplotlib only) closed 2026-12-01 and 2026-12-02 (their records in [Notes](Notes.md)); rounds 36–37 (runs control, command groups) closed 2026-12-02; rounds 38–39 (the cluster on `hpc`, a site's role) closed 2026-12-05; rounds 40, 45, 46, 48, 49, 51–58 and design 21 closed 2026-12-13 (their records in [Notes](Notes.md), their findings I-251 to I-266). **Order of phases:** 4 retirements (I-25, I-29, I-30, I-68) → 5 session and CLI (I-100, I-101, I-131, I-132, I-139, I-160, I-166, I-167, I-172) → 6 plot model (I-41, I-48, I-97, I-99, I-133, I-169, I-185) → 7 packages (I-50–52) → 8 stack (I-55–66, I-88) → 9 roots (I-75; I-86 built by round 46 as a relay, V583) → 10 throughput (I-95, I-96, I-98, I-67, I-102) → 11 physics (I-103, I-104). Phase 3 (one dialect) is done by the restructure rounds (2026-11-23 to 29). Their record: `git show 85ce241:.plans/Notes.md`. Parked: I-82, I-85, I-81.

**Decided (2026-10-25), standing:** drop v2 (a work dir's `configs/legacy/` stays as history) · `plot.toml` stays a drawing's source · retire `plot_points`, old documents still draw · delete the yoda backend, mpl may drift from mkhtml · `[heimdall]` keeps preference switches only · `editor/` stays · doctor's row goes to Himinbjorg, published on purpose · downloads to `<root>/downloads/` · identity golden file approved · `--logs` and `--journal` stay as shorthands · plan inside the image · Herwig for MadGraph, plus MG5aMC_PY8.

## Next pieces

### I-150 Update work dir 2's cards for final configs · P3 · held
Work dir 2's Lambda card (its copy of the Decay fixture's card) sets `HeavyIon:SigFitNGen` twice (`= 200`, then `= 0`), which a `free` folder now refuses at `--plan` (V269). The developer chose 200 for the Decay fixture and left work dir 2 for later (2026-11-09). It has no records, so nothing is remade. **Done when:** on the developer's order, the card is backed up and its `= 0` line deleted, and `heimdall run … --plan` of its configurations plans.

### I-130 The points library on a real work dir · P2 · decision
`adopt` ran on 2026-11-09 over a real work dir's 42 Runs (886 entries; its 274 duplicates were byte-identical, same seed, and pruned): `verify` clean, every Run's `status` and drawable points the same as before ([identity](../docs/stable/internals/identity.md)). A first try that day broke `plot` and the Run numbering and was reverted from its snapshot; the fixes are V263, V267. Left: `library = "fill_only"` (`"only"` until 2026-11-30, now refused naming it) keeps a Run's `logs/` and `run.jsonl` in `records/<A>/<E>/<R>/` (the plan said no folder); the gate's Q13 kept it as built, a decision note for round 14. **Done when:** that note is written.

### I-136 The scoring, read by the developer · P1 · decision
Built 2026-11-07 and never read by the developer. Yours: read one real Run's `statistics/<set>/summary.pdf`; accept or reject each rule the implementer chose alone, defaults first: weights precedence (figure `weight` > first glob > 1), data pages beating curve-measured pages in a mixed table, an Errand's row over only the pages every Run has; then the opt-in ones (`mad`'s floor at 10 % of the good-to-bad span, `median` floored at \|good\|, `promethee` q = 0.1 and p = 1.0, `topsis` as 1 − closeness, `fisher`'s p capped at 1e-300, no renormalisation of a merged file, marginals over (cell, point) scores). Also: `[figure].weight` is checked but the summary never reads it (read it, or refuse the key); keep or drop the `<metric>:crossed` table and `statistics.csv`'s `area` column. **Done when:** each rule is a decision note or an issue, and the summary is read. In part answered by the Grand Ranking (2026-11-11, its record in `git show 85ce241:.plans/Notes.md`): figure weights read, the crossed table opt-in, marginals redesigned. To read: B1–B4 rescored into `~/Himinbjorg/forge/scratch/grand-ranking/after/<B>/` (each `summary.pdf`, `.html`), a report of B1 and B4 in `report/out/report.pdf`; the comparison with each Run's old summary in that record.

### I-178 `test_the_runs_together_by_their_marks` fails in the fast suite and passes in its file · P3 · open
Seen in round 09's full suite and round 10's fast suite; `tests/integration/test_plot_stage.py` alone passes, and the test alone passes. The failing line compares page documents after the mark is cleared with never-marked ones, so an earlier file leaves state it reads (a scratch root, a plot document, `Demo`'s across document). Since round 13 the fast suite from the root holds it (I-164's answer), and it has not failed since: round 13 (P5.3) ran it 5 times in its file and 5 times with `tests/runner`, then the root suite twice, and its review once more, all passing. It failed again on 2026-12-02, in the whole suite at rounds 27–35's ends and at `7edb13d`, and once alone in its file: `assert drawn() == never`, differing hashes for the same page documents, so a page document's bytes vary between two drawings of the same Runs. **Done when:** the two dicts are diffed and the cause fixed.
Round 49 saw it fail in the whole fast suite at `6392aef` and pass in its file (two page documents' hashes differ: `plain/em_10_unmarked/d01-x01-y01.toml`, `by_mark/ep/d01-x01-y01.toml`); it passed in the suites at `1c884bdf` and `1c866840`.
Round 61 saw it fail in the fast suite on `main` at `4107eb93`, then pass in the two later fast runs on `overhaul`, with no change to what it tests.

### I-154 An errand's Run row counts its vetoed points · P3 · open
**Cause:** `rankcmd.runs_of` (`runner/rankcmd.py`, its `good` list) takes every point with a finite loss, vetoed or not, for the Run's loss and its best. **A user sees:** with `gates = true` only, `rank` over an errand's Runs can name a vetoed point a Run's "best" and average vetoed losses in, while the leaderboard calls it vetoed. **Urgency:** low: gates on and an errand-level `rank`. **Size:** quick fix and one decision: the best is the rank-1 point, the loss over passing points, the vetoed counted beside. **Done when:** a vetoed point is never a Run's best.

### I-159 Retune the thresholds on real studies · P3 · decision
V254's thresholds were kept by the Grand Ranking. On B1–B4 every ordinary point is past bad on χ²/ndf and tilt; `poisson_dev` owns 20–41 % of an ordinary point's squared loss and `tilt` 26–31 %; `pull_autocorr` 0.2–1.1 % and `log_ratio_roughness` 3.2–5.5 %, so neither of those needs a retune. `log_dev_shrunk`'s τ is nearly mute against data with 10–20 % errors (2–5 %). **Yours:** the target a threshold is tuned to (a true curve's percentile, a study's spread). **Done when:** decided, and the registry's `why` says the target.

### I-180 Work dir 2's conflicts · P3 · held
Work dir 2 (a git repository, `workdirs.toml`'s second since 2026-11-29) had uncommitted changes in its `Makefile` and three configurations when round 03 rewrote it; three files stay unreadable (round 03's P1 log, git `b0459bc`). One configuration, restored in round 09 from its backup, keeps its old non-look keys and fails `heimdall check`. One of its files the points grammar's rewrite (2026-11-30) left by hand, holding `vary` or `exclude`. **Done when:** the developer resolves the conflicts in their own git, then `forge/rewrites/03/rewrite.py --files …`, round 04's and `forge/rewrites/09/rewrite.py --files …` are run on those files alone.

### I-181 Work dir 1's files that fail `heimdall check` · P3 · held
The study's own: 16 errand files (round 03); three plot documents refused for `backend = "yoda"` and a `color` key; `configs/legacy/*` (v2, `[prelim]`, imported by v3 files); 7 comment lines naming old options; a missing import. Seen again by round 04's `--verify` (2026-11-29, `forge/rewrites/04/verify.txt`): 47 configurations in an untracked assignment folder name another assignment in `[errand].assignment` (no longer refused since 2026-11-30, V448), 12 name a pdf that is no value of `[quantities.pdf]`, 8 a missing import. Six of these still hold `vary` or `exclude`, which the points grammar's rewrite (2026-11-30) left to the developer, since the old code already refused them. **Done when:** the developer fixes or deletes them; they are not Heimdall's to change.

### I-182 Work dir 1's round 09 backup was partial · P3 · held
Round 09's seam overwrote the backup; it was rebuilt for 408 of 415 files and is deleted with the other backups (2026-11-29, G19). The 7 not recovered (two configurations, two snapshot configs, three plot documents) are listed in `forge/rewrites/09/workdir-1-unrecovered.txt`. **Done when:** the developer accepts them as written, or restores them from the study's own git.

### I-185 Secondary axes · P3 · open
`axes.secondary = { x = "<expr>" }`, drawn by matplotlib's `secondary_xaxis(functions=…)` (Q5.3 of the restructure audit; round 08's Postponed; matplotlib alone draws since round 24). **Done when:** mpl draws it, with tests.

## From the reviews of rounds 01–12 (2026-11-29)

Each proven by its review, with the proof in its verdict (reviews of 2026-11-29, in git at the close of the wrap-up's reviews (`.plans/design_plans/13_wrap_up/reviews/<X>_verdict.md`)). Its round is in [the implementation index](implementation/00_Index.md).

### I-187 `--plan` writes: `cluster`, `report --init`; `clean --plan --yes` taken · P2 · open
Against V434. `cluster.submit` (`cluster.py:250-319`) makes `records/<A>/<E>/<R>/cluster/<stamp>/` and its scripts under `--plan`, which also moves the next Run's number; `cmd_report`'s `--init` branch (`cli_plot.py:56-67`) writes the recipe before `--plan` is read; (`clean --plan --yes` is refused since.) **Decided (2026-11-29):** `cluster --plan` writes nothing and prints each script's text with the sbatch lines. **A contradiction, said (2026-12-13):** round 46's V569 made `run --with slurm --plan` write its scripts into a folder with no record (`cluster.submit`, `cluster.py:445-447`), against that decision: yours to say which holds. **Done when:** so, and a test runs every command's `--plan` under a read-only work dir.

### I-188 `[errand] stages = ["plot"]` is a job where `--stages plot` is a look · P2 · open
Whether a run only looks is decided three times: `session_plan.looks` (`:130-132`) and `session.run_command` (`:93`) read `--stages` alone, `run_one` (`:343-346`) the configuration too. So the key configures, registers a job and rewrites `config/snapshot.toml`, and takes `--detach` and `--queued-to`, which the flag refuses. Also `run_stages`' verdict (`stages.py:218`) names the stages asked, not run: `combine done` and `pre, post done` where nothing ran. **Done when:** one function decides a look from both, the key and the flag behave alike, and the verdict names what ran.

### I-189 A queued sweep draws a compare figure once per member · P3 · open
A member worker keeps `compares=True` (`stages.py:52`, `:163-164`), so once all are complete each member draws it; an in-process sweep draws it once (`session.py:211`, `:223-224`). **Decided (2026-11-29):** once a job: the sweep's last member draws it; `plot-stage.md:50`'s "each of its configurations' stages" is corrected. **Done when:** so, tested on a queued sweep, not on `draw_compares`.

### I-190 The live view is taller than a terminal below about 72 columns · P2 · open
`LiveView.render` (`watch.py:399-431`) counts a tool row as one line, but rich wraps a `Table.grid` that does not fit, so a frame takes 35 rows of 24 at 56–68 columns, `crop` cuts the bottom and the keys row goes first; at 40 columns the summary wraps too. The tests render at 100. **Done when:** a row never wraps (below its width the bar goes, then the rate), the keys row is always last, and tests render at 40, 60 and 80.

### I-191 A refusal names the wrong file: an import's nested keys, a `-D` key · P2 · open
`config_imports._form` (`:25-35`) checks an imported file's top-level tables only; the walk runs once on the merged tables (`config.py:197`), so `[cfgs.x.typo]`, `[plot.bogus]`, `[quantities.q.bogus]`, `[stats.bogus]` or an unknown key in an imported file are refused naming the importer, against V421; the loader's `origins` know the file. Alike, `-D errand.tag=x` is refused as `where: <file>: [errand]`. No fixture file imports another. **Done when:** each names the file, or the command line, that wrote it, with a fixture that imports.

### I-193 Hints that name removed or refused forms · P2 · open
- `stages.run_plot` (`:166-169`) says `heimdall plot <A>/<E> --across`; `plot` takes `<A>/<E>/across`. Printed on every run with `[plot.across]`.
- The curves-alike note (`sweep_sets.py:750-752`) advises a set `style = { curves = { palette = … } }`, which a set refuses; `test_sweeps.py:257-258, 311-312` pin the text.
- `plot_style.py:270` `heimdall plot --style` (it is `overlay`'s); `tools_folders.py:3` `heimdall tool new` (`tools`); `cmd_report`'s docstring `--list` (`--plan`); `cli_parse.py:242`'s `explain` example `plot.y_gutter` (`plot.axes.y.gutter`), so `docs/reference/commands.md:130`; `data-model.md:12`'s `tag` (`mark`).

**Done when:** each says a form that works, and a test parses every `heimdall …` text in `framework/` against `cli_parse.parser()`.

### I-194 An old record's `tag` file is ignored; `[labels] tag` becomes a label · P3 · open
`record_snapshot.read_labels` (`:220`) reads only `mark`, so a pre-round-10 record's `tag` file loses its mark and labels with nothing said, and `tag` passes `check_label_key`. No work dir holds such a file (checked 2026-11-29); a copied or cluster `records/` could. **Decided (2026-11-29):** both are refused when read, naming the file. **Done when:** so, tested.

### I-200 The reviews' dead and duplicated code · P3 · open
- **Dead:** `swept` (`config.py:388` reads a key the schema refuses, so `Configuration.swept`, `config.py:446-448`, `config_model.py:359, 368` and `--show-config`'s `swept: True` are dead); `plot_style.without_look`; `complete.CD_DIRS`; `config_check.CLUSTER_JOB_KEYS`; read by tests only: `knowledge.PAGE_CAP`, `ROW_CAP`, `CONTEXT_CAP`, `plotdoc.KNOWN`, `report_sources.HEADLINE`.
- **Twice:** the keep words (`cli_parse.KEEPS`, `paths.KEEP_WORDS`, `KEEP_HELP`); `library`'s actions in `choices` and its help; `schema.FIGURE_OWN` and `TABLES`, hand copies of `run.toml`; `config_check.DENSITIES`; defaults in code and `run.toml` (a tool's `shards`, a figure's class, the ranking's `cost`, `aggregate`, `trim_min`); the colour pattern (`sweep_sets.COLOUR`, `palettes.COLOUR`); `plotdoc.py:402-408` and `:712-718`.
- **Said wrong:** `recipes/base.toml:45` names Paint among tomlplusplus's users (deleted in round 24); the file held another session's uncommitted change at round 24's close, so it was left.
- **Said nowhere:** `setup --git`'s help omits `yes`; `bifrost --shell`'s and `image`'s choices are in no help.
- **Placed wrong:** `plot.py`'s `metric_label`, `metric_pages` are the stats stage's (`measure`); `labels = "none"` in `figure_classes.toml` relies, unchecked, on a `refuses` or `only` rule.

**Done when:** each is gone, made one, said, or moved.

## Safety net

### I-07 Task L's checks by hand · P1 · open
By hand on the lab PC: a run, `d`, close the terminal; `heimdall runs`, `watch` (`q`), `runs` again; the same over ssh. And after a real reboot, `heimdall runs --resume-queue` on a sweep's queue: its test fakes the relaunch, so a sweep member's own command (`--sweep-member KEY --queued-to ID --detach`) has never run. **Done when:** the verdict shows in each, and the requeued sweep finishes in order.

### I-76 Tests independent of their order · P2 · open
Round 13 gave each xdist worker a scratch root of its own (`forge/scratch/xdist-<id>/`, `docs/live/suites.md`), and `-n 4` over `tests/runner -m 'not slow'` went from 17 and 32 failures to none in the round's two runs. Its review (2026-11-30) ran it four times: three passed (2978 passed, 2 skipped), one had 3 failures, `test_status.py::test_a_hub_names_itself_by_its_pid_and_says_who_it_is` among them (the other two names were lost to a `tail`). That test asserts its first hub takes `heimdall-watch-<pid>`, so a hub an earlier test in the same worker left open would break it; which test leaves one was not found. **Done when:** `-n 4` passes ten runs in a row.

### I-235 `test_complete`'s two and `test_runs`' clean count a stale queue lock · P3 · open
From round 44 (P6.2), failing at `f8ebf19` too: the scratch registry holds `.queue.1002.lock` (`runs.queue_lock`'s file, left by an earlier test), which `test_runs_complete_by_id_and_by_pid_and_never_prune_the_registry` and `test_completion_writes_nothing_and_says_nothing_as_a_program` count as an entry and a write (`assert ['.queue.1002...ep-b306.json'] == ['20261206-17...ep-b306.json']`), and `test_runs`' `test_clean_removes_whole_ended_chains_and_keeps_the_going_and_the_named` once in a whole suite. **Done when:** the registry's listings skip the lock file, or the tests that write it remove it, and the three pass in the fast suite.

### I-237 `test_draw_pool`'s stop fails in the whole suite only · P3 · open
From round 44 (P6.2). (Its other half, `test_the_runs_of_a_run_toml_draw_together`, reads a stat set's file since round 53 and passes.) `test_draw_pool`'s `test_stop_at_one_slot_leaves_no_part_file` failed once in the suite (`DID NOT RAISE KeyboardInterrupt`) and passes alone: timing under load. **Done when:** it passes in three whole suites running (it passed at `1c884bdf` and `1c866840`).

## Retirements

### I-25 Retire what is left for retired names · P2 · open
Rounds 03 to 05 removed `migrate.py`, the probes, `paths.RETIRED`, the rename tables and the old top-level `[master]` table's refusals. (`[file].master`, the assignment master, is live and stays: `run.toml`'s `[file.master]`, `config.py:183`; review B found this text said otherwise.) Left (2026-12-13; `build_by_hand.txt` and `strict=False` are gone): `recipes/machine.py`'s adopt; the shell's `heimdall_status`, `heimdall_stash`, `heimdall_forge`, `heimdall_stack` (`env/heimdall_env.sh:199`, "kept for a release"); `strict=False`. **Done when:** gone.

### I-29 Leftover names and stale hints · P3 · open
`tools.ENV` (the shipped tool folders, under a name that reads as the environment); wrappers `plot_data.objects_of`, `raws_of`, `_sha` (`plot_data.py`; `report_place.py` and both `BACKENDS` gone by 2026-12-13). **Done when:** gone or named for what they are.

### I-30 Mark unproven toolkits · P3 · open
`proven = [...]` in a toolkit file after a recorded build; `--toolkits` shows "unproven". **Done when:** listing says so.

### I-68 Live-state files keep a reader for old forms · P2 · open
`workdirs.toml`, `.stamps/` carry no version. **Done when:** a `format` key, a reader kept per change, and a backup beside itself before a rewrite.

## Session and CLI

### I-204 `Status.hh` and App_Pythia at the next rebuild · P3 · held
Held until App_Pythia is rebuilt for another reason (a rebuild reruns every point that ran it: the invariants). Three fixes at the source of what round 21 bounds in the reader (the records audit's R8 and its volume file's Not findings, in git at round 21's close's parent, `.plans/audits/records/`): `Status::Reporter::send` cuts a message so its line fits PIPE_BUF, so a full pipe drops whole lines and never cuts one (the reader resynchronises a cut line since round 21, `status_lines_lost`); it sends `dropped()` in its last `summary`; App_Pythia's running `xsec` is throttled as `progress` is (`App_Pythia.cc:308-309`, one a chunk today). **Done when:** built, and a status line over PIPE_BUF arrives whole.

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
### I-210 Reinstating merges into a `reports/<A>/` that holds files · P2 · decision
**Cause:** `cli_house.cmd_reinstate` refuses a target whose `records/<A>/` or `results/<A>/` holds anything (design 18's Q9, as approved), and `archive.unpack` writes `reports/<A>/` over whatever is there. **A user sees:** reinstating into a work dir that already holds a report of A replaces its file of the same name, without a word; probed at rounds 36–37's review (a scratch `two/reports/A/r.pdf` became the archive's). Q9 also says "There is no merging", which this is. **Recommended:** refuse when `reports/<A>/` holds anything too, saying which. **Done when:** the developer says which, and a test holds it.

### I-211 Remove the moved commands' hidden aliases · P2 · held (2027-01-01)
Widened 2026-12-15 to every 2027-01-01 alias: the keys, `heimdall cluster`, `$HEIMDALL_MACHINE`; decided "drop all"; plan: [design 30](design_plans/30_sunset_2027/00_Plan.md).
V487 keeps `heimdall stats …`, `heimdall library ACTION …`, `heimdall watch` and `heimdall stop` as hidden aliases until 2027-01-01 (`groups.MOVED`, `groups.FOLDED`, the `library` branch of `groups.ungrouped`, `groups.now`). **Done when:** on or after that date, each is refused naming its new spelling, as `groups.NEW` is; `runs.again` still reads a stored bare `stats` as `u-res stats`; `test_groups`' alias tests become refusal tests; `docs/live/command-groups.md` says so.

## Plot model

### I-41 Sets as the one grouping; retire `plot_points` · P2 · decided
`[cfgs.x] plot = [...]` and `totality` carry what it said; a file with it is refused with the set that says the same. **Done when:** so.

### I-205 `overlay` of a ROOT file voids no bin by `min_entries` · P3 · open
Since round 24 (P3.5), a `.root` input is read with uproot and written as YODA Scatter2Ds beside the overlay's documents; its raw entries (App_yd2rt's `<path>__entries`) are skipped (`overlay.py:58`, `:65`), so `min_entries` voids nothing on such a page, where Paint's merge read them. A YODA input is unaffected. **Done when:** the entries are read into the engine's raw twin and a test voids a ROOT input's bin, or the limit is said in `overlay`'s help.

### I-133 Five ways to merge points · P2 · decision
`combine` (recorded, rivet-merge `-e`), the `merge` post tool (rivet-merge of every point), `plotmerge` (every point in one file, merging nothing), the `merged` figure, and a set's `merge` and `band`. Proposed: a set's `merge` is the one merge at drawing time, the `merged` figure becomes a set (with I-41), `combine` stays the recorded merge. Yours: is there a use of the `merge` post tool `combine` does not cover. `plotmerge` is not renamed `bundle`: since 2026-11-30 a bundle is a quantity's group of values (V452). **Done when:** a decision note names one mechanism a job, the rest front ends or gone.

### I-48 Known plot limits · P3 · idea
A scan's x must be numeric; sheets have no shared title or legend. (Heat maps are drawn by both backends since round 08.)

### I-207 The palette floors and the developer's palettes · P2 · decision
Since `b90097c` (the developer's palettes) six tests fail: `test_palettes`' scores (`distinct`'s least contrast 1.29 under its floor 2.25 and least ΔE 22.4 under 30.7 at 8 colours; `rainbow`'s 1.47 under 1.95), `test_every_palette_is_colours_and_distinct_is_the_default` (`mkhtml` has nine colours, the test five), `test_twelve_curves_take_distincts_twelve_colours…` and `test_mpl_cycles_mkhtmls_line_styles_when_the_palette_wraps`, both assuming a 12-colour `distinct`. The floors are the palettes' rules (V389); rounds 25–35 left them. **Done when:** the developer picks which give way, the floors or the colours, and the six pass.
Rounds 40 and 41 found the same six failing at their bases (`6866e04`, `3044fe5`) and at their ends, the developer's `palettes.toml` hunk held out or not.
Rounds 45–58 found the same at their ends; the suites of 2026-12-13 at `1c866840` (rounds 40–58's close): `test_palettes` ×4, `test_mpl_drawing`'s twelve colours, `test_plot`'s mkhtml line styles (`mkhtml` six colours since `f815a66`).

### I-208 The matplotlib catalogue's other ideas · P3 · idea
Design plan 16's catalogue (in git at rounds 25–35's close commit's parent, `.plans/design_plans/16_mpl_only/P7_catalogue.md`) had 60 ideas; Q18 picked C1–C9, R1, F1, F5 and H6, all built. The rest wait: R2–R7, R9 (R8 is I-185); H1–H5, H7–H9; P1–P8; F2–F4, F6; U2–U5; C10. **Done when:** each is picked into a plan or dropped.

### I-214 The landscape's colour map has two defaults · P2 · decision
Found by round 41 (P3.3). The schema's `[stats.landscape_map]` default (`viridis` at HEAD; `viridis_r` in the developer's uncommitted `run.toml`) and `framework/stats/style.toml`'s `[landscape] map` (`viridis` at HEAD; `viridis_r` uncommitted too since 2026-12-05). Since round 41 an errand without `landscape_map` draws the style file's, so the schema's default reaches no landscape. One fact, one owner: the schema's default would become `default` (the look's), as `[stats] formats`' is. Since `e221a53f` both say `viridis_r`, so nothing drawn disagrees; two owners remain. **Done when:** the developer says where the default lives, and the other names `default`.

### I-218 Plot pages on per-job stamps; one drawing budget for the machine · P3 · idea
Round 41's Postponed (R41 G7, G2). Plot pages are cleared and drawn whole each time, where stats' drawings keep what did not move (`stamps.json`); and `[plot] workers` bounds one command, not the machine (a budget across commands needs a daemon or a lock file). **Done when:** each is planned after round 42's close, or dropped.

### I-219 `extending.md`'s step 5 names functions that are gone · P3 · open
`docs/stable/internals/extending.md` step 5 names `plot.pages` and `_pages`, in `runner/plot.py` neither at `6866e04` nor since (`pages` is `plot_pages.pages`). Found by round 41 (P6.1); a stable page, not edited without an order to crystallise. **Done when:** the next crystallise rewrites the step from the code.

### I-227 A large Run's table is written whole · P3 · open
From round 42 (P2.3, Y5 of round 44: CSV kept). `stats.run_table.write_run` rewrites `statistics/table/<lens>.csv` whole when a key, the metric list or the metrics' code moves; at 10⁴ points × 10³ observables that is about 5.3 GB and 41 min (measured: 10⁵ rows 24.6 s, 52.6 MB; 5·10⁵ rows 122.1 s, linear; the time the metrics', 0.25 ms a row). The largest real table seen holds 5 760 rows. Ways out, none chosen: a table a set, metrics cached beside the store by key, a binary format. **Done when:** revisited past 10⁵ rows, or one way chosen.

### I-228 Debias has no null for the log deviations · P3 · open
From round 42 (P4.2). `chain.NULLS` holds the fixed nulls only (χ²/ndf less 1, `chi2_sigma`, `tail_excess_sigma` less 0). `log_dev_shrunk`, `log_dev_l4`, `log_yield_ratio` expect, under a true curve, a noise floor set by its own errors, which the store's entry has (design 20's "noise floor for the log deviations"). **Done when:** a metric's `null(entry)` in the registry, or the developer drops it.

### I-229 `stats/metrics.py` and `means.py` do not open "One job:" · P3 · open
From round 42 (P4.4): 755 and 549 lines, under `test_sizes`' 800 but over the round's 300; neither cut nor reworded. **Done when:** each is cut, or its docstring opens "One job:".

### I-231 `docs/stable/internals/runner.md` is at its cap · P3 · open
From round 42 (P2.1: 2 bytes under its cap when `measures.py` joined `measure.py`'s row); round 44's P0.2 added `measure_job.py` to that row, rewording it to fit. Another module needs the page split. **Done when:** split, or the next module's row fits.

### I-243 "stratum" names two things · P3 · decision
From round 50's P8. A stat set's `within` strata and the marginals' peer groups (`[ranking] stratum_weights`, older) are both "stratum"; the glossary gives both. **Done when:** one is renamed, or the developer keeps both.

### I-244 `statstable.tables` and `write_set` are reached by tests only · P3 · open
From round 50's P8: the plot-set page path has had no production caller since round 50's P1. **Done when:** removed with its tests, or a caller is named.

### I-245 The sites and slurm pages' claims rest on an emulated Slurm · P3 · open
From round 50's P8: workers, the mix and `spread` are tested against an emulated Slurm only; one real site ran a job a point. **Done when:** a real site runs a mixed submission, or the pages say what is emulated.

### I-248 `test_runs`' lost-run case is bound to the calendar · P3 · open
From round 43's P7.2. Its fixture's date is now past `KEEP_DAYS = 30`, so the run it expects listed is pruned. **Done when:** the fixture's dates are relative to today, or the clock is pinned.
Still failing in the suites of 2026-12-13 (`FileNotFoundError`).

### I-249 The system's lualatex lacks luaotfload · P3 · idea
From round 43's P4. Without Heimdall's TeX Live first on PATH, lualatex fails (no `texlive-luatex`), and its test is skipped; Heimdall's own TeX Live answers it (P6). **Done when:** doctor's `tex` row says so when the system's TeX is the one in use, or the skip is accepted.

### I-250 Round 43's stable pages' needs · P3 · open
From round 43's P7.1. `docs/live/documents.md` and `documents-tex.md` list, under "Stable pages need", what stable pages must say (the glossary's words, environment, verify, extending), not edited unordered. **Done when:** the next crystallise writes them.

### I-169 The documents' layout leftovers · P3 · open
Each found by round 05b and blocking nothing: `heimdall rank`'s marginal table is 120 wide (the robustness mark, `×0.23 (n = 2: not robust)`, is 25 characters), so no header brings it under 80; the registry's notes write powers with a caret, printed as `e^0.6` and `^¼` (`stats/metrics.py:682, 692`); a "Made by" may leave one line alone on a page, since each of its sentences is a paragraph that no widow penalty binds. **Done when:** each is fixed.

## From rounds 40–58 (closed 2026-12-13)

### I-251 `rt2yd` has no stable tool page · P2 · decision
From round 51 (I4, P4.2): `98889dc` added `framework/tools/rt2yd/` without `docs/stable/tools/rt2yd.md`, so `test_docs::test_every_tool_folder_has_its_page` fails in every fast suite since (`no page in stable/tools/: ['rt2yd']`); the tool is described in `docs/live/formats.md`. hadd's page was born stable on the developer's word (round 46 P7). **Done when:** `stable/tools/rt2yd.md` is written on the developer's word (as hadd's), or the test accepts a live page naming a tool.

### I-252 HEPData answers Python's urllib with 403 · P2 · decision
From round 51 (I2, P3.4): `fetch_hepdata`'s first real call, `urllib.error.HTTPError: HTTP Error 403: Forbidden` on `https://www.hepdata.net/record/ins1116258?format=yaml`, where curl gets 200; likely urllib's default User-Agent. Blocks `heimdall utils hepdata` and `utils setup` fetching a HEPData entry of `datasets.toml`. **Done when:** the developer decides on a User-Agent of Heimdall's own, and a real fetch passes.

### I-253 A HEPData record's objects named by the record, not the analysis · P3 · decision
From round 51 (I3): R4 names them `/REF/ins1116258v1/…`; HEPData's own YODA export names them `/REF/ZEUS_2012_I1116258/…` (its record metadata names the Rivet analysis; the YAML archive does not). Drawing works either way. **Done when:** the developer says whether a record naming a Rivet analysis takes the analysis's names.

### I-254 The duet family on dense sets · P3 · open
From round 52 (I6–I8, I10; a real study's 480-point set copied to `forge/scratch/round52/density`): square cells make a duet of 8 values 11.6–16 in tall, duet_matrix up to 21 in and duet_slices up to 27 in, against A4's 9.2 in; pareto draws 17 fronts, each a legend entry and a recycled marker; parallel's split nodes (`nodes = "axes"`) run long names into the next axis; duet_slices took over 10 min. **Done when:** cells give up `aspect` past the page's height, matrix and slices page by height, later fronts fold into one class, and the axes' names keep apart.

### I-255 The contour duet's leftovers · P3 · open
From round 52 (I9), after `41d771b0` (V603) built the contour duet: its colour bar prints level bounds to 4 decimals (1.7293); a contour duet_matrix at 10 facets a row is unreadable, so the overview and matrix stay grids. **Done when:** the bar's bounds take the loss's figures, and the matrix's form is decided.

### I-256 `fit.clipped` says a label clipped that a full draw keeps · P3 · open
From round 52 (I5): duet `lepton_process-lepton_process_processtype` notes `text clipped: "lepton_process_processtype"`, yet after a full draw the label lies inside (x0 = 4 px): measured after one `draw_without_rendering` while the constrained layout still moves it. **Done when:** measured after a second layout pass, and the note gone.

### I-257 `usable_cores` takes `$SLURM_CPUS_PER_TASK` over a narrower affinity · P3 · open
From round 46 (P5.2) and this close's review: `paths.usable_cores` (`framework/runner/paths.py:56-58`) returns the allocation whenever it is set, so `SLURM_CPUS_PER_TASK=3 taskset -c 0-1` gives 3 where the process may use 2 (run 2026-12-13): a `taskset` inside a Slurm job (the go-light rule in an `srun` shell) is not heard, against K3. **Done when:** it returns the smaller of the two where the affinity is known, with a test.

### I-258 Temporary file names carry no host · P3 · open
From the concurrency audit (K5, round 45's Postponed; score 10): matters only when two hosts write one Run, whose main way round 45's P2.1 closed. **Done when:** a temporary name holds the host, or two hosts writing one Run are shown not to happen.

### I-259 Threads the runner does not count · P3 · idea
From the concurrency audit's "not read" (round 45's Postponed): threads inside the tools; BLAS/OpenMP threads in the draw pool's workers and stats' fits (no `OMP_NUM_THREADS` set); the dealer's throughput with a slow copy. Each is a measurement first. **Done when:** measured, and each either bounded or left with its number.

### I-260 Slurm and shards: what waits on evidence · P3 · idea
From round 46's Postponed (design 19's "later, on evidence", design 22 gate 1 item 8): the generic dealer (copies fed by a producer other than Pythia; overlaps I-98); node-local scratch (cluster audit A6); the finish job notifying (A8, overlaps I-144); cost estimates that stop a point that cannot finish (I-145); sizes chosen by the queue (Q8b's (b)); `sbatch --test-only` sizing; quota estimates in `--plan`; Docker (QI5); HTCondor and PBS (I-105); `-n <cores> -c 1` with `srun` steps if `spread`'s race is seen to cost. **Done when:** each is built on a measured need, or dropped.

### I-261 Spare shards: the library and lazy spares · P3 · idea
From round 54's Postponed: a stopped spare's library entry is left incomplete, so another Run asking for that shard runs it again (a partial entry must never be read as a sample); lazy spares (started only when a shard fails, stalls or outlasts the others), set aside for a fan-out at once (design 27). Also the local `heimdall runs` counting spares among shards (round 54's P5 note). Lazy spares are round 66's P1g since 2026-12-22 (the developer's request). **Done when:** P1g built; the rest designed, if a measured Run asks for it.

### I-262 `test_spares`' cross-process spare timed out once in the slow suite · P3 · open
From round 54 (I3, P6): `test_worker_a_shard_another_process_merged_without_stops_as_a_spare` raised `TimeoutExpired` at `test_spares.py:316` (run A not ended within `SPARE_POLL + 60` s of run B's merge); alone it passed 6 of 6, and it passed in the slow suites since. A shared basetemp wiped by another session's pytest is one cause it could be. **Done when:** it passes in three whole slow suites, or the cause is found.

### I-263 The explorer and the documents' leftovers · P3 · idea
From round 57's Postponed: a browser test of `heimdall.js` (D20; today `tests/js/explorer.test.js` holds its chain to Python under node); the explorer re-weighing more than weights (means, gates, debias, trim: recorded mode, U3); user-declared views (V11). **Done when:** each is built or dropped.

### I-264 The recipes' leftovers after round 58 · P3 · open
From round 58's Postponed: FastJet 3.5.3, Rivet 4.1.5, YODA 2.1.5 and ROOT 6.42.00 are not in the lab PC's cache, so their Mac patches were not dry-run here (the older releases' were, Notes); the recipes' `gb` and `minutes` keys exist and no recipe gives them (P5.5 records each build's real minutes in its stamp). **Done when:** the patches are checked where those releases are cached, and each recipe's `gb`/`minutes` is filled from a build.

### I-265 The data-in-code audit's open findings · P3 · open
From the audit of 2026-12-03 (in git at the close's parent, `.plans/audits/data_in_code/`); A1–A3 went with round 43 and 57's documents (`documents/latex/`, `documents/web/`; `typeset.py`, `webpage.py`, `viewer.py` gone). Open: A4 shell and starter templates written inline; B1 the statistics' words in code; B2 a metric's two label tables; B3 eight listing-column tables of one shape; C1 the line-style words four times, in two orders; C2 the look keys' values and ranges in code, so the editor schema has no enums; C3 key lists mirroring a schema table (overlaps I-200); D1 `tool.toml`'s own schema in code (I-200); D2 runner defaults mirrored by the templates' comments (I-200); D3 `build_stack.py`'s site-tunable lists; D4 `complete.KINDS`/`FREE` a second description of the parser. Nothing touches an identity (`serials.TOOL_PARTS` ask first). **Done when:** each is moved to data or kept in code with its reason.

### I-266 The live docs' stable pages needs (rounds 46–58) · P3 · open
Beside I-250: `docs/live/` `formats`, `view-layout`, `duet-contour`, `stats-folders`, `spare-shards`, `documents-web`, `recipes`, `installer`, `rebuild-all` each list under "Stable pages need" what stable pages must say (round 58's `pixi` throwaway replaces V513 in `live-installer`). **Done when:** the next crystallise, on the developer's order, merges them.

## From round 60 (closed 2026-12-14)

### I-267 The `run.jsonl` write that no run reaches · P3 · open
`session._listeners` writes a job's account to `tools_point.run_folders(…).run_log` (`run.jsonl`), rotating it, when `launched` is None; `run_one` always sets `ctx.launch` (`session.py:393`), so no run reaches that branch, nor `RunLog`'s `rotate`. Remove both, keeping `kept_before` for the journal and the reading of old `run.jsonl` files (`heimdall log --run N`, `runs -w --file`). Check: test_runlog, test_runs, test_launch.

### I-268 The launch's terminal frame against a real Slurm launch · P3 · held
Design 29's P3 fog: `launch_view.frame`'s layout was drawn from a hand-written launch. Check it on `hpc` against a real launch of about 17 tasks (heights 24 and 50, widths 80 and 120): the jobs' lines, "… and N more", a lost job's line. Held until the developer next runs on `hpc`.

### I-269 Two tests that lean on the machine's state · P3 · open
- `test_slurm_workers`' six-shards test assumes one of two workers started together meets a shard the other holds; under the fast suite's load one may find every shard complete first (it passes alone, 4 of 4; round 60 step 12).
- `test_live`'s `runs --again id:9abc` meets a registry entry another session left with the same id tail (round 60 step 5).
Each should make its own state rather than assume the machine's. Check: each run 10 times under `stress`-like load, and with a stale registry entry of the same tail.

### I-272 26 packages say `changed` on this PC · P2 · decision
`python recipes/build_stack.py --list` on `main` says `changed` for 26 of 56 packages, `python` and `lhapdf` among them. Their stamps are from October, and today's recipes digest otherwise. A `stack build` would rebuild them (the review recomputed every digest on `main` and on `overhaul`: equal, so not the overhaul's doing). **Yours:** rebuild them, or re-stamp those whose change is known not to touch the build. Ask first (the invariants). **Done when:** `--list` says `built` for each, or each is a decision.

### I-281 `Outcome.peak_rss_mb` is never filled · P3 · open
Round 62's I3: the field (`core/primitives/spec.py:94`, on `overhaul`) stays 0; round 62's P5c measured a worker's cost into `costs.py` but filled no outcome. Round 63's watcher shows nothing unfilled. **Done when:** filled from each tool's own peak, or the field removed.

### I-282 A generator that takes no threads still counts them · P2 · shelved
Sherpa and Herwig have `produces_events = true` and no `threads` mapping (only `framework/tools/pythia/quantities.toml:14` has one). At `threads = 4` such a point's identity and seed range move and it counts 4 cores (`tools_point.cores_parts`, `:283`), while the generator runs one thread on one seed, with no word. Read from the code, not run. Plan: [design 32](design_plans/32_threads/00_Plan.md), shelved 2026-12-20. **Done when:** a tool without `[threads]` ignores `threads` and counts one core.

## From round 63 (closed 2026-12-20)

### I-288 A tool's lines nearer the view · P3 · idea
The developer's note in round 63: a log line per worker row, or a tool's lines bubbled to the staff's log, if useful. **Done when:** weighed once the drills show a failure whose cause the staff log did not show.

## From round 64 (closed 2026-12-21)

### I-292 The Demo's reproduction verdict varies, on `main` too · P3 · open
Round 64's P10b: `u-rec reproduce` of `Demo/jets single`'s point said `jets.root: differs`, `jets.yoda: differs` once and `the same values` on another Run of the same setup, on `main` and on the new tree alike. Likely the point dealing its events to ten Rivets (`copies = 10`): which Rivet gets which event is a race. `test_readers_b` compares which products are compared, not the verdicts. It questions V77's promise for a dealt point. **Done when:** the cause is named (a probe with `copies = 1`), and V77 says what it promises a dealt point.

### I-293 Three tests that time out or race under a whole suite's load · P3 · open
Round 64's runs, each passing alone and in the review's suites (`c2e2dc63`):
- `tests3/core/execution/test_foreman.py::test_a_worker_killed_mid_task_is_respawned_and_its_task_requeued_at_no_try` (`waited 30.0 s for the requeued task committed by the respawned worker`);
- `tests/runner/test_launch.py::test_a_run_s_account_is_its_job_s_and_its_runs_are_its_launches` (three runs in one second; the newest folder's account held no point `c`);
- `tests/integration/test_plot_stage.py::test_the_runs_together_by_their_marks` (three page TOMLs' sha256 differ).
The old two retire with today's tree at round 65's switch, or are ported by its ledger. The `tests3` one is `tests/core/execution/test_foreman.py` now; it passed in both of 2026-12-22's full runs. **Done when:** the `tests3` one waits on the event, not a fixed 30 s, and each passes 10 times under load.
Round 66 adds, tests alone:
- `test_foreman.py`'s fixture point fails after another file has started the workers' server, whose environment it keeps; the suite's own order passes.
- `tests/core/logging/test_costs.py::test_each_level_within_a_factor_of_two` compares times with recorded ones and fails on a loaded machine (`archive` in the builder's run, `throughput` in the review's).
- `tests/golden`'s `test_every_configuration_plans_as_it_did` passes only in the forge `forge/scratch/v3`: a post identity it compares holds the forge's path.

## From round 65 (closed 2026-12-22)

### I-300 Errand files that still say `parallelism` · P1 · open
Round 65's switch refuses the key (`[local] workers`; `[slurm] sizes` for a Slurm job's cores). 21 of the 74 TOMLs in a real work dir's `configs/` hold it, and no step changed them: after the merge each is refused. The script changes them (round 66's Q5 a). The script is built and tried on a copy: 21 files changed, none left (round 66's P12a). On `hpc` 22 files hold the key, on `param` 20 (read 2026-12-22). **Done when:** each work dir's files plan on the merged tree (round 67's P1, P2b, P2c).

### I-304 The tests' own lint · P3 · open
35 Ruff diagnostics in `tests/`, each there before the switch; `framework/` is clean. **Done when:** fixed, or the rules that do not suit tests turned off in `pyproject.toml`.

## From round 66 (closed 2026-12-22)

The first four are round 67's P0a, before the merge.

### I-307 A Slurm Run ends when its overseer's own job reaches its time limit · P1 · open
Design 31's G24 (a), your answer of 2026-12-19, says the overseer submits its successor at its warning. **It was never built, and no round said so.** The review of round 66, on `overhaul` `d6744777`:
- `run/overseer.sbatch` has no `--signal`; at `SIGTERM` the overseer only stops (`core/cli/staff.py:101`). `--requeue` does not help: Slurm requeues a job after a node's failure or a preemption, never after `TIMEOUT`.
- `[slurm.overseer]` takes `cpus` alone (`time` is refused as an unknown key), so the overseer has the same limit as each foreman, and it starts first.
- **Proof**, on the emulated Slurm, `[slurm] time` 35 s and a longer Run: the first foreman handed its task back and was replaced; the overseer's job then ended `TIMEOUT`; no job followed it; `run --wait` exited 1 (`its overseer is gone with no end written: lost`); the second foreman ran on with nobody to report to, until `orphan_after` (30 min by default).

So a Run longer than one job's time limit cannot finish by itself. `heimdall run` again takes it up where it was; finished points are kept. **Done when:** at its warning the overseer hands over to a successor that finishes the Run, on the emulation and once on `hpc`; `[slurm.overseer]` takes a job's own keys, `time` among them.

### I-308 A task handed back can go to the foreman that is leaving, and be stranded · P1 · open
The review of round 66, on the real `Overseer` and `Foreman`. `Foreman._hand_back` (`core/execution/foreman.py:555`), used at the walltime and at `SIGTERM`, requeues each task and then drains its workers; the overseer, not told that the foreman is leaving, gives the task to that foreman's idle worker, whose `Want` waits.
- **In 28 of 28 ends** the task came straight back and was returned a second time: one requeue wasted of `[runs] requeues` (5).
- **When that worker answers its drain late** (stopped 50 ms or 500 ms by the probe), it says `Bye` with the task in its slot, and the foreman's `Bye` handling (`foreman.py:436`) does not requeue it: 5 of 9 such ends left the task leased by a foreman that is `gone`. `_ask_slurm` (`overseer.py:835`) asks only about foremen `submitted`, `up` or `draining`, so the Run waits for ever. Never seen without the forced delay.

The walltime has had this since round 63; round 66's `SIGTERM` handling made it easier to meet. **Done when:** the overseer gives nothing to a foreman that is leaving; a `Bye`, a worker's or a foreman's, requeues what its slots still hold; a test stops the idle worker as its foreman leaves.

### I-309 With `[slurm] spread`, a `squeue` that is missing or hangs ends the launch in a traceback · P2 · open
The review of round 66, by a probe: `slurm.apart` (`core/execution/slurm.py:166`, called by `initiator.submit`) lets `FileNotFoundError` and `TimeoutExpired` (60 s) through, so no overseer is submitted; before `58de24ad` the launch went on. `param`'s setting is `spread`. Read, not run: when every node of the partition holds a job of yours, `--exclude` names them all, which `sbatch` likely refuses; a `-x` in `[slurm] sbatch` is not merged with it. **Done when:** no answer means no exclusion, said by a Warning; an exclusion that would leave no node is dropped, said too; the user's own exclusions are kept.

### I-310 A foreman leaving hands back a task that is being committed · P3 · open
Read in the review of round 66, not run: `_hand_back` requeues a slot in phase `commit`, `_on_Requeue` accepts `committing`, and the `Committed` that follows is ignored, so a finished point is made again. The window is a commit's length. **Done when:** a slot that is committing is let finish.

### I-311 Log codes nobody writes, a disk that fills during a Run among them · P2 · open
The review of round 66 looked for each of the 58 codes of `framework/schemas/logs.toml` in the code: 14 are never written. Most are design 31's failure table (01 § Failure modes, 03):
- `disk.low`, `disk.near_floor`: the free space is looked at when a launch starts and never again; the design stops giving tasks below `[disk] free_gb`.
- `merge.count_mismatch`: the count is compared, and a merge that differs fails (`core/execution/point.py:414`), but not under this code.
- `overseer.died`, `foreman.died`, `staff.unhandled`: a staff process's own crash is in no logstream, only in its `.std` file; a successor does not say that its predecessor died.
- `foreman.unheard`, `tool.no_count`, `beat.throttled`, `ask.capped`, `launch.shares_cores`, `key.newer_passed`, `settings.renamed`, `stage.done`: not said.

`heimdall runs --rebuild` (design 02 § Recovery) is not built either. **Done when:** each code is written where the design says, or removed with its reason; a test refuses a code nothing writes.

### I-312 With `[slurm] spread`, two ways a node can still take the overseer with it · P3 · open
Round 66's P7d3, on `param`, which ends a user's jobs on a node together: Slurm may requeue the overseer onto its own foreman's node (seen; that drill passed), and a later job of yours may land on the overseer's node. **Done when:** weighed against `sbatch --exclusive=user` or a comment in `sites`; a Run lost so is taken up by `heimdall run` again.

### I-313 The `shards` drill cannot tell a full partition from a fault · P3 · open
Round 66's P7d3: on `param` its Run was right, but got one foreman, so its two shards never overlapped and the drill says FAIL. You accepted that as no blocker. The overseer's log does not keep what `sinfo` answered. **Done when:** the overseer logs the answer it placed foremen by, and the drill says `no room` for it.

### I-314 A cancelled foreman's relay folder stays on the node's `/tmp` · P3 · open
Round 66's P7d3, on `param`: its log ends in `rm: cannot remove '/tmp/heimdall-relay.…': Device or resource busy`. Harmless. **Done when:** removed once nothing holds it, or the line is not printed.

### I-315 `heimdall u-lib archive` packs a Run's keys · P3 · open
Round 66's P1e: a Run's `run/keys/` (the secrets its overseer and foremen know each other by, 0600) stay out of `sync`, `retrieve` and `unify`, but `utilities/archive` leaves out only `logs/` and `*.partial`. Read in the code, not run. A key is worth nothing once its Run has ended. **Done when:** `run/keys/` is never packed, with a test.

### I-316 An overseer's job only a little longer than `stop_before` can be ended as it starts · P3 · open
Round 67's review (P0b): Slurm may send `--signal` up to 60 s early. With `time = "00:06:00"` and `[slurm.overseer] stop_before` at its `"5m"`, SIGUSR1 can reach the job's shell before Python handles it, and end the job. Read in the code, Slurm's timing from its manual, not run. **Done when:** planning refuses a `time` less than two minutes above `stop_before`, or the script holds the signal until Python runs, with a test.

### I-317 The app is not the prototype it was to be built from · P1 · open
Round 63 left out the prototype's frame, errand card, Run picker and command forms, and its log said done (V679 names the frame alone). [Design 34](design_plans/34_app/00_Plan.md) plans it, part by part. With it: tables take the terminal's colours, not the theme's; `s` and `k` stop and kill at one key; the Runs tab does not say how many Heimdall 2 Runs it leaves out; `[ui] refresh` is read by nothing. **Done when:** design 34's ledger is answered line by line and you have used it (⏸ U2).

### I-318 The app's Run tab offers no errand · P1 · open
`core/ui/screens/run.py`'s `errands()` looks in `<work>/errands/`; errand files are in `configs/`. On a copy of a real study's work dir it offered 0 of 34. Its test composes a line from a given name and never opens the list. **Done when:** it reads `offices.configs.config_names`, a test choosing an errand of the fixture work from the list. Design 34's U-B replaces the tab; this is worth its one commit only if that is far off.

### I-319 A Run that ended well logs `worker.died (exit 0)` · P2 · open
A direct Run of round 67's P1a ended `done`, 2 of 2 points; the app showed ten lines `f00 died (exit 0)`, at criticality Crash, and nine of the eleven workers in view `dead`. Likely, not proven: `Foreman._died` sees the process gone before its `Bye` is read (`slot.ended` still false). The line also names the foreman, not the worker. **Done when:** a worker that said `Bye` is never logged as died, with a test that delays the `Bye`; the line names the worker.

## Packages

### I-50 `runner/` as subpackages · P2 · decided
Round 11 made every runner file one job, named the families each package takes (`docs/live/code-health.md`) and made the rank check read dotted names. Left: the moves, one at a time: `core/`, `stack/`, `config/`, `plan/`, `run/`, `draw/`, `session/`, `machine/`, `cli/`. `record.py`'s identity is apart already (`identity.py`). After the split, only numpy, yoda, matplotlib and `stats` import lazily. **Done when:** moved, `test_imports` by package.

### I-51 The plugin loader for tool folders only · P2 · blocked on I-50
`bars.py`, backends, `build_stack.py` load as plugins though `tomli_w` is imported anyway. **Done when:** imported normally, the dependency set pinned by a test.

### I-52 `env/` into `shell/` and `framework/make/` · P3 · blocked on I-50
**Done when:** moved; `pth.py` puts only `runner` and `heimdallkit` on the path.

## Stack

### I-209 Build the recipes of 2026-12 · P2 · held
`7edb13d` and `46e9ef7` took the releases of 2026-12-02 (`docs/live/recipes-2026-12.md`), recipes only. Unproven: ROOT 6.42.00 (a `.00`; 6.40.00 did not link) with pcre2, vdt and GSL from the base and civetweb and vdt builtins; the FastJet patch, made on 3.5.0, on 3.5.3; Delphes 3.5.1 with ROOT 6.42. Building rebuilds App_Pythia, so every point that ran on it reruns: ask first. **Done when:** on the developer's order, the stack is built detached and light, `stack doctor` clean, and a failing release backed out or fixed in its recipe.
Round 58 (gate 8): the lab PC's LHAPDF rebuild (its sets now in `{install}/data/LHAPDF`, the `pdf_sets` digest moved) and the 24 stamps already `changed` at HEAD before it are rebuilt with this build; the Mac pins its releases in its machine.toml (round 58 P7's lines).

### I-55 The stack builder as a library · P2 · open
**Done when:** a `stack` package with exceptions; `build_stack.py` a thin CLI; `--dry-run` byte-identical for `@primary`, `@core-conda`, `packages=all`.
Advanced by round 58 (`recipes/recipe.py`, `install.py`, `progress.py`, `stack/.stamps/exports`), not closed.

### I-56 One stack registry · P2 · blocked on I-55
Four say what a package is. **Done when:** recipes gain `flags`, `version`; `heimdall_env.sh` reads `.stamps/folders`; `env/stack.toml`, `stack.py`, `packages.sh` go.

### I-57 Downloads out of `forge/` · P2 · decided
`forge/` may be emptied, losing 3.3 GB. **Done when:** `~/Himinbjorg/downloads/`, old place read for a release; the move done with the developer's yes.
Since round 58 the `downloads` setting makes the move a one-line change.

### I-58 Which checkout built `apps/` · P2 · open
**Done when:** `apps/.source` records checkout, revision, `src/` digest; `run` and `doctor` warn on a mismatch.

### I-59 `stack doctor --record` into Himinbjorg · P3 · decided
It writes into the checkout (`doctor.py:160`), and `recipes/support/`'s one row is a removed system's. **Done when:** `~/Himinbjorg/support.toml`, `--publish` copies it, the old row dropped or dated.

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
Round 13's review: `recipes/devtools.txt` pins the four dev tools, not the nine packages they pull in (attrs, referencing, rpds-py and others; P6.1's log named 13 wheels), so another machine's dev venv may differ. **Done when:** physics compared against the old stack; a tracked multi-platform lock, the dev venv's whole set pinned with it; a bootstrap for Python < 3.11; ROOT's and Geant4's GL viewers opened once.

### I-233 The live base lacks `vdt` and `cfitsio` · P2 · held
From round 44 (P1.0): both are base libraries in the recipes since `5f6c3a9` (2026-12-02, ROOT 6.42), after the live base was made. The next `build_stack.py --base` adds them and moves the base hash (`e72f5fe16f62c76f` → `a64b33926b319128`, measured), so every source-built package rebuilds and every point reruns (ask first). **Done when:** the developer times it with ROOT 6.42's rebuild, and the base holds them.

## Roots and machine

### I-75 A `WorkDir` value · P2 · open
Eight root variables, `os.environ` mutated for a record's configs. **Done when:** resolved once and passed down; the variables go.

### I-81 `editor/`'s roadmap · P3 · idea
Stays here (decided); check the icon bank's Vecteezy licence before any public repository. Left: `.cmnd` PDG subscope, C++ string injection, snippets; theme's ROOT tokens; new packages `pythia-hover`, `hep-snippets`, `hep-tasks`, `hep-statusbar`, `yoda-syntax`.

### I-82 The Mac on the conda base · P2 · held
Unproven on macOS. **Done when:** rebuilt there, suites run, a support row recorded.
Since round 58 the Mac's layers are the recipes' own (`recipes/platforms.toml`, each Mac patch under its `release`), its clang read from the base's `conda-meta` (unproven on a Mac); it pins its releases in its machine.toml.

### I-85 A real Apptainer image · P2 · held
Fake runtime only; `apptainer` is now on this machine. Name downloads first. Round 46's P12.6. **Done when:** built and run.

### I-220 A node's clock runs ahead of `hpc`'s login node · P3 · open
Measured by round 38's probe: +61.5 s on n38, at least +4.6 s on n87. What compares a file's mtime written on a node with a time taken on the login node (`--rerun-since`, a resumed `--rerun`, the registry's ages) may be off by a minute there. **Done when:** those comparisons take times from one clock (the file system's), or the probe's clock row warns past a threshold and the guide says which commands it touches.

### I-221 ROOT's configure turns builtins off silently on a node without network · P3 · open
On `hpc`'s n76 (no DNS) ROOT 6.42 switched `clad` and `builtin_vdt` off and went on (round 38 P6.3), so a build could finish with less than the recipe asks. **Done when:** the ROOT recipe passes `-Dfail-on-missing=ON` and a build without network stops naming the feature.

### I-223 A rebuild installs over the old install folder · P2 · open
Round 38 P6.4: Rivet's configure found a stale `stack/hepmc3/lib64/` beside the new `lib/` and linked against it. **Done when:** a package's install folder is cleared (moved aside, then removed on success) before it is installed again, and a test sees a stale file gone.

### I-225 The probe asks for `[cluster] time`, not its own 5 minutes · P3 · open
Round 38 P6.4: the probe's job asked for the work dir's 04:00:00, so it waited longer in the queue. **Done when:** the probe asks for its own time whatever `[cluster] time` says, or `[cluster.probe] time` is a layer.

### I-226 The base's fetch has no retry · P3 · open
Round 38 P6.3: job 173438 failed after 79 min on one cut stream from conda-forge (`stream error received`). Also round 38's postponed `build_stack.py --fetch-only`, built if a site's nodes cannot reach the network. **Done when:** `pixi install` is retried with backoff, said in the log.

## Ideas

- **I-95** Per-group identity and skip: changing yd2rt's `select` reran a 16.1 s point instead of 0.2 s.
- **I-96** Shared generation for analysis-option sweeps; needs I-95.
- **I-97** Weight variations as a band: scale and PDF uncertainty without extra generations. Not a set's `band`, which is drawn from separate points: this one reads one point's weights.
- **I-98** Shards beyond Rivet; K from threads. Parallel-points timing unmeasured. Round 46 made a shard one run of a point's chain, merged by its folder's merger (hadd, rivet-merge); a producer other than Pythia feeding copies is I-260.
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
- **I-143** `heimdall runs --queued-to M` on a run already queued: move it within or between queues. Since round 36, `heimdall runs --merge Q1 Q2` moves a whole queue's waiters after another's (V486); one run alone still cannot move.
- **I-144** `notify = "command"`: a run detached over ssh notifies by the user's own command (mail, ntfy, a webhook); `notify-send` needs a desktop.
- **I-145** Cost estimates from the records: the median duration and size of complete points with the same tools, scaled by events, in `--plan`, `runs` (an ETA) and `status`.
- **I-146** The library beyond generation points (combine groups, post stages, across Assignments), and its follow-ups: whether `results/` links are still needed, `record.FORMAT` 1 (an older Heimdall takes a library point as stale), an adopted Run's plot document naming the old identities.
- **I-147** `heimdall du`: the sizes of `records/`, `results/`, `.cache/` and the library, per Assignment and Run, with what `u-rec clean` and `u-lib prune` would free.
- **I-173** `heimdall plot --queued-to N`: a drawing waits its turn after a run, as `heimdall run --queued-to` does (Q2.4 of the audit of 2026-11-13).
- **I-174** Marginals by a derived axis: `[ranking].by` refuses a `[plot.derived]` axis today, naming its source quantity (Q3.3).
- **I-175** Library merge and import (G7). Parked on evidence: a tool's `argv` holds `{work}/configs/<A>/<card>` and the build's `exe` hash, so two Assignments, or two machines, never share a key, and merging pools nothing. The one case that could: another work dir on this machine with the same Assignment name and the same builds. The audit's conflict table and commands are in git at the close's parent (`.plans/Audit/01_…`). Before any design, a probe showing a shared key between two real libraries.
- **I-176** Queueing as a policy: `queued-to = true` meaning "after whatever runs", not an index that names a different run each time the file is run. The developer chose the index form (2026-11-13); the policy was the audit's recommendation.
- **I-177** `heimdall run <config> --why` lists the parts of a matching Run's baseline (`serials.baseline_parts`' keys, each tool's parts), as auto serial's Functional §3 says; today it names only the nearest Run's differing parts.
- **I-212** `heimdall u-lib archive A/E/R`: one Run's archive, not a whole assignment's. A Run's library links reach entries other Runs share, so its archive needs those links resolved or the shared entries copied (design 18 P2, "a later plan").
- **I-213** Folders of one's own utils: a `utils/<name>/` folder found in Heimdall, Himinbjorg and the work dir, as tool folders are, listed in `utils` (design 18's Q5, "a later plan").
