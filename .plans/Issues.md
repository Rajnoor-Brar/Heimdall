# Issues

Pending work, one issue a task: what, why, done when. Rules: [work](../docs/rules/work.md), whose pipeline ends every round here and in [Notes](Notes.md). Rebuilt 2026-11-02, each checked against the code; round 1's leftovers merged 2026-11-09; the restructure rounds' 2026-11-29, re-checked at `176de36`; the five reviews of rounds 01–12 filed 2026-11-29 (I-186–I-200; the verdicts are the reviews of 2026-11-29, in git at the close of the wrap-up's reviews (`.plans/design_plans/13_wrap_up/reviews/<X>_verdict.md`)).

**Status:** `open` · `decision` (waits for the developer) · `blocked` · `held` (ask first) · `idea`. **Priority:** P1 this cycle · P2 next · P3 when convenient.

**Next:** the rounds in [the implementation index](implementation/00_Index.md)'s order. Heimdall 3 replaced the tree these were found in: each was read against it on 2026-12-22 (round 67's P4a), and what went with the old one is closed (what was looked at: [Notes](Notes.md)). A path with `runner/` in it is Heimdall 2's; where it is now, `git log --follow` says. Parked: I-82, I-81.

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
Heimdall 3's suites (round 66's, and 2026-12-22's) passed it; it is `tests/plots/test_plot_stage.py` now.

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

### I-188 `[errand] stages = ["plot"]` is a job where `--stages plot` is a look · P2 · open
Whether a run only looks is decided three times: `session_plan.looks` (`:130-132`) and `session.run_command` (`:93`) read `--stages` alone, `run_one` (`:343-346`) the configuration too. So the key configures, registers a job and rewrites `config/snapshot.toml`, and takes `--detach` and `--queued-to`, which the flag refuses. Also `run_stages`' verdict (`stages.py:218`) names the stages asked, not run: `combine done` and `pre, post done` where nothing ran. **Done when:** one function decides a look from both, the key and the flag behave alike, and the verdict names what ran.
Read against Heimdall 2; the launch now decides its stages in `planning.stages_of`. Whether the key and the flag behave alike there is still to be tried.

### I-191 A refusal names the wrong file: an import's nested keys, a `-D` key · P2 · open
`config_imports._form` (`:25-35`) checks an imported file's top-level tables only; the walk runs once on the merged tables (`config.py:197`), so `[cfgs.x.typo]`, `[plot.bogus]`, `[quantities.q.bogus]`, `[stats.bogus]` or an unknown key in an imported file are refused naming the importer, against V421; the loader's `origins` know the file. Alike, `-D errand.tag=x` is refused as `where: <file>: [errand]`. No fixture file imports another. **Done when:** each names the file, or the command line, that wrote it, with a fixture that imports.
Still so to read: `config_imports` knows the origins, and the walk runs on the merged tables.
Read again 2026-12-25 (design 35's [viability check](design_plans/35_editor/06_Viability.md)): the `-D` half and an import's misspelt keys are placed rightly now. Left: a wrong reference in an import (`points`, `chain`, `needs`, `plot_points`) or a wrong plot title names the importing file, which has no such table. **Done when:** each names the file that wrote the key, held by an errand that imports another (the test's own: a new fixture errand would change the golden identities). **Plan:** [round 71](implementation/71_editor/00_Plan.md), P1.4.

### I-200 The reviews' dead and duplicated code · P3 · open
- **Dead:** `swept` (`config.py:388` reads a key the schema refuses, so `Configuration.swept`, `config.py:446-448`, `config_model.py:359, 368` and `--show-config`'s `swept: True` are dead); `plot_style.without_look`; `complete.CD_DIRS`; `config_check.CLUSTER_JOB_KEYS`; read by tests only: `knowledge.PAGE_CAP`, `ROW_CAP`, `CONTEXT_CAP`, `plotdoc.KNOWN`, `report_sources.HEADLINE`.
- **Twice:** the keep words (`cli_parse.KEEPS`, `paths.KEEP_WORDS`, `KEEP_HELP`); `library`'s actions in `choices` and its help; `schema.FIGURE_OWN` and `TABLES`, hand copies of `run.toml`; `config_check.DENSITIES`; defaults in code and `run.toml` (a tool's `shards`, a figure's class, the ranking's `cost`, `aggregate`, `trim_min`); the colour pattern (`sweep_sets.COLOUR`, `palettes.COLOUR`); `plotdoc.py:402-408` and `:712-718`.
- **Said wrong:** `recipes/base.toml:45` names Paint among tomlplusplus's users (deleted in round 24); the file held another session's uncommitted change at round 24's close, so it was left.
- **Said nowhere:** `setup --git`'s help omits `yes`; `bifrost --shell`'s and `image`'s choices are in no help.
- **Placed wrong:** `plot.py`'s `metric_label`, `metric_pages` are the stats stage's (`measure`); `labels = "none"` in `figure_classes.toml` relies, unchecked, on a `refuses` or `only` rule.

**Done when:** each is gone, made one, said, or moved.
2026-12-22: of the dead names only `KEEPS`/`KEEP_WORDS`/`KEEP_HELP` (now one, derived) and `FIGURE_OWN` are left; the rest of the list is not looked at again.

## Safety net

### I-07 A Run left to itself, by hand · P1 · open
By hand on the lab PC: launch a Run, close the terminal; `heimdall runs` and the app from another; the same over ssh. After a real reboot a live Run is `lost?`, and `heimdall run <AER>` takes it up. Tests start and kill the staff, but none reboots or closes a real terminal. **Done when:** each was seen.

### I-76 Tests independent of their order · P2 · open
Round 13 gave each xdist worker a scratch root of its own (`forge/scratch/xdist-<id>/`, `docs/live/suites.md`), and `-n 4` over `tests/runner -m 'not slow'` went from 17 and 32 failures to none in the round's two runs. Its review (2026-11-30) ran it four times: three passed (2978 passed, 2 skipped), one had 3 failures, `test_status.py::test_a_hub_names_itself_by_its_pid_and_says_who_it_is` among them (the other two names were lost to a `tail`). That test asserts its first hub takes `heimdall-watch-<pid>`, so a hub an earlier test in the same worker left open would break it; which test leaves one was not found. **Done when:** `-n 4` passes ten runs in a row.
The test named went with the live view. Heimdall 3's suites were run in parts, not under `-n`: count again first.

### I-237 `test_draw_pool`'s stop fails in the whole suite only · P3 · open
From round 44 (P6.2). (Its other half, `test_the_runs_of_a_run_toml_draw_together`, reads a stat set's file since round 53 and passes.) `test_draw_pool`'s `test_stop_at_one_slot_leaves_no_part_file` failed once in the suite (`DID NOT RAISE KeyboardInterrupt`) and passes alone: timing under load. **Done when:** it passes in three whole suites running (it passed at `1c884bdf` and `1c866840`).

## Retirements

### I-25 Retire what is left for retired names · P2 · open
Rounds 03 to 05 removed `migrate.py`, the probes, `paths.RETIRED`, the rename tables and the old top-level `[master]` table's refusals. (`[file].master`, the assignment master, is live and stays: `run.toml`'s `[file.master]`, `config.py:183`; review B found this text said otherwise.) Left (2026-12-13; `build_by_hand.txt` and `strict=False` are gone): `recipes/machine.py`'s adopt; the shell's `heimdall_status`, `heimdall_stash`, `heimdall_forge`, `heimdall_stack` (`env/heimdall_env.sh:199`, "kept for a release"); `strict=False`. **Done when:** gone.
2026-12-22: the four shell functions (`env/heimdall_env.sh:203`) and `recipes/engine/machine.py`'s `adopt` are what is left.

### I-30 Mark unproven toolkits · P3 · open
`proven = [...]` in a toolkit file after a recorded build; `--toolkits` shows "unproven". **Done when:** listing says so.
Since round 58 a recipe's release says `proven`, `new` or `broken`; a toolkit does not.

### I-68 Live-state files keep a reader for old forms · P2 · open
`workdirs.toml`, `.stamps/` carry no version. **Done when:** a `format` key, a reader kept per change, and a backup beside itself before a rewrite.

## Session and CLI

### I-351 `heimdall check` runs no plot check · P1 · open
Found 2026-12-25 by design 35's [viability check](design_plans/35_editor/06_Viability.md). `cli/check.py:121` calls `build_plans` without `checks=PlotChecks`, which `run` and `show` pass, so it says `ok` and exits 0 for eight mistakes `run --plan` refuses: `draw` naming no set, a band that is no curve axis, a label citing an unknown quantity, a data map without a file and others. A regression of round 65 (`1bdfed1b`): before it, `build_plans` ran them itself. Its docstring and `docs/stable/guide/validation.md` say it runs them. **Done when:** it does, with a test a check. A file that passes today may then fail. **Plan:** [round 71](implementation/71_editor/00_Plan.md), P0.2.

### I-352 A `/* … */` block in a Pythia card reads differently in Heimdall and in Pythia · P2 · open
Found 2026-12-25 by design 35's viability check; run against Pythia 8.319 the same day. Pythia knows a block only when its marks have something after them on the line. So with `/* switched off`, Pythia leaves the block out and Heimdall sends it; with a bare `/*`, both apply what is inside, against the manual; and a bare `*/` never ends a block, so Pythia alone would leave out the rest of the card. No fixture card has one; no study's cards were searched. **Decided (2026-12-25):** a card with a line that begins `/*` or `*/` is refused, naming the line, with `!` a line as the hint. **Done when:** it is, held by a test. **Plan:** [round 70](implementation/70_cards/00_Plan.md).

### I-354 An `include` in a Pythia card can override the point's own settings · P1 · open
Found 2026-12-25, same check, run against Pythia 8.319. Heimdall sorts a card's lines by name, `include` among them, and Pythia applies the included file where the line stands. So a card written `include = common.cmnd`, then `Beams:eCM = 200.`, becomes the other order: with `eCM = 5000.` in the file, Pythia ran at 5000. Any setting named before "include" is hit (`Beams`, `BeamRemnants`, `ColourReconnection`, `HardQCD`, …), a swept one too. Beside it, only the line enters the identity: the file can change and nothing reruns. `include` is Pythia's coming way to load a tune (`Tunes.xml`), so refusing it whole would not last. **Yours, recommended:** Pythia's own (`tunes/…`, `setups/…`) allowed and read first, as `Tune:pp` is; a file of the user's refused, with the hint `card = ["common.cmnd", "mine.cmnd"]`, which Heimdall joins in order and hashes. The points of a card that has one get a new identity, and rerun. **Done when:** neither passes silently, held by tests.
`Vincia:Tune` has the same fault (run against 8.319, 2026-12-25): it is missing from `[card] leading` in Pythia's `tool.toml`, so it is sorted last and its tune overrides the card's own settings. `Vincia:Tune = 0` with `MultipartonInteractions:pT0Ref = 2.4` ran at 2.24. It joins `leading`; only cards that set it rerun. `Tune:ee` is lost when `Tune:pp` is set too (written after it, and it sets an `ee` tune of its own). `Main:subrun` makes Pythia skip every line sorted after it. `Init:plugins` must come before its plugin's settings, which Pythia else refuses. A quantity's own `gravity` (I-356) does not replace this: these lines may stand in a base card, and must lead without being told. **Plan:** [round 70](implementation/70_cards/00_Plan.md).

### I-355 A quantity whose values are cards · P2 · open
Asked by the developer 2026-12-25. A card can differ between configurations (`[cfgs.x.vars]`) but not between the points of one, but by a tool table for each card, chosen by `@<quantity>`. **Proposed:** `to = { "pythia/card" = true }`, as `"pythia/seed" = true` is written; a row's value is a card or a list of cards, found as `[tools.x].card` finds them, and read after the table's own cards, so it lays over them or, with none, is the card. A list is read in the order written: `[A, B]` is not `[B, A]`. The point's quantities still win over it. Identities already hash the final lines, so no other point reruns. **To settle in its plan:** the baseline (V322's rule for a chosen tool), `[writes.<tag>].card` (V325), the tools whose `render.py` takes one base card. **Done when:** two cards are two points of one Run, each hashed by what it holds, held by tests. **Plan:** [round 70](implementation/70_cards/00_Plan.md).

### I-356 A quantity says where its line stands in a card (`gravity`) · P2 · open
Asked by the developer 2026-12-25, after I-354. A quantity's lines are sorted by name in every card, and nobody can change it: after the base in Herwig and Delphes, before it in Whizard, after `launch` in MadGraph. A script reads top to bottom, so one line may need to stand before another. Sherpa's card is a tree, where order says nothing. **Proposed:** `[quantities.<q>] gravity = <integer>`, 0 when left out; higher settles lower in the card, negative rises, equals stay sorted by name, so no card written today changes. One number for every tool, or a table, `gravity = { mg = -1, pythia = 0 }`, keyed as `to` is; a compound quantity's field has its own. A setting that is not varied takes its gravity from its tool's folder, `[card.gravity]`, a list of the settings known to matter, which replaces `leading` and which a work dir's own `tools/<tool>/` may add to. A changed order reruns the points whose card changes. **Beside it:** gravity moves a line among the point's own, not into the base card; for that, a comment `heimdall: settings` in a script's base card, where the point's lines go. **To settle in its plan:** whether `[tools.x].settings` needs a place too, and a particle's grouped lines in Pythia. **Not tried:** a real case in MadGraph, Herwig, Whizard or Delphes. **Done when:** gravity orders the lines in a `free`, a `sequential` and a rendered card, and a card without it is byte for byte as before, held by tests. **Plan:** [round 70](implementation/70_cards/00_Plan.md).

### I-353 `heimdall log` misreads the path of a log file · P2 · open
Found 2026-12-25, same check. `heimdall log records/<A>/<E>/<R>/logs/001/points/<point>/pythia.1.avro` ends in `no point 001`: `tools/targets.py:35` takes the launch's number for the point. **Done when:** a point's log, a shard's, and one of `staff/` or `stages/` open by their path. **Plan:** [round 71](implementation/71_editor/00_Plan.md), P0.4.

### I-357 The console never says `unheard` when it lists two Runs · P2 · open
Found 2026-12-25, reviewing design 35. `view.watch` ends with `reader.forget(<this Run's files>)`, which drops every other Run's from the shared `find.Reader` (`framework/core/watcher/{view,find}.py`), and `runs_facts.look` reads all Runs through one. Probed with a clock of its own: after 95 s of silence one Run alone counts 95 s, beside a second one 0 s. So a killed overseer's Run looks alive for good. **Done when:** `watch` forgets only its own Run's old files, and a test holds two Runs, one silent. **Plan:** [round 71](implementation/71_editor/00_Plan.md), P0.5.

### I-358 An archive of a Run with the work dir's own Rivet plugins cannot be reinstated · P1 · open
Found 2026-12-25, reviewing round 70; the round did not make it. A point whose plugins are the work dir's has `run/plugins/<key>/` in its record, links into `build/Rivet/` (`point.loads`, `framework/core/execution/point.py`, I-349, `2658e9b2`). `heimdall library archive` packs the links as they are and clears the Run; `library reinstate` then refuses the file: `link records/Demo/jets/03_single/run/plugins/…/DecayRiv.info → …/build/Rivet/DecayRiv.info leaves records/Demo: refused` (`archive.members`, `framework/utilities/archive/archive.py`). `test_an_archive_reinstated_in_another_work_dir_reads_as_before` holds it, and fails before round 70 too. **Proposed:** `run/plugins/` stays out of an archive, since the folder is made again when a point starts; an archive already written needs `reinstate` to skip those links. **Done when:** that test passes, and an archive written before the fix is reinstated.

### I-359 A sweep's numbers file is not Heimdall 2's · P3 · open
Found 2026-12-25, reviewing round 70; it is older. `test_the_demo_runs_direct_to_todays_products[Demo/seed_sweep]` finds `statistics.json` with `energies`, `lepton` and `pt0ref` under a value, which Heimdall 2's has not, so the numbers stamp and the explorer differ too. **Done when:** the test allows the difference, or the keys go, as the developer decides.

### I-338 A wrong type in an errand can crash the loader · P2 · open
Found 2026-12-23 while planning design 35: with some 60 keys of each fixture errand given a list of lists, 102 loads ended in a `TypeError` or `AttributeError` in place of a refusal. `[errand] configuration = ["a"]` is one (`config_imports.py:523`, `_own_of`: unhashable list); a table given as a list (`cfgs = [["x"]]`) is another. **Done when:** every such value is refused with its key's place, held by a test that gives each key of the fixture errands a wrong type. Probed again 2026-12-25 with seven wrong values a key: 456 crashes in 10,486 loads, at eight places. **Plan:** [round 71](implementation/71_editor/00_Plan.md), P0.3.

### I-204 `Status.hh` and App_Pythia at the next rebuild · P3 · held
Held until App_Pythia is rebuilt for another reason (a rebuild reruns every point that ran it: the invariants). Three fixes at the source of what round 21 bounds in the reader (the records audit's R8 and its volume file's Not findings, in git at round 21's close's parent, `.plans/audits/records/`): `Status::Reporter::send` cuts a message so its line fits PIPE_BUF, so a full pipe drops whole lines and never cuts one (the reader resynchronises a cut line since round 21, `status_lines_lost`); it sends `dropped()` in its last `summary`; App_Pythia's running `xsec` is throttled as `progress` is (`App_Pythia.cc:308-309`, one a chunk today). **Done when:** built, and a status line over PIPE_BUF arrives whole.

### I-131 TAB completion, by hand · P2 · open
Tested by a driver, not in a terminal on a real work dir, nor under a cluster login node's bash (its `compopt` is unchecked: bash before 4 gets no `nospace`). **Done when:** TAB after `heimdall `, `heimdall run `, `heimdall plot Demo/…/` and `heimdall runs -s ` answers in the lab PC's shell and on the cluster's, or a note says which bash lacks what.

### I-160 Command forms in the agent's context · P3 · open
`heimdall context` lists each command by its help sentence, with no arguments (the retired ones are gone since round 03). Wanted, and set aside by the developer on 2026-11-13: each live command in its minimal working form and most likely use; the dry form first for one that writes or costs (`run … --plan`, `clean --plan`). A form written by hand drifts, so the forms should sit beside `cli.parser()` with a test that parses each. Two arguments have no help text (`help [command]`, `image [action]`). After the run-reference rule, which changes `watch` and `stop`. The design and the drafted forms: the audit's file 08, in git at the close's parent (`.plans/Audit/08_Context_Command_Forms.md`). **Done when:** every live command has a form in `heimdall context`, a test parses every form, and `CONTEXT.md` stays under 16 KB.

### I-166 A Run can use two versions of the code · P2 · open
Each late stage of a Run is a new process, `heimdall stage …`, and a foreman on Slurm starts when its node comes: each loads the checkout as it is then. So a `git pull` during a Run mixes versions, which on Heimdall 2 failed a plot once (2026-11-15) and could decide wrongly too. [updates](../docs/stable/setup/updates.md) says not to pull while a Run is live on Slurm; nothing checks it. **Done when:** a stage or foreman whose checkout's revision is not the launch's refuses, or warns, naming the command that redoes it.

### I-167 Short commands import too much · P3 · open
Measured 2026-12-22, the PC compiling: `heimdall u-env where` 0.44–0.46 s, `heimdall runs` 0.48 s (0.2–0.3 s idle in 2026-11, on Heimdall 2). A daemon was designed and shelved (2026-11-15). **Done when:** measured idle; past 300 ms, what those commands do not use is imported by the commands that do.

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

### I-208 The matplotlib catalogue's other ideas · P3 · idea
Design plan 16's catalogue (in git at rounds 25–35's close commit's parent, `.plans/design_plans/16_mpl_only/P7_catalogue.md`) had 60 ideas; Q18 picked C1–C9, R1, F1, F5 and H6, all built. The rest wait: R2–R7, R9 (R8 is I-185); H1–H5, H7–H9; P1–P8; F2–F4, F6; U2–U5; C10. **Done when:** each is picked into a plan or dropped.

### I-214 The landscape's colour map has two defaults · P2 · decision
Found by round 41 (P3.3). The schema's `[stats.landscape_map]` default (`viridis` at HEAD; `viridis_r` in the developer's uncommitted `run.toml`) and `framework/stats/style.toml`'s `[landscape] map` (`viridis` at HEAD; `viridis_r` uncommitted too since 2026-12-05). Since round 41 an errand without `landscape_map` draws the style file's, so the schema's default reaches no landscape. One fact, one owner: the schema's default would become `default` (the look's), as `[stats] formats`' is. Since `e221a53f` both say `viridis_r`, so nothing drawn disagrees; two owners remain. **Done when:** the developer says where the default lives, and the other names `default`.

### I-218 Plot pages on per-job stamps; one drawing budget for the machine · P3 · idea
Round 41's Postponed (R41 G7, G2). Plot pages are cleared and drawn whole each time, where stats' drawings keep what did not move (`stamps.json`); and `[plot] workers` bounds one command, not the machine (a budget across commands needs a daemon or a lock file). **Done when:** each is planned after round 42's close, or dropped.

### I-227 A large Run's table is written whole · P3 · open
From round 42 (P2.3, Y5 of round 44: CSV kept). `stats.run_table.write_run` rewrites `statistics/table/<lens>.csv` whole when a key, the metric list or the metrics' code moves; at 10⁴ points × 10³ observables that is about 5.3 GB and 41 min (measured: 10⁵ rows 24.6 s, 52.6 MB; 5·10⁵ rows 122.1 s, linear; the time the metrics', 0.25 ms a row). The largest real table seen holds 5 760 rows. Ways out, none chosen: a table a set, metrics cached beside the store by key, a binary format. **Done when:** revisited past 10⁵ rows, or one way chosen.

### I-228 Debias has no null for the log deviations · P3 · open
From round 42 (P4.2). `chain.NULLS` holds the fixed nulls only (χ²/ndf less 1, `chi2_sigma`, `tail_excess_sigma` less 0). `log_dev_shrunk`, `log_dev_l4`, `log_yield_ratio` expect, under a true curve, a noise floor set by its own errors, which the store's entry has (design 20's "noise floor for the log deviations"). **Done when:** a metric's `null(entry)` in the registry, or the developer drops it.

### I-229 `stats/metrics.py` and `means.py` do not open "One job:" · P3 · open
From round 42 (P4.4): 755 and 549 lines, under `test_sizes`' 800 but over the round's 300; neither cut nor reworded. **Done when:** each is cut, or its docstring opens "One job:".

### I-243 "stratum" names two things · P3 · decision
From round 50's P8. A stat set's `within` strata and the marginals' peer groups (`[ranking] stratum_weights`, older) are both "stratum"; the glossary gives both. **Done when:** one is renamed, or the developer keeps both.

### I-249 The system's lualatex lacks luaotfload · P3 · idea
From round 43's P4. Without Heimdall's TeX Live first on PATH, lualatex fails (no `texlive-luatex`), and its test is skipped; Heimdall's own TeX Live answers it (P6). **Done when:** doctor's `tex` row says so when the system's TeX is the one in use, or the skip is accepted.

### I-169 The documents' layout leftovers · P3 · open
Each found by round 05b and blocking nothing: `heimdall rank`'s marginal table is 120 wide (the robustness mark, `×0.23 (n = 2: not robust)`, is 25 characters), so no header brings it under 80; the registry's notes write powers with a caret, printed as `e^0.6` and `^¼` (`stats/metrics.py:682, 692`); a "Made by" may leave one line alone on a page, since each of its sentences is a paragraph that no widow penalty binds. **Done when:** each is fixed.

## From rounds 40–58 (closed 2026-12-13)

### I-253 A HEPData record's objects named by the record, not the analysis · P3 · decision
From round 51 (I3): R4 names them `/REF/ins1116258v1/…`; HEPData's own YODA export names them `/REF/ZEUS_2012_I1116258/…` (its record metadata names the Rivet analysis; the YAML archive does not). Drawing works either way. **Done when:** the developer says whether a record naming a Rivet analysis takes the analysis's names.

### I-254 The duet family on dense sets · P3 · open
From round 52 (I6–I8, I10; a real study's 480-point set copied to `forge/scratch/round52/density`): square cells make a duet of 8 values 11.6–16 in tall, duet_matrix up to 21 in and duet_slices up to 27 in, against A4's 9.2 in; pareto draws 17 fronts, each a legend entry and a recycled marker; parallel's split nodes (`nodes = "axes"`) run long names into the next axis; duet_slices took over 10 min. **Done when:** cells give up `aspect` past the page's height, matrix and slices page by height, later fronts fold into one class, and the axes' names keep apart.

### I-255 The contour duet's leftovers · P3 · open
From round 52 (I9), after `41d771b0` (V603) built the contour duet: its colour bar prints level bounds to 4 decimals (1.7293); a contour duet_matrix at 10 facets a row is unreadable, so the overview and matrix stay grids. **Done when:** the bar's bounds take the loss's figures, and the matrix's form is decided.

### I-256 `fit.clipped` says a label clipped that a full draw keeps · P3 · open
From round 52 (I5): duet `lepton_process-lepton_process_processtype` notes `text clipped: "lepton_process_processtype"`, yet after a full draw the label lies inside (x0 = 4 px): measured after one `draw_without_rendering` while the constrained layout still moves it. **Done when:** measured after a second layout pass, and the note gone.

### I-258 Temporary file names carry no host · P3 · open
From the concurrency audit (K5, round 45's Postponed; score 10): matters only when two hosts write one Run, whose main way round 45's P2.1 closed. **Done when:** a temporary name holds the host, or two hosts writing one Run are shown not to happen.
Heimdall 3 gives `work.db` one writer; other files are still named by pid and thread alone (`fileio.py:26`).

### I-259 Threads the runner does not count · P3 · idea
From the concurrency audit's "not read" (round 45's Postponed): threads inside the tools; BLAS/OpenMP threads in the draw pool's workers and stats' fits (no `OMP_NUM_THREADS` set); the dealer's throughput with a slow copy. Each is a measurement first. **Done when:** measured, and each either bounded or left with its number.

### I-260 Slurm and shards: what waits on evidence · P3 · idea
From round 46's Postponed (design 19's "later, on evidence", design 22 gate 1 item 8): the generic dealer (copies fed by a producer other than Pythia; overlaps I-98); node-local scratch (cluster audit A6); the finish job notifying (A8, overlaps I-144); cost estimates that stop a point that cannot finish (I-145); sizes chosen by the queue (Q8b's (b)); `sbatch --test-only` sizing; quota estimates in `--plan`; Docker (QI5); HTCondor and PBS (I-105); `-n <cores> -c 1` with `srun` steps if `spread`'s race is seen to cost. **Done when:** each is built on a measured need, or dropped.

### I-261 Spare shards: the library and lazy spares · P3 · idea
From round 54's Postponed: a stopped spare's library entry is left incomplete, so another Run asking for that shard runs it again (a partial entry must never be read as a sample); lazy spares (started only when a shard fails, stalls or outlasts the others), set aside for a fan-out at once (design 27). Also the local `heimdall runs` counting spares among shards (round 54's P5 note). Lazy spares are round 66's P1g since 2026-12-22 (the developer's request). **Done when:** P1g built; the rest designed, if a measured Run asks for it.
P1g is built (V712). Left: the library entry of a stopped spare.

### I-263 The explorer and the documents' leftovers · P3 · idea
From round 57's Postponed: a browser test of `heimdall.js` (D20; today `tests/js/explorer.test.js` holds its chain to Python under node); the explorer re-weighing more than weights (means, gates, debias, trim: recorded mode, U3); user-declared views (V11). **Done when:** each is built or dropped.

### I-264 The recipes' leftovers after round 58 · P3 · open
From round 58's Postponed: FastJet 3.5.3, Rivet 4.1.5, YODA 2.1.5 and ROOT 6.42.00 are not in the lab PC's cache, so their Mac patches were not dry-run here (the older releases' were, Notes); the recipes' `gb` and `minutes` keys exist and no recipe gives them (P5.5 records each build's real minutes in its stamp). **Done when:** the patches are checked where those releases are cached, and each recipe's `gb`/`minutes` is filled from a build.
FastJet 3.5.3, YODA 2.1.5, Rivet 4.1.5 and ROOT 6.42.00 are in this PC's cache now.

### I-265 The data-in-code audit's open findings · P3 · open
From the audit of 2026-12-03 (in git at the close's parent, `.plans/audits/data_in_code/`); A1–A3 went with round 43 and 57's documents (`documents/latex/`, `documents/web/`; `typeset.py`, `webpage.py`, `viewer.py` gone). Open: A4 shell and starter templates written inline; B1 the statistics' words in code; B2 a metric's two label tables; B3 eight listing-column tables of one shape; C1 the line-style words four times, in two orders; C2 the look keys' values and ranges in code, so the editor schema has no enums; C3 key lists mirroring a schema table (overlaps I-200); D1 `tool.toml`'s own schema in code (I-200); D2 runner defaults mirrored by the templates' comments (I-200); D3 `build_stack.py`'s site-tunable lists; D4 `complete.KINDS`/`FREE` a second description of the parser. Nothing touches an identity (`serials.TOOL_PARTS` ask first). **Done when:** each is moved to data or kept in code with its reason.

## From round 60 (closed 2026-12-14)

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
- `tests/core/tools/test_spares.py::test_quorum_the_first_three_merge_and_the_hung_spares_stop` expects both sleepers started before the third shard ends: under load one had not, and is rightly `spared`, not `cancelled` (once, 2026-12-23; alone, five of five pass).
- `tests/golden`'s `test_every_configuration_plans_as_it_did` passes only in the forge `forge/scratch/v3`: a post identity it compares holds the forge's path.
`test_foreman.py`'s own-server cause is fixed (`1444d6c6`). `test_costs`' two still fail on a loaded machine (2026-12-22).

## From round 65 (closed 2026-12-22)

### I-337 `param` still runs its old image · P3 · held
On the developer's word ("Dont bother with param", 2026-12-23): its shim runs the old image, `sync = ["lab"]` is in its `machine.toml`, its checkout is of 2026-12-23, before the commands' new names and before a Run with spares went on to its plots (`78d622a0`). The new image lies beside the old one, tried. **Done when:** taken up: `git pull`, the shim at the new image, `sync = []`, `heimdall build` in the work dir. Never let its login node try to log in here: `param` then stopped answering this PC for six hours.

### I-304 The tests' own lint · P3 · open
35 Ruff diagnostics in `tests/`, each there before the switch; `framework/` is clean. **Done when:** fixed, or the rules that do not suit tests turned off in `pyproject.toml`.

## From round 66 (closed 2026-12-22)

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

### I-321 A foreman smaller than a shard is submitted, and runs it squeezed · P3 · open
`sizing.slots` gives every size at least one worker, so with `[slurm] sizes = [8, 4]` a shard that needs 6 cores also goes to the 4-CPU job, where its tools share 4. Only a task larger than every size is refused (`slurm.refuse_too_large`). `--plan` says `4 CPUs: 1 (4 + 2 = 6 > 4)`. **Done when:** a size no task fits is left out with a notice, or the squeeze is decided to be wanted and said in the guide.

### I-322 `[logs]` is read from its defaults alone · P3 · open
Design 31 03 lays `[logs]` in machine.toml, heimdall.toml and `[errand.logs]` over `schemas/defaults/logs.toml`; `core.logging.catalogue.defaults` reads that file and nothing over it. `--log-intensity` and `--log-packaging` work, and `[heimdall.run] log_intensity` sets them for a work dir; `flush_every`, `tool_tail` and the packaging levels' numbers cannot be set. **Done when:** machine.toml's `[logs]` is laid over the defaults, or the design drops it.

### I-323 `[watch] columns` does nothing · P3 · open
`machine.toml`'s `[watch] columns` is read by `paths.watch_settings`, which nothing calls: the grids of points it set went with Heimdall 2's view. **Done when:** the key is refused with a word on what replaced it (`[ui] density`), or it sets something.

### I-324 Planning a large sweep looks the tool folders up anew for every point · P3 · open
A run's plan of several thousand points takes about 4 ms a point, and one point more for each shard: 2,940 points of 25 shards take some four minutes. `check` plans what differs once, and in processes, since round 67.1 (V753); `run` must plan each. `paths.tool_chains` is about an eighth of it (`tool_roots()` looks for the work dir at each call, ten a point), drawing the command lines and cards (`tools_argv._render`) a third to a half, and Sherpa's card is read and written as YAML for every shard. **Done when:** the roots are looked up once a plan, a card that differs in its seed alone is drawn once a point, and a real study's largest errand is timed before and after with the same identities.

### I-326 `run --on`, `--detach`, `--queue`, `--worker` are refused · P3 · open
`heimdall run` lists them and answers "the machine's run registry and local queue are not built yet" (`framework/core/cli/INVENTORY.toml`). `heimdall site do <site> -- run …` does what `--on` would. **Done when:** built, or taken out of the command and its help.

## Packages

### I-52 `env/` into `shell/` · P3 · open
**Done when:** moved; `pth.py` puts only `runner` and `heimdallkit` on the path.
`make/` is moved (`framework/make/`); `env/` is as it was.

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

## Roots and machine

### I-75 A `WorkDir` value · P2 · open
Eight root variables, `os.environ` mutated for a record's configs. **Done when:** resolved once and passed down; the variables go.

### I-81 `editor/`'s roadmap · P3 · idea
Stays here (decided); check the icon bank's Vecteezy licence before any public repository. Left: `.cmnd` PDG subscope, C++ string injection, snippets; theme's ROOT tokens; new packages `pythia-hover`, `hep-snippets`, `hep-tasks`, `hep-statusbar`, `yoda-syntax`.
Source: [editor options audit](audits/editor/00_Index.md), 2026-12-23: workdir-first VS Code/Zed capabilities, package findings, domain coverage, diagnostics and AI options. **Done when:** its selected findings have passed their closing checks; unselected ideas are explicitly deferred or dropped.
Plan: [design 35](design_plans/35_editor/00_Plan.md), written 2026-12-23, approved 2026-12-25, its phases 0 to D [round 71](implementation/71_editor/00_Plan.md); it homes every item of the audit, and of the [design audit](audits/35_1_editor_design/00_Index.md) of the plan itself.

### I-82 The Mac on the conda base · P2 · held
Unproven on macOS. **Done when:** rebuilt there, suites run, a support row recorded.
Since round 58 the Mac's layers are the recipes' own (`recipes/platforms.toml`, each Mac patch under its `release`), its clang read from the base's `conda-meta` (unproven on a Mac); it pins its releases in its machine.toml.

### I-220 A node's clock runs ahead of `hpc`'s login node · P3 · open
Measured by round 38's probe: +61.5 s on n38, at least +4.6 s on n87. What compares a file's mtime written on a node with a time taken on the login node (`--rerun-since`, a resumed `--rerun`, the registry's ages) may be off by a minute there. **Done when:** those comparisons take times from one clock (the file system's), or the probe's clock row warns past a threshold and the guide says which commands it touches.

### I-221 ROOT's configure turns builtins off silently on a node without network · P3 · open
On `hpc`'s n76 (no DNS) ROOT 6.42 switched `clad` and `builtin_vdt` off and went on (round 38 P6.3), so a build could finish with less than the recipe asks. **Done when:** the ROOT recipe passes `-Dfail-on-missing=ON` and a build without network stops naming the feature.

## The console and the command line (two audits of 2026-12-22, what round 67.2 left)

Each was seen on `ace2190d`. What round 67.2 repaired is not here.

### I-327 A failed Run looks like a done one, and nothing says that a Run ended · P1 · open
Every ended Run is offered the same buttons; a `lost?` one has no Run again. No toast, bell or terminal notice tells of an end. **Done when:** a failed Run leads with why and with taking it up; with any page in front, an end gives one notice.

### I-328 The Runs page: tall, moving, and an old Run cannot be found · P1 · open
A closed Run takes 5 rows; moving opens and closes them under the cursor; `/` finds nothing there and the longest list is 50 Runs or a month; `latest … month all done failed` is two choices in one row. **Done when:** a row a Run, the opened one beside or below, `/` over all of them, each filter named.

### I-329 A long name hides every Run's state in a picker · P1 · open
`Picker.draw` lines the notes up after the widest name, whatever its own width: at 80×24 one of 47 letters pushes every state off. **Done when:** a state is in view at every width, the name cut in its middle.

### I-330 The light theme's contrast · P1 · decision
`warning` on white is 2.65:1, where 4.5:1 is the least for text. The colours are the developer's. **Done when:** each tone that carries words passes in both themes, measured by a test.

### I-331 Low and narrow windows · P2 · open
At 60×20 no errand can be chosen, and the page does not say so; at 80×24 the advice of a Sites page without a site leaves its form two rows; `m` on Watch shows nothing under 30 rows; the rail and the wordmark never yield. **Done when:** each page's first act is reachable at 80×24, tested, and a smaller window says the size it needs.

### I-332 The console's own ways: one letter, one meaning · P2 · decision
`p` and `r` are plan and launch on Run, pause and resume on Watch; a command's output has a third of its page; Watch cannot go to another Run; a task's log is another program's screen; `ctrl+p` knows commands and no ended Run, errand or setting. A design of its own (the audit's direction: Runs and Studies in nine pages' stead). **Done when:** the developer has chosen, and a plan is written.

### I-333 `heimdall --help` and `heimdall runs` in a terminal · P1 · open
The help is 84 lines, up to 198 wide, and never says that `heimdall` alone opens the console. `heimdall runs` puts the live Run last and writes UTC machine times. **Done when:** one screen by what one wants to do; live Runs first, times as the console writes them.

### I-335 What the console keeps of a long output · P3 · open
A command's lines are kept twice and without a bound (`Child.lines`, `Said.lines`); a staff log that grows is read whole again, though no longer when it has not changed. **Done when:** measured on 100,000 lines, and bounded if it matters.

### I-336 Small ones of the console · P3 · open
Watch shows three totals for the same points; a configuration's description is cut beside empty rows; a task's log names neither the tool nor the time of a line; `formatting.bar`, `spinner`, `SPINNER` and `method` have no caller. **Done when:** each is gone.

## From the developer's test Runs (2026-12-23 and 24, here and on a cluster)

Each traced to its cause in the code or the Runs' records, 2026-12-24. Fixed on `task-graph` in this order, on the developer's order of that day; an issue leaves with its fix.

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
- **I-142** `heimdall docs --drift` flags a code cite of a superseded `V<n>`.
- **I-144** `notify = "command"`: a run detached over ssh notifies by the user's own command (mail, ntfy, a webhook); `notify-send` needs a desktop.
- **I-145** Cost estimates from the records: the median duration and size of complete points with the same tools, scaled by events, in `--plan`, `runs` (an ETA) and `status`.
- **I-146** The library beyond generation points (combine groups, post stages, across Assignments), and its follow-ups: whether `results/` links are still needed, `record.FORMAT` 1 (an older Heimdall takes a library point as stale), an adopted Run's plot document naming the old identities.
- **I-147** `heimdall du`: the sizes of `records/`, `results/`, `.cache/` and the library, per Assignment and Run, with what `u-rec clean` and `u-lib prune` would free.
- **I-174** Marginals by a derived axis: `[ranking].by` refuses a `[plot.derived]` axis today, naming its source quantity (Q3.3).
- **I-175** Library merge and import (G7). Parked on evidence: a tool's `argv` holds `{work}/configs/<A>/<card>` and the build's `exe` hash, so two Assignments, or two machines, never share a key, and merging pools nothing. The one case that could: another work dir on this machine with the same Assignment name and the same builds. The audit's conflict table and commands are in git at the close's parent (`.plans/Audit/01_…`). Before any design, a probe showing a shared key between two real libraries.
- **I-177** `heimdall run <config> --why` lists the parts of a matching Run's baseline (`serials.baseline_parts`' keys, each tool's parts), as auto serial's Functional §3 says; today it names only the nearest Run's differing parts.
- **I-212** `heimdall u-lib archive A/E/R`: one Run's archive, not a whole assignment's. A Run's library links reach entries other Runs share, so its archive needs those links resolved or the shared entries copied (design 18 P2, "a later plan").
- **I-213** Folders of one's own utils: a `utils/<name>/` folder found in Heimdall, Himinbjorg and the work dir, as tool folders are, listed in `utils` (design 18's Q5, "a later plan").
