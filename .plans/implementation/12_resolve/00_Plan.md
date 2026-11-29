# Round 12: resolve what the restructure rounds left

**Stage:** 2 and 3 in one session (`work.md`: the source is the rounds' own leftovers and needs no design of its own). **Source:** `.plans/Implementation_Issues.md`, `Implementation_Notes.md`, `Implementation_Summary.md` (the close of rounds 01 to 11, `176de36`), and the `decision` items of `.plans/Issues.md`. **Gate:** asked and answered 2026-11-29, below. **Approval:** 2026-11-29, the developer's order: this session builds it straight on, deciding alone within the gate.

## The gate

Answered by the developer, 2026-11-29.

| # | Question | Answer |
|---|---|---|
| G1 | Rounds 01–11 unreviewed | close now; the reviews are one issue (R1) |
| G2 | Notes' off-plan decisions waiting for a yes | all accepted: they leave Notes.md |
| G3 | Crystallise | the round's last phase, everything: the 13 live docs and this round's own |
| G4 | Who builds | this session, straight on |
| G5 | H2 `--plan` on a Run with no document | says `would write …` and plans nothing for it; the same for an across document, `report` and `--keep style` |
| G6 | Removals | H4 `git rm -r tests/reference/v2_configs`; F5 `cli_parse.MOVED` dropped; H3 the comments v3 only |
| G7 | F1 `h1work` | `workdirs.toml` backed up beside itself, the entry removed; its folder untouched, H1's 3 files there dropped |
| G8 | H1 | now: the developer says no run is live (checked: `heimdall runs` lists none, 2026-11-29) |
| G9 | C1 | a user's points-only run writes its snapshot; a cluster array task does not |
| G10 | I-157 | (a)+(b): points whose integrity cost is past bad leave the marginals, counted `broken` beside `vetoed`; the headline and "Made by" say so |
| G11 | I-165 | a point whose entry its own Run holds waits for it and counts as from the library; another session's hold is still skipped |
| G12 | I-158 | a reversed pair is refused, naming the polarity |
| G13 | I-135 | nothing now: it rides with the next identity change that reruns those points |
| G14 | I-163 | `touch` both binaries; nothing reruns |
| G15 | I-79 | a written tolerance: text exact, numbers to the last printed digit; `tests/reference/` unchanged |
| G16 | I-171 | curves sort by the varying axis's values, in its declared order |
| G17 | Small fixes | C2, C3, C4; I-134's help; I-123's workflow deleted. Not I-154 (stays an issue) |
| G18 | Closed on the developer's word | I-28, I-83, I-122. Not I-130 (stays a decision) |
| G19 | `forge/` backups and rewrites | deleted after H1 verifies, all but H1's own backup |

**Assumptions that stand:** work dirs numbered in `workdirs.toml`'s order (work dir 1, the one with the sweep; work dir 3, a git repository); W1–W4 stay issues; `forge/scratch/` and `~/heimdall-baselines/` stay, listed in Notes as the developer's.

## Found while planning

Checked on 2026-11-29 at `176de36`, by reading the code and running `heimdall runs`.

- **F1** `~/Himinbjorg/workdirs.toml`'s second work dir is a folder in another session's `/tmp` scratchpad (`h1work`, recognised 2026-11-22). A reboot deletes it. Round 04's held write (H1) has 3 files there.
- **F2** A run is live in work dir 1 (started 2026-11-28 10:29, 1036 of 2520 points after 25 h). H1 cannot be written while it runs (W5).
- **F3** H2 is true: `cli_plot._run_document` (`cli_plot.py:448`) and `_across_document` (`:463`) write when they resolve a target, and `plot_documents` (`:410`) runs before `plot_here` reads `args.plan` (`:315`). `report` (`:75`) and `--keep style` (`:123`) resolve targets the same way.
- **F4** H3: `schema.NATIVE` is read (`plotdoc.py:403`, `:713`, `plot_style.py:379`), so `native` stays. Only the comments calling it v2's are wrong (`schema.py:31`, `plot_style.chosen`).
- **F5** `cli_parse.MOVED` (`cli_parse.py:479`) is a table of moved commands (`doctor`, `make`), which round 03 said would not exist. `did_you_mean` answers without it.
- **F6** There are 13 live docs. `docs/live/test-report-marker.md` is not in D2's list.
- **F7** The rounds' backups and rewrite scripts are in the checkout's `forge/` (`forge/backups/03`, `08`, `09`; `forge/rewrites/01` to `10`, 601 MB), not `~/Himinbjorg/forge/`.
- **C1's cause:** `write=stages_of(request) != {"points"}` (`session.py:111`, `session_queue.py:133`, `:232`, `:289`) is there for a cluster's points array (`cluster.py:7`: `--points <name> --stages points`), whose pre job writes the snapshot. A user's `--stages points` is caught by the same rule.
- **I-135's cause:** `{prepared}`, the absolute `.cache/` path of a prepare step, is in the argv of `sherpa`, `herwig` and `madgraph` (`framework/tools/*/tool.toml`). The library key is the identity (`library.key`, V270s), so the key cannot drop it alone without breaking that rule. A real study's Sherpa points would rerun if the identity dropped it.
- **I-165's place:** `execute.run_point` (`execute.py:490`) skips a held lock unless `wait`.
- **Issues.md claims re-checked:** I-20, I-21, I-26, I-35, I-36, I-37, I-42, I-46, I-47, I-70, I-71, I-91, I-161 are done in code. I-162's mpl half is done (`mpl/backend.py:664`), Paint's legend half is not. I-29 keeps `objects_of`, `raws_of`, `_sha` (two), `{repo}` (`build_stack.py:136`). I-28 and I-105 name `records upgrade` and `migrate --stamp`, and I-122 names `migrate`: all three commands are gone. I-59 names `doctor`, now `stack doctor`.

## The execution map

The steps are written here, not in phase files: this session plans and builds them (G4), and each phase's log is its row in Progress.

| Phase | Steps | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P1 close | 1.1 Issues.md: delete what rounds 01–11 closed, trim the partial ones, correct I-29, I-59, I-105, I-162; close I-28, I-83, I-122 (G18); add the leftovers this round does not build (W1–W5, C5–C9, R1, I-135's line); rewrite the header's Next and Order. 1.2 Notes.md: accept and remove the off-plan blocks (G2); one entry for rounds 01–11. 1.3 delete `Implementation_*`, `Prompt.md`, the audit folder | `pytest tests/runner/test_docs.py`; `.plans/` holds Issues, Notes and this round | none | M |
| P2 held | 2.1 H2: `plot_documents(targets, plan=)`, `_run_document`/`_across_document` say `would write` under `--plan`; a test that `plot --plan` leaves results/ unchanged. 2.2 F5: `MOVED` out, a test that `heimdall doctor` gets the usual unknown-command answer. 2.3 H3: comments. 2.4 H4: `git rm -r tests/reference/v2_configs` | the named tests fail on the old code, then pass; `grep -rn v2_configs` empty | P1 | S |
| P3 run and library | 3.1 C1: `write=` false only for a cluster array task (the flag `cluster.py` passes); a test that `--stages points` claims 01 and the next run is 01 too. 3.2 I-165: `run_point` waits when the holder is its own Run, the end line counts it from the library | `tests/runner/test_session*.py`, `test_cluster.py`, `test_library.py`, `tests/integration/test_gates_parallel.py` | P1 | S |
| P4 ranking | 4.1 I-157: `ranking.marginals` leaves out points past bad on integrity, counted `broken`; the headline and the method record say it. 4.2 I-158: `config_check` refuses a pair reversed for its polarity | `tests/runner/test_ranking*.py`, `test_config*.py`; B1's dr32 distinguishable on `forge/scratch/grand-ranking` | P1 | M |
| P5 counts | 5.1 C3: a rate under 1/s per minute. 5.2 C2: `library adopt`, `library verify`, `clean` count their steps. 5.3 C4: `setup --example` names its build's log | `tests/runner/test_watch*.py`, `test_library.py`, `test_setup.py` | P1 | S |
| P6 plot and help | 6.1 I-171: a pages-list entry's curves sorted by the varying axis's values. 6.2 I-134: `run --help` | `tests/runner/test_sweep_sets.py`; `tests/integration/test_plot_stage.py` | P1 | S |
| P7 machine and work dirs | 7.1 F1: back up `workdirs.toml`, remove `h1work`. 7.2 I-163: `touch` both binaries, `make -n`. 7.3 I-79: the gates' tolerance. 7.4 I-123: delete the workflow. 7.5 H1: `heimdall runs` (none live), the dry run again, back up, write, `--verify`, `heimdall check`. 7.6 `forge/backups` and `forge/rewrites` deleted but H1's (G19) | `make -n` names neither binary; `test_gates_p1.py` passes; H1's `--verify` clean | P1 | M |
| P8 crystallise | `heimdall docs --drift`; every live doc merged into its stable pages, D1's lines with them; decision notes moved; live docs deleted; `CRYSTAL.toml` set; regenerate | `pytest tests/runner/test_docs.py` | P2–P7 | L |
| P9 round's end | fast suite, slow suite, `tests/integration -m 'not slow'`, each alone; Issues and Notes; this folder deleted | the three counts in Notes | P8 | S |

**H1's stop rule:** if the dry run now shows a change that is not `plot = […]` → `draw = […]`, or a file by hand, the write is not made and H1 stays an issue. A file's uncommitted changes are kept: the rewrite edits only those lines, and backs the file up first.

## How a step is done

Read the step's files at the commit it starts on. Write the test first and see it fail on the old code. One concern a commit, staged by path, its live doc in the same commit. Go light: `taskset -c 0-5 nice -n 10`. Run pytest directly with the stack loaded, one session at a time.

**Stop rule:** a check that fails outside the step's scope gets an entry in this folder's `Implementation_Issues.md` with its output; the step is marked `blocked`, and the next step goes on.

## Decision log

| Decision | Chosen | Why |
|---|---|---|
| Phase files | the steps sit in the execution map, each phase's log in Progress | one session plans and builds (G4) |
| H1's stop rule | narrowed: work dir 1's 56 uncommitted changes do not stop it | the rewrite edits only `plot = […]` lines and backs each file up; the first wording would have blocked any write |
| W3 | closed | the run it waited on ended with no plot document; round 09's dry run on work dir 1 finds 0 files (2026-11-29) |
| G19 and I-180 | `forge/rewrites/03/rewrite.py` and `09/rewrite.py` kept, the rest deleted | I-180 runs them on work dir 2's files; G19 meant the space, 600 MB, which went |
| I-182's list | in `forge/rewrites/09/workdir-1-unrecovered.txt`, not in Issues.md | its paths name a real study's assignments (invariants) |

## Always / Never

- **Always:** the gate's answers as written; `heimdall runs` read before any write under `~/Himinbjorg` or a work dir; a backup beside a live file before it changes.
- **Never:** a write into a work dir beyond H1 (W1 to W4 stay issues); a change to what an identity hashes; a rebuild of `App_Pythia` or `App_yd2rt`; a change inside `tests/reference/` beyond H4's removal; a push.

## Progress

| Phase | Status |
|---|---|
| P1 | done: Issues.md (74 issues; 16 closed, 9 corrected or trimmed, I-179–I-185 new), Notes.md (the off-plan blocks accepted, the rounds' record, the facts), the `Implementation_*` files, `Prompt.md` and the audit deleted; `test_docs` 621 passed |
| P2 | done: H2 `3158ebb` (V434), F5 `5e983e4`, H3 `43b274c`, H4 `c460a83` |
| P3 | done: C1 `4deed9e` (V435, `session_plan.writes_snapshot`), I-165 `cfacf59` (V436, live doc `library-twins`); `test_gates_parallel` 4 passed |
| P4 | done: I-157 `e7e464a` (V437, live doc `ranking-broken`; B1 by default: jet_dr's indistinguishable are dr04, dr16, dr02 as with gates on, dr32 not; 12 broken, all pathological), I-158 `31d3df1` (V438, live doc `thresholds-order`; every registry pair in order); 379 passed |
| P5 | done: C3 `4b01b72` (`watch_reducer.rate`: per s, min, h), C2 `a59c2a4` (`progress.Counted` on a terminal's stderr), C4 `04c534e` (`build:` line from `make -s list`; MAP.md, stale after C2's live-doc edit, regenerated there); each test failed on the old code |
| P6 | done: I-171 `4a03339` (V439, live doc `pages-list-order`; `test_plot_stage` 63 passed), I-134 `8ad14ec` (run's help; the claim checked at `session.py:83-88`) |
| P7 | 7.1 done (`recognise --forget`, backup `workdirs.toml.bak-20261129`); 7.5 done (`heimdall runs`: none live; dry run 148 files, 814 changes, all `plot` → `draw`, 0 by hand; written, backup `forge/backups/04/workdir-1.tgz`; `--verify`: every file reads back, every digest matches, its 74 FAILs the study's own, `forge/rewrites/04/verify.txt`); 7.6 done (600 MB deleted); 7.2 done (I-163: built 30 s after `a9353e8`; `4f25f50`, the one change since to their five sources, is comments only by `cpp -fpreprocessed`; rules and `flags.mk` unchanged; touched, sha256 the same, mtime was 2026-10-27 11:01:45; `make -n all`: nothing to be done); 7.3 **blocked** (I-79: not one digit but another sample, median 7 %, σ −0.9 %; G15's tolerance cannot pass; the xfail's reason corrected `51685e8`, I-79 rewritten; brought back to the developer); 7.4 done (`7f80c37`, V440: the workflow and its Dockerfile, which `images.md:9` called only the workflow's; `heimdall.def` stays) |
| P8 | done: `55f0528` (18 live docs merged, decisions moved, `CRYSTAL.toml` at `14e1f2c`; `decisions/watching.md` and `internals/stages.md` new, for the page cap); `14e1f2c` two stale docstrings; `test_docs` 579 passed |
| P9 | done: fast 2908 passed, 11 skipped (after `df144d6`, `6154895`: C4's tool name in the core, V436's fakes, V439's plan test); slow 180 passed, 2 xfailed; integration 206 passed; Issues and Notes; the developer's watch asks in `8b62d85`, `62652fd`, `05286f0` |

## The ledger

Every item of the source files, homed.

| Item | Home |
|---|---|
| H2, H3, H4 | P2 |
| W1–W5 | Issues.md (work dirs: the developer's) |
| C1 | P3 |
| C2, C3, C4 | P5 |
| C5 `status.jsonl` | Issues.md |
| C6 secondary axes | Issues.md |
| C7 / I-178 the flaky test | Issues.md |
| C8 the issues that stay | Issues.md, trimmed |
| C9 `bars.py` | Issues.md, with I-168 |
| R1 the reviews | Issues.md |
| Implementation_Notes' decisions | Notes.md (the round's entry) |
| Implementation_Summary | Notes.md (the round's entry) |
| Prompt.md | homed by rounds 01 to 11 (the summary's ledger); deleted in P1 |
| I-157, I-158 | P4 |
| I-154 | Issues.md (G17) |
| I-165 | P3 |
| I-171, I-134 | P6 |
| H1, I-163, I-123, I-79, F1 | P7 |
| D1, D2, F6 | P8 |
| F5 | P2 |
| I-135 | Issues.md, its decided line (G13) |
| I-130 | Issues.md, decision (G18) |
| I-28, I-83, I-122 | closed (G18) |
| I-136, I-155, I-159, I-133 | Issues.md, open: they need the developer's reading or a design |
