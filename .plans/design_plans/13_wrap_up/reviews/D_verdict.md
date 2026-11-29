# Review D: verdict (rounds 11, 04)

Stage 4, by a session that implemented neither round. Reviewed at `8a58c63`, 2026-11-29. No code has changed since review A's `8e43556` (`git diff --stat 8e43556 HEAD -- framework src tests gjallarhorn.sh Makefile` is empty). Brief: [D_structure.md](D_structure.md).

**Verdict: not sound.** One defect is proven at medium grade and five at low. None loses data. The four claims hold where they were probed:
- round 11's cuts moved code and changed no behaviour;
- the style caches see an edit within one process;
- `identity.py` is `record.py`'s identity code, body for body;
- each stage runs only when listed, and `runs --again` keeps `--stages`.

The broken part is the stage contract: `[errand] stages = ["plot"]` and `--stages plot` do not mean the same (D1).

## The commit map

| Round | Commits |
|---|---|
| 04 stages | `833e99a` P1 · `2e50f7a` P2.1 · `56c7934` P2.2 · `6d05b16` P3.1 · `299ca09` P3.2 · `680cd48` P3.3 · `74ad20e` P4 · `6bfe480` P5.1 · `de13e31` P5.2 · `522c350` P6.2 · `9eceadf`, `83089f9` the close |
| 11 code health | `5ea967d` P1.2 · `4cbbf52` P2.1 · `471c902` P2.2 · `4002087`, `c5d40e5` P2.3 · `4d72a52` P2.4 · `db5f3fc` P2.5 · `b715213`, `c725911`, `0d1d5f3`, `d85f604`, `c8d51f9`, `fe47f27`, `43e8634`, `9f98c16`, `3d219db` P2.6 · `79feede` P3.1 · `3a7e66b`, `642d2f7`, `6cc8b8a` P4.1 · `e8d4f6b` P4.2 · `a88af08` (Issues only) |

Every round 04 commit is tagged. Round 11's are untagged; each is mapped by its phase log (`b0459bc:.plans/implementation/11_code_health/P*_*.md`), and `git log 65c84b8..b0459bc` holds no other code commit.

How each was read:
- **by an AST diff,** every round 11 cut: `forge`-free, in the scratchpad, `movediff.py`. It compares each top-level `def`, `class` and assignment of the commit's changed files before and after. Module-qualified names (`report_plan.x` → `x`), import aliases and import statements are normalised away;
- **in full:** the old `config.parse` against its seven readers (`471c902`), `stages.py`, `jobqueue.wait_turn`, `library.key` and `library.link`, `plot_style`'s cache;
- **by behaviour:** `c5d40e5` and `4d72a52` (named stages, not moves), and every round 04 commit, through the claims below.

## The suites

Review A's counts at `8e43556`, which this `HEAD` shares:
- `tests/runner -m 'not slow'`: 2908 passed, 11 skipped;
- `tests/integration -m 'not slow'`: 206 passed;
- `-m slow`: 182 passed.

Run here, alone, under `taskset -c 0-5 nice -n 10`, with the stack loaded:

| Tests | Result | Time |
|---|---|---|
| `test_imports.py test_sizes.py test_identity_golden.py test_library_key.py` | 19 passed | 14 s |
| `tests/runner -m 'not slow' --durations=25`, at `HEAD` | 2908 passed, 11 skipped (A's count) | 2 m 40 s |

The mutation runs (below) ran pytest on a scratch copy (`git archive HEAD`), one session at a time.

**What else ran:**
- From 19:27, a user's sweep in a real study's work dir: about 24 Rivet processes, load 26–49 on 24 cores. `heimdall runs` in the scratch registry lists it, through its socket, as review A found.
- At 19:24 another session committed `8a58c63`, which changes `.plans/Notes.md` only.
- No other pytest ran.

Probes ran in `~/Himinbjorg/forge/scratch/reviewD/`:
- `a/` and `b/`: two copies of review A's built fixture, each `env.sh` pointed at its copy;
- `old_tree/` (`git archive 65c84b8`, round 10's close) and `new_tree/` (`git archive e8d4f6b`, round 11's last);
- `mut/` (`git archive HEAD`), for the mutations;
- `run.sh a|b ARGS`, heimdall from one tree on one copy.

## Claim 1: a cut moved code and changed no behaviour · holds

- **The AST diff.** For the nine cut commits (`4cbbf52`, `471c902`, `4002087`, `db5f3fc`, `b715213`, `0d1d5f3`, `d85f604`, `fe47f27`, `9f98c16`), every moved body is equal but for these:
  - `RANKS` gaining the new modules;
  - `_is_plot_file` → `overlay.is_plot_file`, as planned;
  - docstrings that name a moved function's new module (`d85f604`, `fe47f27`);
  - `config.parse`'s split (`471c902`), as planned.
- **`43e8634`, the planned change:** `parser()` no longer binds a handler, and `_main` calls `HANDLERS[args.command]`. Before it, `parser()` bound `HANDLERS[name]` for every `commands.choices` key. So `args.command` reaches the same function for every command, and nothing else set a handler (`git show 43e8634^:framework/runner/cli.py | grep set_defaults`: that one loop).
- **`config.parse`'s split, read by hand:** `_walked`, `_errand_table`, `_quantities`/`_quantity`, `_tools`, `_configuration` (with `_Layered` for the old closures `inherited` and `merged`, sharing one `origins`), `_axes`, `_check_runs`, `_checked_rules` and `_check_named`.
  - Each is the old body's lines in the old order.
  - Each check raises at the same point as before.
- **The drawings, old against new.** `heimdall plot` on `Demo/plotjob/one`, `Demo/plotstage_root/Second` and `Demo/reportdraw/one`, by `old_tree` on `a/` and `new_tree` on `b/`:
  - all 106 page documents under `cache/` are equal once the scratch path is normalised;
  - all 111 drawn files under `results/` are byte for byte equal;
  - the files that differ are the ROOT files (their timestamps) and each `.drawing.lock` (its pid).

  This covers `c5d40e5`'s `_pages` stages.
- **25 read commands, old against new:** `status`, `ls`, `runs`, `library list`, `tools`, `show`, `log`, `run --plan` of four configs, `plot --plan` of four Runs, `report --plan`, `stats --plan`, `rank`, `diff`, `clean --plan` and three `--help`s. Each output is equal, but `run Demo/herwig --plan`'s identity.
  - That identity differs by its argv's absolute cache path (`…/reviewD/a/cache/…` against `…/b/cache/…`).
  - This is the known Herwig dependence on where the cache is (`identity.md:67`, I-135). With the path normalised, the parts are equal.
- **Unproven:** `4d72a52`'s `load_across` stages. No fixture Run has an across document, so they rest on the round's seam test (`test_an_across_documents_members_and_quantities_are_as_they_were`), which passes in the suite.

## Claim 2: the caches are invalidated within one process · holds

One process, a shadow `HEIMDALL_MACHINE` with a `style.toml`, `plot_style.house_style()` read after each step:
- written `width = 2`, then `3` within one mtime tick: reads `3`;
- then a refused key: refused;
- then `4`: reads `4`, so the refusal was not kept;
- then the first text again: reads `2`;
- a caller's change to its copy: not seen by the next read;
- the file removed: `{}`.

`base_style()` after a caller's change to its copy: unchanged (`0.8`).

`cli_parse._options()` is cached for the process. The parser it reads takes no input but code: no environment, no work dir and no file read in `cli_parse.py`.

**Unproven, by design:** a house layer's check is cached by its own text. So a `base.toml` changed within one process does not re-check it. The round says so (`P3_caches.md`'s log), and no command changes `base.toml`.

## Claim 3: `identity.py` hashes what `record.py` hashed · holds

- `db5f3fc`'s AST diff: `identity`, `identity_parts`, `seed_rule`, `manual_seed_of`, `seed_of` and `seed_basis` are body for body `record.py`'s. Since then, `identity.py`'s one change is its import (`tools` → `tools_point`, `b715213`), and `DEFAULT_SEED_RANGE` is the same object.
- Old against new, `run --plan` of `Demo/jets`, `Demo/validation` and `Demo/seed_sweep`: every identity and seed is equal.
- **What the golden file does not cover:**
  - it pins `identity_parts`, not the hash of the parts (`identity()`'s `json.dumps(…, sort_keys=True, default=str)` and sha256);
  - nor `seed_basis`, `seed_of` or a manual seed's checks.

  No test pins an identity's hex or a seed's value (`grep` over `tests/` for a seed or a 12-hex literal beside `seed_of` or `seed_basis`: none). A change to `seed_of`'s formula, or to the dump's arguments, would pass every test. The AST equality above is what proves this round kept them.

## Claim 4: the stage contract · holds in part

On `b/`'s `Demo/jets` (`-D errand.events=200 -D errand.threads=1`):
- **Each stage runs only when listed:** `--stages` with `points`, `combine`, `plot`, `stats`, `report`, `points,stats`, `plot,report` and `pre,post`.
  - Each said and wrote only its stages.
  - `plot` wrote nothing under `statistics/`, and `stats --restat` wrote 62 files there and only `plots/index.html` beside them (on `Demo/cmp/01_pdf`).
  - `pre` and `post` alone are refused: the configuration has no pre or post tools.
- **`runs --again` keeps the recorded stages:** a detached `--stages points,stats --rerun` run, stopped, then `runs --again` it. The new entry's argv holds `--stages points,stats`, with `--rerun` become `--rerun-since <t>`.
- **`[errand] stages` and `--stages` agree:**
  - for `points,stats`, `pre,post`, `combine` and `report`, the outputs are the same (the report's second run reads its cache);
  - **for `plot` they do not (D1).**

## Proven defects

### D1 · medium · `[errand] stages = ["plot"]` is a job; `--stages plot` is a look

- **Where:**
  - `session_plan.looks` (`framework/runner/session_plan.py:130-132`) and `session.run_command` (`framework/runner/session.py:93`) call `stages_of(request)` without the configuration;
  - so only `--stages` is read there, never `[errand] stages`;
  - `run_one` (`session.py:343-346`) does read the configuration's `stages`.

  The schema says the two are one choice: "`heimdall run --stages` replaces it for one job" (`framework/schema/run.toml:167`).
- **Proof:** on `b/`, `Demo/jets` with every point complete:
  - `run Demo/jets --stages plot`: draws, prints no `configuring` line, and leaves `records/Demo/jets/01_pdf/config/` as it was (sha256 of every file, before and after);
  - `run Demo/jets -D 'errand.stages=["plot"]'`: prints `configuring Demo/jets · pdf: 4 point(s) … 0.4 s` and `configured: Demo/jets/01_pdf (0 to run, 4 complete) · [2] <id>`, registers a job, draws, and rewrites `config/snapshot.toml`. With `-D 'cfgs.pdf.description="changed"'`, its sha256 moved from `3d9978cf…` to `e4e4408b…`;
  - in the code, `looks()` decides `--detach` and `--queued-to` (`session.py:59-66`). Both are refused with `--stages plot` ("run nothing"), and taken with the key.
- **Grade:** medium. A drawing-only request written in the file rewrites the Run's snapshot, and the round's one-key contract is broken. No point reruns.
- **Overlaps:** none. Its cause is the "look" decided in three places (the sweeps).

### D2 · low · A run's plot stage tells the user to type `--across`, which round 04 removed

- **Where:** `stages.run_plot` (`framework/runner/stages.py:166-169`).
- **Proof:**
  - with `[plot.across.by_mark]` added to `b/`'s `Demo/jets` (restored after), `run Demo/jets` printed `plot: wrote …/results/Demo/jets/plot.toml: heimdall plot Demo/jets --across draws this Run with the others of jets`;
  - `heimdall plot Demo/jets --across`: `heimdall plot: error: unrecognized arguments: --across`;
  - the target is `Demo/jets/across` (`cli_parse.py:33`, `74ad20e`). `git log -L` shows the line unchanged since `833e99a`.

  No test reads the line (`grep -rn "draws this Run with the others" tests`: none).
- **Overlaps:** none.

### D3 · low · A queued sweep draws a compare figure once per member, and the docs disagree on which is meant

- **Where:**
  - `session._runs` passes `compares=False` and draws once after the loop (`session.py:211`, `:223-224`), but only for an in-process sweep;
  - a queued sweep (`--detach`, or `queue_sweep(attach=True)` at a terminal) runs each member as its own worker with `sweep_member`, so `compares` keeps its default (`stages.py:52`);
  - each member's plot stage then calls `draw_compares([found])` (`:163-164`), which draws whenever all the figure's configurations are complete (`plot.py:309-335`).
- **Proof:** a scratch copy of `jets.toml` as `Demo/cmp`, with `sweep_runs = ["pdf", "pdfb"]` and one compare figure `both` over them:
  - the first `--detach`: member 1's log says `plot: compare both waits for pdfb: no complete point yet` and member 2's `plot: compare both, 2 configurations`. That is once;
  - `--detach` again, every point complete: both members' logs say `plot: compare both, 2 configurations`. That is twice in one sweep;
  - the same sweep in-process (no terminal, no `--detach`) drew it once.
- **The contradiction:**
  - round 04's live doc said "drawn once a job … by a sweep of runs after its last configuration" (`git show 55f0528^:docs/live/stages.md:15`);
  - the stable page it crystallised into says "drawn by each of its configurations' stages once all have complete points" (`docs/stable/internals/plot-stage.md:50`).

  The queued path does what the stable page says, and the in-process path does what the live doc said.
- **The test:** round 04's test calls `stages.draw_compares` with three documents (`tests/runner/test_plot.py:1228-1251`). It proves the in-process helper, not the queued sweep.
- **Overlaps:** I-46 (closed by round 04). The developer chooses which text is right.

### D4 · low · A run's verdict names stages that did not run

- **Where:** `run_stages`' last verdict joins the stages *named*, not those that ran: `", ".join(s for s in STAGES if s in names and s in ADAPTERS) + " done"` (`stages.py:218`). `_applies` (`:192-193`) skipped `combine`, and `run_pre` and `run_post` return "done" with no tools.
- **Proof:** on `Demo/jets`, which has no pre, post or combine:
  - `--stages pre` and `--stages post` are each refused ("configuration 'pdf' has no pre tools", `session_plan.py:120-123`);
  - `--stages pre,post` ends `pre, post done`;
  - `--stages combine` ends `combine done`.
- **Overlaps:** none.

### D5 · low · Two of `wait_turn`'s exits are untested; breaking either hangs a queued run, and every test passes

- **Where:** `jobqueue.wait_turn` (`framework/runner/jobqueue.py:172-174`, "`<to>`'s entry is gone: its turn"; `:185-187`, "left the queue and was its head: its turn").
- **Proof:** on the scratch copy `mut/`, each `break` was made `continue` (a loop with no sleep that never ends), both at once:
  - `tests/runner -m 'not slow'` gave 2898 passed, 16 skipped (`test_image.py` set aside: it needs a git checkout, which the copy is not);
  - a sanity mutant (`raise` at the top of `wait_turn`) failed at once.

  Of the five other mutants, each was caught by `test_queue.py`, `test_runs.py`, `test_live.py` and `test_flags.py`: a resume not followed, a hold ignored, a paused and forgotten predecessor not held, a cancel ignored, `behind` ignored.
- **`library.key` and `library.link`:** all five mutants were caught by `test_library.py` and its neighbours: the key dropping `events`, the key dropping `seeds`, `link` never saying it changed, `link` making only the records' link, `link` making no entry folder.
- **Overlaps:** none.

### D6 · low · Round 04's compare test fakes three models with `SimpleNamespace`

- **Where:** `tests/runner/test_plot.py:1234-1249` (`de13e31`). `errand`, `figure` and each `configuration` are `SimpleNamespace`s, against the invariant "a fake in a test has the real type".
- **Proof:** `git show de13e31 -- tests | grep '^+.*SimpleNamespace('`: three, the only new fakes in either round's tests. The `SimpleNamespace` lines of `4002087` and `0d1d5f3` are moved, not new.
- **Overlaps:** none.

## The sweeps (I-138), over the files the rounds touched

- **The import graph** (an `ast` walk of `framework/runner/*.py`, the deferred imports inside functions included, against `RANKS`):
  - no upward import, no cycle and no unranked module;
  - `test_imports.py` agrees (it passed).
- **Cohesion:**
  - `tools.py` (442 lines) is one job: `plan_point` and the helpers it alone calls.
  - `plot.py` (600 lines) holds `metric_label` and `metric_pages` beside painting and drawing, and its docstring opens "The plot stage". The metric pages are the statistics' figures (round 04: "the metric figures are statistics' outputs"), so they are `measure`'s job by the round's own map. Low; no behaviour hangs on it.
- **Loosened asserts:** none in the cuts.
  - Every changed assert in the cuts' tests is `43e8634`'s, and stricter: the parser binds no handler, and every command has one.
  - `3a7e66b` replaced `measure.own_stats(doc) == {}` with `set(doc.stats) <= plot._preset_given(doc, "stats")`. That is equivalent: `own_stats` was the keys not in that set (`git show 3a7e66b^:framework/runner/measure.py:20-23`).
- **Dead:**
  - `complete.CD_DIRS` (`complete.py:77`): read nowhere since it was written (`31e2f2e`);
  - `config_check.CLUSTER_JOB_KEYS` (`config_check.py:67`): read nowhere since round 07's walk (`3622b25`), and moved here by `471c902`;
  - read by tests only: `knowledge.PAGE_CAP`, `ROW_CAP` and `CONTEXT_CAP`, `plotdoc.KNOWN`, `report_sources.HEADLINE`, and `tools.ENV` (I-29).

  `stages.run_*` are reached by name (`ADAPTERS`), as round 11's P4.1 kept them.
- **Duplicated:** whether a run only looks is decided three times:
  - `session_plan.looks` (`:132`);
  - `session.run_command` (`:93`);
  - `run_one` (`:345`).

  The first two read `--stages` alone, and the third the configuration too: that is D1's cause.
- **Design:**
  - `measure.py:83` writes a set's stamp with `write_text`, not `write_atomic`. A torn stamp only mismatches, and the set is measured again: harmless.
  - `plotdoc.write_across`'s direct write is review A's finding.
- **`--durations=25`** on the fast suite (2 m 40 s; the load fell from 23 to 9 as it ran):
  - the slowest two are `test_summary_layout.py`'s page tests, 9.1 s and 7.8 s: they typeset a summary;
  - then `test_runs.py::test_the_recorder_writes_at_most_every_few_seconds` (4.0 s, real waiting), `test_complete.py`'s completion as a program (3.9 s), and `test_attempts.py`'s stalled tool (3.4 s);
  - every other test is under 3.4 s, the 25th 1.2 s. No test of the cuts or of the stage contract is among them but `test_queue.py`'s two never-beginning workers (1.4 s each).

## What stays unproven

- `load_across`'s named stages, by behaviour: no fixture Run has an across document, so only the round's own seam test covers them (claim 1).
- An identity's hash and a seed's formula, by any test (claim 3). This review proved them unchanged by AST, not by a test.
- A `base.toml` edited within one process (claim 2), by design.
- The work-dir rewrite of round 04's P6, whose write waited for the developer: no real work dir is read.
- The queued sweep's compare drawing under `heimdall cluster`: no Slurm here.

## The verdict

**Not sound**, on these defects:

| Id | Grade | Defect | Overlaps |
|---|---|---|---|
| D1 | medium | `[errand] stages = ["plot"]` configures, registers a job and rewrites `config/snapshot.toml`, where `--stages plot` writes nothing; `--detach` and `--queued-to` are refused with the flag and taken with the key | none |
| D2 | low | the plot stage's across line tells the user to type `heimdall plot <A>/<E> --across`, which is refused | none |
| D3 | low | a queued sweep draws a compare figure once per member once all are complete; the live doc said once a job, and the stable page says each member | I-46 |
| D4 | low | a verdict names stages that did not run (`combine done`, `pre, post done`) where each alone is refused | none |
| D5 | low | `wait_turn`'s "entry gone" and "head left" exits are untested: either broken hangs a queued run, and the fast suite passes | none |
| D6 | low | round 04's compare test fakes the errand, figure and configurations with `SimpleNamespace` | the fakes invariant |

The sweeps add two dead constants (`complete.CD_DIRS`, `config_check.CLUSTER_JOB_KEYS`), the look decided in three places, and `plot.py`'s metric pages belonging to the stats stage.
