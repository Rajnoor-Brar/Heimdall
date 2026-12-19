# Round 61 · The overhaul's ground (design 31, round 1 of 5)

Stage 3, from [design 31](../../design_plans/31_overhaul/00_Plan.md), approved 2026-12-19 (both gates "all as recommended"; "Write implementation plan"). This round builds what every later round stands on, beside today's code and touching none of it but `recipes/`. It builds: the worktree, its Python packages, the new tree's skeleton, the golden planning modules copied into their new places, the task graph, `work.db` and the initiator's first six steps, and the logstreams. Then `recipes/` is reorganised. No process of the new staff runs yet: that is round 62.

**Status: gate answered 2026-12-19 (§ The answers). Nothing built.** It runs on the developer's order, once round 59's review is done.

The phase files hold each step: [P0 environment](P0_environment.md), [P1 primitives](P1_primitives.md), [P2 errand, tools, graph](P2_errand_tools.md), [P3 work.db and the initiator](P3_workdb.md), [P4 logstreams](P4_logstreams.md), [P11 recipes](P11_recipes.md). Steps keep design 07's ids where they are the same step. A step re-cut here has a new id, and this round's files hold it, not 07.

## The gate

**Binding, from design 31:** D1–D6 (every G and Q as recommended), and the invariants. No identity or seed changes. Nothing is rebuilt. No work dir is written. Nothing is pushed. `tests/reference/` stays untouched. The machine goes light, and runs at most 5k events.

**RQ1 · The overhaul's Python packages, until the merge (answered: a).** The new code needs msgspec, pyzmq, apsw, fastavro, zstandard, uvloop and pyarrow. Its tests also need import-linter, pytest-asyncio, hypothesis and pytest-textual-snapshot.
- **(a) Recommended:** a venv of their own, `~/Himinbjorg/venv3`, made on the base's Python with `--system-site-packages`, as `env/devtools.sh` makes the dev tools' venv (`recipes/devtools.txt:1-2`). It installs wheels from PyPI (pypi.org, files.pythonhosted.org). That is about 70 MB in all, of which pyarrow's wheel is about 40 MB. Each wheel's exact size is read from PyPI's JSON before any is fetched, and the step stops if the sum passes 150 MB. The live base (`~/Himinbjorg/base/`, read by every checkout) is not touched until round 65. There, at the merge, the packages go into `recipes/settings.toml` after design 07's dry solve proves they move nothing. So no checkout but the worktree sees a change for the whole build.
- **(b)** The design's milestone M0 now: a dry solve, then install into the live base, then commit the list on `main`.

A "yes" accepts (a). The steps below are written for (a). Under (b), P0b is replaced by design 07's P0b, M0 and P0c.

**Every other question of rounds 61–65 that can be asked now (asked and answered 2026-12-19, § The answers).** A "yes" accepted each (a). Each is settled here, so no round asks it again at its pickup. A question that only a later round's findings can word comes back at that round, with its evidence.

*How the rounds run:*
- **RQ2 · Order.** The index's rounds 14–20 (the wrap-up's, never written) come before 61 by number. The developer's rule is the index's order, with the wrap-up's rounds "not interleaved with others without the developer's word". Many of their issues are in runner code the overhaul rewrites.
  - (a) The overhaul goes first. At round 65's close every open issue is re-triaged against the new tree: one the overhaul made moot closes, the rest are re-cut for the new code.
  - (b) Rounds 14–20 first.
- **RQ3 · Round 59, built and waiting for its review.** Its review runs both suites (about 75 min), and only one pytest session runs at a time.
  - (a) Its review first (a session you start), then round 61.
  - (b) Round 61 first, 59's review after.
- **RQ4 · Autonomy.**
  - (a) Rounds 61–65 run with implementation autonomy. A choice the plan did not foresee is made alone, taking the bolder of the options the plan's own rules allow, and recorded in the round's notes. Each round still stops at its end, at M1 and M2, and before every ask-first item not settled here.
  - (b) Each such choice is brought to you.
- **RQ5 · Reviews.**
  - (a) Each round is reviewed by a fresh session, which you start, before the next round starts. The review's proven defects are the next round's first step.
  - (b) One review at M1, one at M2, one at the end.

*Round 62:*
- **RQ6 · M1, a real direct study.**
  - (a) The round copies a work dir you name into `~/Himinbjorg/forge/scratch/v3/m1/`, reading the original and never writing it. It runs one of that copy's configurations at 5k events at most, with the old code and with the new, and compares identities, products and verdicts. Then you run what you like on the copy. Name the work dir and the configuration in your answer.
  - (b) You do M1 alone, and the round stops for it.

*Round 63:*
- **RQ7 · M2.**
  - (a) It stays a stop: you use the app on a live run before round 64 starts.
  - (b) The snapshot tests stand for it, and round 64 starts at once.

*Round 64:*
- **L1 · rt2yd's identity.** Every point whose chain holds rt2yd hashes rt2yd's program, its path and its sha256 (`tools_argv.py:31-35`). That program is `{heimdall}/framework/bin/rt2yd` (`framework/tools/rt2yd/tool.toml:6`), a script that imports `runner.errors` and `runner.formats`. When `runner/` goes at the switch, editing those two lines changes the hash, and every such point reruns.
  - (a) The script stays byte for byte. A two-module `framework/runner/` stays for it: `errors.py` and `formats.py`, each re-exporting its new module.
  - (b) Those points rerun once.
- **L2 · `from runner import results`.** The base's `heimdall.pth` puts `framework/` on every Python's path (`recipes/pth.py:9`), so your own scripts can import the results API this way.
  - (a) The kept `runner/` (L1 a) also re-exports `results`, so no script of yours needs rewriting.
  - (b) It is refused, naming the new import, as design 30 refused the old names.
- **L3 · The cluster drills** (design 07 P7d: SIGSTOP and kill a foreman, kill the overseer, two final shards at once, a second overseer held by Slurm).
  - (a) `overhaul` is pushed to `origin` as a branch (`main` untouched there), so `hpc` pulls it as it pulls `main`. `venv3` is made on `hpc` the same way, the same ~70 MB from PyPI. The drills use the partition your Slurm runs already use, on two nodes, about ten jobs of at most 8 cores and 30 minutes each. Name the partition in your answer if it is not the one your `[slurm]` names.
  - (b) You carry the branch to `hpc` yourself, and run the drills from the round's script.

*Round 65:*
- **L4 · The base, on each machine.**
  - (a) Design 07's dry solve on this PC. If the lock only gains packages, no app's hash moves and the download is at most 400 MB: back up `base/pixi.toml` and `pixi.lock`, install, and commit the list to `main`. Otherwise stop with the diff. `hpc`'s base is installed the same way, under the same conditions, by the session that pulls the merge there.
  - (b) Stop with the diff on each machine first.
- **L5 · Old Runs in your work dirs.**
  - (a) The rewrite script runs dry on a copy of each work dir in this PC's registry, then for real on each original, each backed up first, refusing one with a live run. On `hpc` the same, at its pull.
  - (b) You run the script yourself.
- **L6 · The merge.**
  - (a) Once round 65's review is clean and both suites pass at the merge commit: merge `overhaul` into `main`, tag the merge's first parent `heimdall-2-final`, and push `main` and the tag.
  - (b) Merge and tag, but no push.
- **L7 · The image on `param`** (its Heimdall runs inside the container, Slurm's commands relayed: V583).
  - (a) A venv like `venv3`, on `param`'s filesystem over the image's own Python, put on the image's path at run time. The image is not rebuilt, so its apps and its points' identities stay as they are.
  - (b) The image is rebuilt with the packages at the next stack rebuild, and `param` waits.

  Round 65 checks at its pickup how the image finds Heimdall's code. If it holds a copy of its own, this comes back.
- **L8 · Crystallising.**
  - (a) After the merge, the overhaul's live docs are crystallised into the stable pages (the developer's order is needed for that, docs/rules/work.md, so it is asked here).
  - (b) Later.
- **L9 · Clean-up.**
  - (a) After the merge and both machines' installs: the worktree is removed (`git worktree remove`), `~/Himinbjorg/venv3` and `forge/scratch/v3/` are deleted, and the branch `overhaul` is deleted here and on `origin`.
  - (b) All kept until you say.

**Assumptions** (stand, 2026-12-19):
- A10. Your `~/.bashrc` block names `framework/bin/bifrost`, `gjallarhorn.sh` and `launch.sh` (`~/.bashrc:129-132`), and all three keep their paths, so no `bifrost --shell install` is needed at the switch.
- A11. PyPI's pyzmq wheel carries CURVE. If P0b's probe says otherwise, round 63 brings it back with the probe's output.
- A12. `hpc` gets Heimdall by pulling `origin`, as it did at `b5d8c250` (Notes, round 46).

### The answers (2026-12-19)

The developer: round 59's review is running and will be done before round 61 starts; M1 on a work dir and configurations they named; the rest as recommended.

- **RQ1, RQ2, RQ4, RQ5, RQ7, L1, L2, L4–L9: (a).**
- **RQ3: (a).** Round 59's review runs in another session and ends before this round starts. P0a's first act is `pgrep -af pytest`. If a pytest session is still running, no suite of this round starts until it ends.
- **RQ6: (a).**
  - The work dir is a real study's work dir, named by the developer and kept in their memory, not here (the invariants: never name a real study).
  - The configuration is one of its Pythia errands (chain `[["pythia", "rivet"], "yd2rt"]`), any of them on the developer's word. Round 62 picks the one with the fewest points.
  - Its configurations ask 10k events and more, and `heimdall run` has no events flag. So the copy's errand is edited to 5k events at most. This edits the copy only, and the old and new code are compared on the same copy.
  - Both runs go with the `HEIMDALL_*` roots in scratch, as `tests/conftest.py` sets them, so neither the registry nor any live file is written. The library is inside the work dir (`results/<A>/library/`), so the copy has its own.
- **L3: (a),** on the partition the developer's `[slurm]` already names (no other was named).
- **A10–A12 stand.**

## Found while planning

Read from the code on 2026-12-19, at `81e38ae0`. Each changes something the design said; design 05 and 07 are corrected where they would mislead a later round.

- **F1 · The ranks of 05 do not fit today's imports.** 05 put `identity`, `serials`, `record`, `record_snapshot` and `results` in rank 0, but each imports errand or tools code:
  - `identity.py:15` imports `tools_point`;
  - `serials.py:28-36` imports sweep, config_chain, config_model, tools, tools_point, tools_cards and tools_folders;
  - `record.py:39-47` imports config_model, image, tools_point, tools_packages and identity;
  - `record_snapshot.py:16-18` imports record and tools_point;
  - `results.py:20-25` imports config, serials, record and tools_point.
  Tools imports errand in 14 places (`tools.py:24-33`, `tools_argv.py:16,19`, `tools_point.py:12,14` and others). Errand imports tools only through `plugins` (`config_check.py:11`, `quantities.py:24`) and through `serials`. Moving these modules whole, unchanged, gives:
  - **rank 0, primitives:** errors, fileio, formats, labels, values, paths, hepfiles, plugins, colormaps, palettes, image;
  - **rank 2, errand:** config, config_chain, config_check, config_imports, config_model, schema, derived, sweep, sweep_sets, quantities;
  - **rank 3, tools:** tools, tools_argv, tools_cards, tools_check, tools_folders, tools_packages, tools_point, cards, identity, serials, record, record_snapshot, results, library, and the new graph.

  A script over today's imports found no upward import and no import outside these 35 modules. That is the move this round makes. 05 is corrected.
- **F2 · Copies, not `git mv`.** Design 07 said the golden modules move by `git mv`, but the old suite must stay green in the worktree until the switch (round 64), so the old files must stay. Each file is copied. `framework3/COPIED.toml` records each copy's source and that source's git blob. A test fails when a source changes after it was copied, so a fix merged from `main` is ported, never lost.
- **F3 · The graph needs point plans and library keys** (`session_plan.py:103,133-135`). So it lives in `core/tools/`, rank 3, not in `core/errand`. The plot checks made before planning (`session_plan.py:45,84-86`) are not the graph's. They come back as the run command's when `plots/` moves (round 64), and until then the new path's planning lacks them (in Postponed).
- **F4 · The initiator's steps 7 and 8** (start the overseer, hand over) need an overseer, so they wait for round 62. This round builds steps 1–6.
- **F5 · `runner` is a top-level package:** `tests/conftest.py:43` puts `framework/` on `sys.path`, and the base's `heimdall.pth` puts the *main checkout's* `framework/` on every Python's path (`recipes/pth.py:9`). So in the worktree, a new module importing `runner` would silently get `main`'s. `tests3/conftest.py` removes every `…/framework` entry from `sys.path`, and a test proves `import runner` fails there.
- **F6 · Not `env/venv`:** `gjallarhorn.sh:34` takes a checkout's `env/venv` for a stack of its own. The venv is `~/Himinbjorg/venv3` (RQ1).
- **F7 · An identity golden exists already:** `tests/golden/identity_parts.json` and `tests/runner/test_identity_golden.py`, binaries masked. It is reused as it is. A new recorder adds only what it lacks: each step's argv, each configuration's units, shards, merges and stages, and refusals.
- **F8 · `forge/` is not in git** (`.gitignore`). The recorder and its output go in `tests3/golden/`, where a review can read them.
- **F9 · Paths of Heimdall in tool folders.** Only rt2yd's program reaches an identity (L1). Sherpa's prepare argv names `{heimdall}/framework/tools/sherpa/prepare.py` (`tool.toml:37`), but a prepare key hashes the folder's name, the program's hash and the card lines, not the argv (`tools_argv.py:209-226`). Pythia's `[diagnose] program` is not hashed either. `heimdallkit.py` stays at `framework/heimdallkit.py`, since your Python tools `import heimdallkit` through `heimdall.pth`. 05's `standard/kits/` is corrected.
- **F10 · `recipes/` is wider than S.** It has 66 entries in `packages/`. It is named 17 times in `install.sh`, `gjallarhorn.sh`, `launch.sh`, the `Makefile` and `shellrc`, and in 47 files of the runner, tests and docs. Himinbjorg's `recipes.toml` and `machine.toml` name recipe paths only in comments. P11 is M. `build_stack.py` has no `--plan`, so its check is `--list`, before and after.
- **F11 · Tool output to replay:** `tests/fixtures/logs/` holds three Sherpa logs, used as capture cases.
- **F12 · Round 59** waits for its review. It runs nothing, so this round does not wait on it (round 60 ran the same way).

## The execution map

| Phase | Steps | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P0 environment | P0a worktree · P0b venv3 · P0c skeleton · P0d copy map | the old fast suite green in the worktree (its baseline); the probe's facts in the notes; `tests3` and `lint-imports` green | RQ1 | S×4 |
| P1 primitives | P1a the plan recorder · P1b plain primitives | `tests3/core/primitives` green; the recorder byte-stable | P0 | S, M |
| P2 errand, tools, graph | P2a errand · P2b tools · P2c the records side · P2d golden · P2e the task graph | `tests3/golden` equal to the old code's; the graph equal to the recorded plans | P1 | M, M, M, S, M |
| P3 work.db and the initiator | P3a schema and transition · P3b publishing · P3c the initiator, steps 1–6 | the state machine's property test; no half-published file; an interrupted initiator leaves no Run | P0 (P3a, P3b), P2e (P3c) | M, S, M |
| P4 logstreams | P4a streams · P4b capture · P4c readers, pack, costs | a killed writer's file reads; capture's cases; pack's round trip | P0 | M, M, M |
| P11 recipes | P11a reorganised | `build_stack.py --list` equal before and after; `verify.py`; the old fast suite | P0a | M |
| End | main merged in; the suites | the old fast suite, then the old slow suite, then `tests3`, each alone; counts here | all | |

**Order:** P0 → P1 → P2 → P3 → P4 → P11 → End. P3a, P3b and P4 could start after P0, but one session runs the round, so it takes them in this order.

## How a step is done

- **Where:** code in the worktree `~/Github/Heimdall-3`, branch `overhaul`. The stack is loaded by the worktree's `gjallarhorn.sh`, so `$HEIMDALL` is the worktree. This round's files and design 31 are edited in the main checkout (`~/Github/Heimdall/.plans/`) and committed there by path. The worktree's `.plans/` stays as it was branched.
- **Names used below:** `PY3=~/Himinbjorg/venv3/bin/python`; `LIGHT="taskset -c 0-5 nice -n 10"`; `T3="$LIGHT $PY3 -m pytest -q"`. Run from the worktree's root, once `pgrep -af pytest` is empty.
- **A copied module:** `cp` the file, then rewrite its import lines (`from .x` stays where `x` sits in the same package; `runner.x` becomes its new dotted path), and change nothing else unless its new place forces it: a data path, a root found from `__file__`. Record it in `COPIED.toml` in the same commit. Its tests are copied the same way into `tests3/` along the tree. A golden module (identity, serials, tools_argv, tools_cards, cards, sweep, config*, quantities, values) gets only those changes.
- **New code:** its test first, failing, then the code.
- **Checks:** a step runs its own check (the files it touches). A phase ends with `$T3 tests3` whole, `PYTHONPATH=framework3 ~/Himinbjorg/venv3/bin/lint-imports`, and `git diff --stat <P0a's commit> -- framework tests` (empty but for P11's paths). The old fast suite runs at P0a (the baseline), after P11, and at the end. The old code is unchanged in between (the diff proves it), so running it again would show nothing new.
- **Commits:** one concern a commit, staged by path, never `-a` or `-A`. The message starts `Round 61 <step>:`, in the repo's style, and ends with the attribution line. Never pushed.
- **The live doc:** `docs/live/overhaul.md` (in the worktree), started at P0b. It says what now holds: the branch, `venv3`, `framework3/`, `tests3/` and how to run them. Each step that changes it updates it in its commit.
- **After each step:** a line in its phase file's log and in Progress below: its commit, its check's count, anything off the plan. A decision made off the plan also goes in [Implementation_Notes](Implementation_Notes.md).
- **Main merged in:** at the round's start, if `main` moved, and at its end: `git merge main` into `overhaul`. `test_copies` then names each copied source that changed, and the change is ported to its copy in the merge's commit.

## The stop rule

- **A check fails outside the step's scope:** an entry in [Implementation_Issues](Implementation_Issues.md) with the command and its output. The step is marked `blocked`, naming what it blocks, and the round goes on with every step not blocked by it.
- **A golden difference** (identity parts, identity, seed, argv, a refusal, the graph): the step and its dependants are `blocked`, and the difference is reported with the first key that differs. Never fixed by rewriting the golden file.
- **Anything that would need the developer** (a download beyond RQ1's, a write to the live base or to a work dir, a rebuild, an identity change): `blocked`, never done.
- **If a test run fails or is interrupted:** nothing is restored. The state is written here and the round goes on or stops as above.

## Decision log

| | Decision | Why |
|---|---|---|
| RD1 | The packages in `~/Himinbjorg/venv3` until round 65 (RQ1 a) | the live base stays untouched for the whole build; the merge installs it once, proven |
| RD2 | Modules copied, each in `COPIED.toml` with its source blob, checked by a test | the old suite stays green; no fix from `main` is lost (F2) |
| RD3 | The ranks corrected by today's imports (F1); the graph in `core/tools` (F3) | the modules move unchanged, held by golden, as G1 a asks |
| RD4 | `tests3/` roots in `forge/scratch/v3/`, the same shape as `tests/conftest.py` makes in `forge/scratch/` | tests write only scratch, and the two suites never share a folder |
| RD5 | This round's files and the design on `main`; code on `overhaul` | the developer and other sessions read `.plans/` on `main` |
| RD6 | The old fast suite at P0a, after P11 and at the end; `tests3` whole at each phase's end | the old code changes only in P11; a check of unchanged code proves nothing new |
| RD7 | `TaskSpec`, `Step` and `Outcome` (02) in `core/primitives/spec.py` | the graph (rank 3) makes them and the staff (rank 5) read them; msgspec is allowed at rank 0 (05) |
| RD8 | The existing identity golden reused; a new recorder only for argv, plans and refusals (F7) | one golden for parts, never two |

## Always / Never

- **Always:** golden before any new planning code is trusted; tests in `forge/scratch/v3/` only; a test that fails first; one writer a file; every number with its method; the live doc in the commit that changes it; go light.
- **Never:** an identity or seed changed; an app, module program or Rivet plugin rebuilt; the live base or any of Himinbjorg's live files written (`venv3` is a new folder beside them, made by P0b); a work dir written; anything pushed; `tests/reference/` or `tests/golden/` changed; a module imported from the old `runner` by new code; `git clean -x` in either checkout.

## Progress

- 2026-12-19: written; RQ1 open.
- 2026-12-19: every question of rounds 61–65 that can be asked now added to the gate (RQ2–RQ7, L1–L9), on the developer's word ("question that can be asked now, ask them").
- 2026-12-19: gate answered (§ The answers): every question (a); RQ3 noted, as round 59's review is running; RQ6's work dir and configurations named by the developer. Runs on the developer's order once round 59's review is done.
- 2026-12-19 08:10: paused at the usage limit. In `~/Github/Heimdall-3` (branch `overhaul`): P0a done; P0b committed (9f228ae1). P0c, P0d, P1a, P1b, P2a–e, P3a and P3b written but **uncommitted and not yet run under pytest**, because round 59's slow suite (pid 1593729) still holds pytest. The old fast baseline at P0a has not run yet either. Next: once `pgrep -af pytest` is empty, run the old fast baseline, then `$T3 tests3`, then lint-imports; fix what fails; commit step by step by path; write the notes and issues (the stale `run.schema.json` on main blocks P2a's byte-equal check). Then P3c, P4, P11 and the round's end.
- 2026-12-19: **done.** Every step done in `~/Github/Heimdall-3` (`overhaul`, 9f228ae1..8ad17371, not pushed). The round's end at 8ad17371, each suite alone: the old fast suite 18 failed, 5204 passed, 6 skipped (the baseline's 19 less the flaky one, Issues); the old slow suite 13 failed, 160 passed, the same 13 failing on main at 4107eb93 (Issues); `$T3 tests3` 704 passed; lint-imports 3 contracts kept. `main` moved only by this round's own plan files, so there was nothing to merge. Decisions in Implementation_Notes, findings in Implementation_Issues. Next: round 61's review by another session.

## The ledger

Every item of design 31, by file, homed in a step of this round or in a later round of [the index](../00_Index.md#design-31s-rounds-the-overhaul).

| Source | Item | Home |
|---|---|---|
| 00_Plan | G1–G26, Q1–Q7 | decisions: bind every round |
| 00_Plan | R1 overseer guard | round 62 (the `flock`), round 63 (`singleton`); the initiator's three-way check: P3c |
| 00_Plan | R2 publishing | P3b |
| 00_Plan | R3 the Run's `configs/` | P3c (written), round 62 (read by the worker) |
| 00_Plan | R4 tries and requeues · R5 `Busy` · R6 kinds · R15 internal commits | P3a (schema, transition); round 62 (who sends them) |
| 00_Plan | R7 the watcher's clock | round 63 |
| 00_Plan | R8 run-level stages · R12 bind and advertise | round 63 |
| 00_Plan | R9 a worker's memory · R13 two direct launches | round 62 |
| 00_Plan | R10 per-try log names | P4a |
| 00_Plan | R11 the phases cut | this round's map; rounds 62–65 |
| 00_Plan | R14 the live base | RQ1; round 65 (L4) |
| 01_Staff | § Names (widths) | P3c (`meta.id_widths`); round 62 (ids given) |
| 01_Staff | initiator steps 1–6 | P3c |
| 01_Staff | initiator steps 7–8; overseer; foreman; worker; wire; leases; failure modes; authorisation | rounds 62–63 |
| 02_Records | the tree's `configs/`, `logs/`, `run/keys/` | P3c |
| 02_Records | `work.db` DDL and invariants | P3a |
| 02_Records | TaskSpec and Outcome | P2e (made), P3a (stored) |
| 02_Records | Publishing | P3b |
| 02_Records | `attempts.jsonl` `begin` | P3c; `submitted`, `end`: round 62 |
| 02_Records | Recovery, `live/endpoint`, `.state`, Asks | round 62 |
| 02_Records | Old Runs | round 65 |
| 03_Logstreams | criticality, intensity, the record, the catalogue, writers | P4a |
| 03_Logstreams | capture | P4b |
| 03_Logstreams | packaging, readers, costs | P4c; `heimdall stage pack` itself: round 62 |
| 04_Progress | all | round 62 |
| 05_Framework | the tree, the ranks (F1) | P0c |
| 05_Framework | the module map: the 35 modules of F1 | P1b, P2a, P2b, P2c |
| 05_Framework | the module map: the rest | round 64 |
| 05_Framework | new dependencies | P0b (venv3); round 65 (the base) |
| 05_Framework | `recipes/` | P11a |
| 06_UI | all | round 63 |
| 07_Phases | P0–P4, P11 | this round, re-cut |
| 07_Phases | P5, P6, P8 · P7, P9 · P7d, P10 · P12, P13 | rounds 62 · 63 · 64 · 65 |
