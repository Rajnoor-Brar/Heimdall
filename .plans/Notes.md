# Notes

What the developer has still to read and is not a task. Rules: [work](../docs/rules/work.md) (the pipeline's stage 5). Tasks are in [Issues.md](Issues.md).

An entry leaves when the developer has read it: a decision accepted is already in `docs/stable/design/decisions/`, and one rejected becomes an issue. Every off-plan decision up to the restructure rounds was accepted on 2026-11-29.

## Facts about the developer's files (2026-11-29)

- **`~/Himinbjorg/workdirs.toml` lists two work dirs.** A third, a folder in another session's `/tmp` scratchpad, was forgotten on 2026-11-29 (`heimdall recognise --forget`, G7); the file before is `workdirs.toml.bak-20261129` beside it. Work dirs are numbered in this file's order, so the one round 03 called work dir 3 is work dir 2 now (I-180).
- **Work dir 1 has 56 uncommitted changes and an untracked assignment folder**, the developer's own work in progress; round 04's write (2026-11-29) went on top of them, each file backed up first. Its files that fail `heimdall check` are the study's own (I-181).
- **Yours to delete, when satisfied:**
  - `forge/backups/04/workdir-1.tgz` (round 04's write) and `forge/rewrites/04/` (its report, `report-round04.txt`, `verify.txt`); `forge/rewrites/03/` and `09/` keep only `rewrite.py`, for I-180;
  - `~/Himinbjorg/forge/scratch/`: `stats-profile/` (783 MB, I-168's, until it is done), a real study's tars (452 MB) and small ones (`05a/`, `05b/` and `grand-ranking/` deleted 2026-11-29 when the disk filled);
  - `~/heimdall-baselines/` (4.3 GB: `pre-adopt-*`, `pre-remake-20261110`, `pre-sync-20261111`, `pre-restructure`);
  - the canonical cards' remake left `.format1` copies in work dir 1.
- **256 library entries of work dir 1 fail `heimdall library verify`** (2026-11-10): no Run proves them, so their `identity.json` is the old form; each is linked only by points stale before the remake. A run of their Runs makes new entries, and `library prune` then removes the old ones.
- **A real study's config fails `heimdall check`** on a set naming a pdf that is no value of `pdf` (`[plot].sets[12].curves[1].pdf`, seen 2026-11-15 and again 2026-11-29). It is the study's file, so Heimdall does not change it.

## Rounds

### The reviews of rounds 01–12, 2026-11-29 (stage 4)
- **Source:** I-179, and I-138's sweeps folded in (the wrap-up's Q2, Q3). Five sessions that implemented none of the rounds, from the briefs of the [wrap-up plan](design_plans/13_wrap_up/00_Plan.md); briefs and verdicts in git at this entry's commit's parent (`.plans/design_plans/13_wrap_up/reviews/`).
- **Suites** (review A, at `8e43556`, each alone): fast 2908 passed, 11 skipped; `tests/integration -m 'not slow'` 206 passed; slow 182 passed. A user's sweep in a real study's work dir ran meanwhile (load 45–52).
- **Held:** no identity or seed moved over rounds 06–11 (193 fixture points, the seed forms too); round 11's cuts are moves (AST, and 111 drawn files byte for byte old against new); the figure classes keep every single-fault rule; every look key is drawn by both backends; a late watcher's snapshot equals an early one's; the queue keeps its order under four asks at once; the legacy gate catches a 5 % shift.
- **Verdicts, all not sound:** A (03, 05, 10) four medium, five low; B (06, 07) two medium, one low; C (08, 09) one medium, four low; D (11, 04) one medium, five low; E (01, 02, 12) one high, one medium, four low. Filed as I-186–I-200 and lines in I-25, I-148, I-166, I-183. The high one: a `--priority` ask overwrote a pending cancel, and the cancelled job ran (I-186).
- **Settled at the close:** I-25's `[file].master` is live (the text was wrong); V436 rewritten to the code, on the developer's word (Q18); compares once a job, `cluster --plan` writes nothing, an old `tag` file refused (Q17, Q19, Q20).

### Round 12, resolve, 2026-11-29 (not reviewed)
- **Source and plan:** the restructure rounds' leftovers (`Implementation_Issues.md`, `_Notes.md`, `_Summary.md`), planned and built in one session (`.plans/implementation/12_resolve/`, gate G1–G19, G4: straight on); the folder is deleted at its close and is in git before it.
- **Built** (local, not pushed): H2 `--plan` writes nothing (V434); F5 no table of moved commands; H3 two messages said without v2; H4 `tests/reference/v2_configs` removed (the developer's word); C1 a points-only run writes its snapshot (V435); I-165 points sharing a library entry run it once (V436); I-157 broken points leave the marginals (V437); I-158 reversed thresholds refused (V438); C2 `library adopt`, `verify`, `clean` count on a terminal line; C3 rates per s, min, h; C4 `heimdall build` says what it makes first (from `make counts`); I-171 a list of pages orders curves by value (V439); I-134 run's help says what a sweep is; I-123 the CI workflow and its Dockerfile retired (V440); I-163 the binaries touched, sha256 unchanged, `make -n all` has nothing to do; H1 round 04's work-dir write; F1, G19 cleanups.
- **Crystallised** (`55f0528`): all 18 live docs merged, their decisions moved, `CRYSTAL.toml` at `14e1f2c`. Off-plan in it: the run decisions split by subject (`decisions/watching.md` new), the stages a page of their own (`internals/stages.md`, out of run-flow, over the 12 kB cap).
- **The developer's asks mid-round** (`8b62d85`, `62652fd`, `05286f0`): the live view's heading is `point N/T · time · name`; a tool's row is its name box, ETA, phase, bar, count, then rate; the time so far and each ETA share one right-aligned column, the hours only once there are some. The `run started` event's `name_width`, read by nothing after it, went.
- **Found and fixed:** C4 had put a tool's name in the core (`test_the_core_names_no_tool`), fixed by `make counts`; V436 left `test_parallel`'s fakes `SimpleNamespace`s without `twins`, made `PointPlan`s; V439 changed a plan test's curve order, its expectation moved with it; code-health's live doc claimed every moved name re-pointed in the stable pages, and many `cli.*` and `plot.*` names were not (all re-pointed in the crystal); two docstrings named `root_style` and `--set`.
- **I-79, decided after the round** (2026-11-29): the conda base's stack makes another sample from byte 323, so no last-digit tolerance holds; by its pulls and σ it is the same physics (MSTW χ²/ndf 0.93 over 331 bins, NNLO 0.97 over 349, none past 3; σ 1.1 and 0.1 combined errors apart). On the developer's word the byte-for-byte gate became a statistical one against the same reference (`test_the_legacy_reference_is_reproduced_within_its_errors`): the same objects and bins, χ²/ndf ≤ 1.3, no pull past 4, mean pull under 0.5, σ within 3 combined errors, the written counts exact. Both points pass. On today's MSTW sample it fails a uniform 5 % shift (χ²/ndf 1.63, a bin at 5.4, mean −0.50) and passes 3 %; σ alone fails from about 3.5 %. Which package moved the sample was not looked for.
- **Suites, at `05286f0`:** fast (`tests/runner -m 'not slow'`, I-178's test deselected) 2908 passed, 11 skipped; slow (`-m slow`) 180 passed, 2 xfailed (I-79's two), 31 min; `tests/integration -m 'not slow'` 206 passed.

### The restructure rounds, 2026-11-23 to 29: 01–11 (not reviewed)
- **Source and plan:** `.plans/Prompt.md`, audited as `.plans/audits/restructure/`; the index and eleven rounds in `.plans/implementation/`, gated by the developer (Q, G, N in the index). All of it is in git at `b0459bc`; the consolidated issues, notes and summary at `176de36`. Round 08 was built between round 01's P2 and P3.
- **Built** (local, not pushed), each round's live doc in its commits:
  - **01** queue and jobs: `jobqueue.py`; `--queued-to` last in its queue, `--priority`, `prioritise`; `stop`, `cancel`, `forget`; `runs`' actions as flags (`job-queue`);
  - **02** live view: fitted to the terminal, statistics and pre/post counts, a late watcher's snapshot, one `run.jsonl` a run (`live-view`);
  - **03** scorched earth: v2 removed, `run` → `configuration`, no rename tables or probes, `migrate` and `records` gone (`scorched-earth`);
  - **04** stages: the stage contract, one `stages` key and `--stages`, `plot` on a Run, compare figures as their own stage (`stages`);
  - **05** CLI shape: one `--set`, `--plan`/`--yes` everywhere, `--keep`, `--plain`/`--json`; AE and AER; `doctor` and `make` gone (`cli-shape`);
  - **06** v3 as the one form and the model (`v3-model`); **07** one schema walk, figure classes as data (`schema-walk`);
  - **08** mpl drawn from the page document and `base.toml`, every key in both backends, one colour grammar, palettes as data (`mpl-backend`, `plot-style-keys`);
  - **09** `[plot]` as one tree by object (`plot-tree`); **10** `tag` → `mark` (`vocabulary`); **11** every runner file one job, `identity.py` apart (`code-health`).
- **Work-dir rewrites:** round 03 wrote 3 work dirs; round 09 wrote 426 files; round 04's write (148 files in work dir 1, all `plot = […]` → `draw = […]`) was held and made on 2026-11-29 by round 12, `--verify` reading each file back as expected (`forge/rewrites/04/verify.txt`).
- **Suites, by the implementing sessions:** at round 11's end fast 3128 passed, 11 skipped; slow 180 passed, 2 xfailed. The golden identity file and the library key were green at every commit of rounds 06 to 11.
- **The review:** none. Closed on the developer's word (2026-11-29) before stage 4: I-179. Off-plan decisions accepted by the developer the same day; each is in its live doc (V385–V433).

### The Prompt audit's rounds, 2026-11-14 to 15: 01–09, 11a, 11b, 12 (not reviewed)
- **Source and plan:** `.plans/Prompt.md`, audited 2026-11-13 (`.plans/Audit/`), the design plans of 2026-11-14 (`.plans/design_plans/`), approved with the rounds' gate on 2026-11-14. The rounds, their ledgers, logs, `Profile.md` and `Measure.md` are in git at the close's parent (`.plans/implementation/`). Round 10 (no daemon) was shelved by the developer after its measurements: I-167.
- **Built** (`9bc9b5d..d8fa7c4`, local, not pushed), each round's live doc in its commits:
  - **01** run references: one resolver for `N`, `pid:N`, `id:<tail>`; `watch` and `stop` take one; `[heimdall.run] queued-to` ([run-references](../docs/stable/internals/runs-listing.md));
  - **02** scoring: Target Zero, a lower metric's floor, one glyph owner, `trim_min`, key metrics under each marginal;
  - **03a, 03b** the plot command: `--no-stats`, one drawing of a Run at a time (a lock), `[plot] make_report`, a stage's steps as events, `heimdall plot` as a job with the stages `plotting` and `reporting` ([plot-command](../docs/stable/internals/plot-stage.md));
  - **04** statistics: the profile (I-168), and a set whose inputs are unchanged keeps its statistics, `--restat` ([stats-kept](../docs/stable/guide/plots-statistics.md));
  - **05a, 05b** documents: the summary set by LaTeX, five densities, `paper.py` deleted; the wording, display maths, fourteen report defects fixed, a page Paint failed on drawn by mpl ([documents](../docs/stable/guide/plots-summary.md));
  - **06** derived axes, `where`, a list of `pages`, short figures inline ([derived-axes](../docs/stable/guide/plots-sets.md));
  - **07** `band_alpha`, `fill_alpha`, fills, `fill_between`, seven title slots, `title` migrated; Paint rebuilt ([titles-fills](../docs/stable/guide/plots-style.md));
  - **08** presets (`heimdall:default`, `presets = false` measuring nothing), an errand's name from its configurations ([presets](../docs/stable/guide/errand-file.md#presets));
  - **09** `library = true` the default, a Run's own folders kept ([library-default](../docs/stable/guide/outputs.md));
  - **11a, 11b, 12** a Run matched by its baseline, `serial = { auto_mode }`, the question, `records upgrade`; configuration in the command typed, execution in the worker ([auto-serial](../docs/stable/internals/run-flow.md), [serial-question](../docs/stable/guide/paths.md), [phases](../docs/stable/internals/run-flow.md)).
- **Suites at `d8fa7c4`, by the implementing session:** fast 2563 passed, 11 skipped, 2 failed (I-152's two); slow 61 passed, 2 xfailed; `tests/integration -m 'not slow'` 154 passed (I-164).
- **The review:** none. Closed on the developer's order (2026-11-15) before stage 4. Not proven by any test: a plot job's real detach and stop on a terminal; the question under a real terminal (no pty test); `heimdall cluster` on a real Slurm (I-87). Left open: I-161–I-177.
- **Crystallised** (2026-11-16): the 16 live docs of these rounds, the Grand Ranking's and the canonical cards' (V263–V384), into the stable pages; new pages `ranking`, `plots-summary`, `runs-listing`, `decisions-statistics`. I-152's two docs reds are green.

### Grand Ranking, 2026-11-10 to 11: gates, curated metrics, matched marginals, the record (I-151)
- **Source and plan:** I-151, the design plan `grand-ranking` (an audit of four real Runs, B1–B4), approved 2026-11-10; the implementation round's second gate at its milestone, 2026-11-11 (the veto optional; phase 7 into scratch; the close after a review). The plans, logs, ledger and probes are in git at the close's parent (`.plans/plans/grand-ranking/`, `.plans/implementation/`).
- **Built** (`4d225a3..` the close, local, not pushed):
  - the renames (`[score]` → `[ranking]`, `heimdall rank`, loss, category, metric ids, polarity), refused in a user's file, read in a record, rewritten by `migrate`;
  - opt-in integrity gates, and the integrity metrics scored by default;
  - compressed costs, eleven curated defaults, figure weights in the loss;
  - matched, trimmed marginals with a paired test;
  - the method record, rendered as "Made by" under every table, at the summary's front, in the report and in `rank` (`--method`, `--json`);
  - a test that no setting moves a number the record does not name;
  - the live docs `live-grand-ranking` (V276–V286) and `live-grand-ranking-choices` (V287–V298).
- **Benchmarks** (phase 7, read from the work dir, written to `~/Himinbjorg/forge/scratch/grand-ranking/`, the work dir's Runs unchanged):
  - **Defaults:** every pathological point ranks last by its loss, with none vetoed.
  - **Gates on:** 12, 6, 1 and 0 vetoed.
  - **Shares:** the largest category share is 31–42 %.
  - **Agreement:** B4 against 05's "today" has Spearman 0.961, and the engine matches the hand computation to 2e-15.
  - **Against each Run's old summary:** Spearman 0.894 (B1), 0.685 (B2), 0.853 (B3), 0.628 (B4). B4's old table had no measured bins.
  - **One item fails under the defaults:** B1's dr32 is not distinguishable (I-157).
- **Suites at the review** (`173ba4e`): fast 2315 passed, 11 skipped; full 2496 passed, 11 skipped, 2 xfailed, in 47 min. Each run's only failures were the two stable-docs reds (I-152). The developer's Sherpa jobs kept the load at 32–34 throughout. After the fixes: fast 2320 passed; `test_plot_stage` 53, `test_report_draw` 2.
- **The review** (stage 4, by an agent that did not implement, on the developer's choice): five proven defects, each fixed with a test that fails on the old code:
  - `rank --json` crashed on any NaN (high);
  - `rank` crashed on an ASCII terminal; its test faked the stream (medium);
  - the record said "no gate is applied" above `veto_loss`'s vetoes (low);
  - `migrate` missed three forms of `[score]` its refusal sends to it (low);
  - a test cited a plan id (low).

  One more item is for a decision (I-158). **Verdict:** sound after the fixes.

### Canonical cards, 2026-11-10: final configs and the identity that hashes them (I-149)
- **Source and plan:** I-149, planned as `canonical-cards` and gated on 2026-11-09; the plan, its logs and the one-off are in git at `7c1a205` (`.plans/plans/canonical-cards/`).
- **Built** (`d765cd5..ec53974`, local, not pushed): `runner/cards.py` (a card as entries, merged by priority and written in its folder's order); pythia, herwig and delphes read a final config, with a key twice in a free card refused; the rendered tools' final configs; the identity hashing each final config (no `base_sha256`, the library key the identity, record format 2, the prepare key); Pythia's argv `{card}`; work dir 1 remade by the one-off. Decisions V268–V275, in [the docs](../docs/stable/internals/identity.md).
- **Suite at `ec53974`:** 2363 passed, 11 skipped, 2 xfailed, 0 failed (18 min).
- **The review:** not by another session. On the developer's order ("Just quick recheck and close it"), the implementing session rechecked: the code against the live doc (`argv` `{card}`, `FORMAT = 2`, `LAYOUT = 1`, no `{cards}` left), and work dir 1 against its snapshot (the drawable members the same before, after and now; `verify` the 256 unproven entries alone; the 24 set-aside folders there). Closed with that.

### Round 1, 2026-11-09: clean-up and core
- **Source and plan:** the code audit of 2026-11-08 and the plans of 2026-11-07, gated by the developer on 2026-11-09. The plan, its ledger and its logs are in git at `f8ee7eb` (`.plans/implementation/`). The sources are at `7bed373`.
- **Built** (`7bed373..f8ee7eb`, local, not pushed):
  - run state as a value (`runs.RunState`, `runs.STATES`), with registry entries parsed once (`runs.RunEntry`) and `runs.VERSION = 2`, where a newer entry is never acted on;
  - one point-state function, and the dead code taken out;
  - `log` and `show` sharing their options;
  - a pid's start time from `ps` where `/proc` is missing;
  - the points library as one module (`runner/library.py`);
  - `heimdall runs --resume-queue`;
  - TAB completion (`complete.py`, `env/complete.bash`);
  - the known reds named (strict xfails, a skip) and the `test_detach` flake fixed at its cause (an inherited ignored SIGHUP);
  - a crystallise of 25 live docs (V235–V262).
- **The review** (stage 4, 2026-11-09, by another session):
  - **Diffs read:** every code commit's, the riskiest first: run state, entries, requeue, completion, library.
  - **Suites, at `f8ee7eb`:** the fast suite gave 2131 passed, 11 skipped, 0 failed. The full suite gave 2311 passed, 11 skipped, 2 xfailed (I-79's two) and 1 failed, in 17 min, with a study's run and a watch on the machine too. The one failure was `docs/MAP.md`, left stale by the close's own edit of `work.md` and regenerated; `test_docs` then gave 551 passed.
  - **Proven defects:**
    - TAB completion goes silent after a word holding `=` or `:` (I-132);
    - `ISSUES.md` cited the wrong issues: I-97 named I-129 for set-merge's band, I-21 and I-75 were blocked on the done I-10 and I-11, and the order line listed the closed I-72 and I-73 (fixed in the close).
  - **Not proven:**
    - the requeue's real relaunch, since its test fakes `runs.relaunch`, and a sweep member's argv (`--sweep-member KEY --queued-to ID --detach`) never runs (added to I-07);
    - the crystallise's step 4 for pages the round did not touch (I-138).
  - **Nits:** in I-139.
  - **Verdict:** sound. The turn rule's behaviour is unchanged, which the patched-text test proves. The entry round trip is exact, and every reader of the registry reads `RunEntry` (`cluster.py` too). The library has no import cycle.
