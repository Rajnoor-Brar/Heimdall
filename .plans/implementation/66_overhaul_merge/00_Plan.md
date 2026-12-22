# Round 66 · The gaps closed, migration, the drills, the merge (design 31, round 6)

Stage 3, from [design 31](../../design_plans/31_overhaul/00_Plan.md) ([07](../../design_plans/31_overhaul/07_Phases.md) P12, P13), round 61's L3–L9, round 64's Q6, round 65's gate and findings, and the issues homed here (I-289, I-294 to I-303, I-305, I-306). It builds on `overhaul` at round 65's end (the switch made: `framework/` is the new tree), in `~/Github/Heimdall-3`:
- round 65's review defects (a foreman that can miss a message first), the name clash's message (I-289), and the small open ends;
- what the switch left refused that a study uses daily: `run --keep|--restat|--redraw`, `sweep_runs` (I-297), `heimdall stage sync`;
- old Runs: the rewrite script, dry on copies (P12a); the live docs (P12b); G25's plan (P12c); the base on this PC (L4);
- the image on `param` (L7, Q1);
- last, the drills on `hpc` and `param` (round 64's Q6);
- ⏸ the review, then on your word the merge, the tag and the push (L6).

If Q0 is answered (a), what follows the merge (your work dirs rewritten, the clusters pulled and installed, the crystallise, the clean-up) is round 67's, [outlined](../67_overhaul_landing/00_Plan.md).

**Status: stage 3 authorised 2026-12-22; Q0–Q4 all (a).** The developer explicitly accepts carrying round 65's unfinished final slow suite and absent independent review as recorded risks. Bounded, strategic verification replaces repeated full-suite cycles; unresolved failures are logged. Stop at P13 before independent review and merge.

**2026-12-22, later: both risks are gone, and P0b–P1c reviewed.** Round 65 was reviewed and closed ([Notes](../../Notes.md)), and the slow suite passed. The review also read P0b to P1c: P0a1, P0a2 and P1d to P1i are new, P12a is written again, and **Q5–Q8 are answered** (Q5–Q7 each (a), Q8 a timeout): no question is open. The next step is P0a1.

Phase files: [P0 defects and loose ends](P0_fixes.md), [P1 what the switch left refused](P1_gaps.md), [P12 migration, docs, base](P12_migration.md), [P14 the image](P14_image.md), [P7 the drills](P7_drills.md), [P13 review and merge](P13_merge.md).

## The gate

**Binding.** Round 61's (RQ4 a autonomy, RQ5 a a fresh review before the next round; L1, L2; L3–L9 each (a)), round 64's (Q6: the `hpc` drills the port's last phase), round 65's (Q1–Q4 (a): the ledger; `venv3` as the switched tree's Python until L4; the stable pages' `code:` lists rewritten, prose later; what lacks G25 refused naming its plan). From design 31: D1–D7 and the invariants. No identity or seed changes; nothing rebuilt; no work dir written but copies in scratch (L5's real rewrite is round 67's); nothing pushed but L3's branch and, at P13, L6's `main` and tag; light and memory-capped; at most 5k events.

**Answered 2026-12-22: all recommended choices, (a).** The options below preserve the gate's record.

- **Q0 · Split at the merge.** Before the merge: about round 64's size. After it, writing your real work dirs and both clusters' installs, each risky on its own.
  - (a) **Recommended.** Round 66 ends at the merge (P13). Round 67, "the landing", holds L5's real rewrite, the clusters' pulls and installs, L8's crystallise and L9's clean-up, with its own review.
  - (b) One round 66 through the clean-up.
- **Q1 · The image on `param`.** Read 2026-12-21: `param` runs `~/images/lab.sif` through `~/bin/heimdall`, your checkout bound over the image's Heimdall (`--dev`, at `f9bad7b`), on Slurm 20.11.8. The new staff refuse `[slurm] image` (V668), and their Slurm commands are called directly, where today's are relayed out of the image (V583). L7 (a) answered the packages (a venv over the image's Python on `param`'s disk, the image not rebuilt), not this.
  - (a) **Recommended.** Round 66 carries the image (P14): the staff's `sbatch`, `sacct`, `scancel` relayed as V583 relays today's, the venv made by `env/overhaul.sh` against the image's Python, a run inside the image tested with the emulated Slurm, and a short drill on `param` after `hpc`'s (P7d3).
  - (b) `param` stays at `heimdall-2-final` (its checkout not pulled) until a later round carries the image.
- **Q2 · `sweep_runs`** (a study's several configurations in one `heimdall run`; today a queue, each configuration its own run after the last). The new `run` launches one configuration (I-297).
  - (a) **Recommended.** Built in P1b without G25: on Slurm each configuration's overseer job is submitted at once, each after the last (`--dependency=afterany:<job>`); direct, each launched when the last ends, by `run` itself in the foreground, or by one detached chain process with `--detach`. Every configuration checked first, as today.
  - (b) It waits for G25, after the merge.
- **Q3 · `hpc`'s checkout** (read 2026-12-21): at `273667c9` (in `main`'s history), with three untracked items (`.plans/implementation/38_cluster_hpc/`, `39_site_role/`, `framework/plot/figures/landscape.py`). The drills use a worktree of their own there (L3 a), so this matters at round 67's pull.
  - (a) **Recommended.** Round 67's pull moves the three into `~/Himinbjorg/forge/hpc-untracked-<date>/` on `hpc`, listing them in its report, then pulls.
  - (b) You tidy that checkout yourself before round 67.
- **Q4 · `hpc-2`** refused this PC's key check (`Host key verification failed`, 2026-12-21): its host key changed or was never kept. Accepting a changed host key is yours to judge.
  - (a) **Recommended.** The drills use `hpc` alone (L3's two nodes are Slurm's, not two logins); you check `hpc-2`'s key when you next need it.
  - (b) You check and accept it first; the drills then also submit from `hpc-2`.

**From the review of 2026-12-22, and the developer's two requests that day; all answered:**

- **Q5 · Your errand files' `parallelism`.** Answered 2026-12-22: (a). The switched tree refuses the key, and 21 of the 74 TOMLs in a real work dir's `configs/` hold it: after the merge none of them runs until it is changed.
  - (a) **Recommended.** P12a's script changes them too (`parallelism = K` → `[local] workers = K`), shown as a diff and tested on a copy here; round 67 writes your real files, each backed up, when it rewrites that work dir's Runs.
  - (b) You change them by hand.
  - (c) The parser reads the old key as the new one, with a Notice, until you say otherwise. This undoes round 65's refusal.
- **Q6 · What a synced Run brings.** Answered 2026-12-22: (a). Today's sync leaves out all of `logs/`; the new readers find a Run by `logs/attempts.jsonl`, so `runs` on your PC does not list a Run a cluster pushed.
  - (a) **Recommended.** That one small file goes too, with an end line, so every reader works on the copy; the other logs stay on the cluster (`retrieve --logs` fetches them).
  - (b) Nothing of `logs/` goes; `show`, `status` and `unify` read the copy, `runs` and `log` do not.

- **Q7 · Spares while nothing has failed.** Answered 2026-12-22: (a). Either way a spare never goes before needed work, and one steps in at once for a shard that fails for good (P1g).
  - (a) **Recommended.** `"last"`: once nothing else is ready, free workers start the waiting spares, so one slow or stuck shard does not hold its point (what spares were built for, V596). They cost only cores that would idle, and no Slurm job.
  - (b) `"on_failure"`: a spare runs only for a failed shard. No event is made in vain, and the first-done choice no longer favours fast seeds, but a slow shard is waited for.

  The other stays a setting, `[runs] spares`.
- **Q8 · A foreman that only waits its turn.** Answered 2026-12-22: a timeout. `[slurm] retire_after`, 30 minutes unless set, only while another foreman is up (P1h).

**Assumptions** (correct any):
- A31. The drills on `hpc` (and `param`) are the last build phase, before the review, so the merge rests on them.
- A32. A `work.db.*.tmp` and its journal left by an overseer signalled mid-publish (I-298) are removed by the next overseer under its lock, with an Info line (corrected: not by the initiator, which holds no lock); the publish itself stays as it is.
- A33. The library's own record folders (`records/<A>/library/<key>/`: `identity.json`, `provenance.json`, `attempts.jsonl`, `.complete`) keep today's form in the new tree, so the rewrite touches Run folders only, and never follows a Run's link into it.
- A34. Round 65's decisions (V696–V707) are in [Notes](../../Notes.md) awaiting your yes; one you reject comes into P0a.

## Found while planning

Read 2026-12-21 at `overhaul` `884bf1d2` (round 65 in P10d5, its switch not made), `main` `c162892f`, and on the clusters by `ssh`, reading only.
- **F1 · Old Run forms in this PC's work dirs** (a real study's work dir, reading `records/<A>/<E>/<R>/`): 42 Runs in seven forms by their top-level entries: `config logs points points.json run.jsonl` (27); with `log/` too (5); with no `logs/` (3); `config launches logs points points.json` (3, round 60's); one with a stray `points.json.<pid>.<n>.tmp`; one with `log/` and no `run.jsonl`; one `config` alone (planned, never run). 971 MB in all, most of it the library's 6,115 entries. The second registered work dir has no records; the other two registry entries are scratch folders. **Corrected 2026-12-22:** 50 old Runs in ten forms (P12a), the largest of 2,592 points; 30 of them hold pooled points (17,389 links).
- **F2 · The new readers do not refuse an old Run yet** (`grep "Heimdall 2 Run"` finds nothing): design 02 § Old Runs's refusal is unbuilt.
- **F3 · `param`:** the image and checkout as Q1 says; no `apptainer` on its login PATH (the shim finds the runtime itself). **`hpc`:** Slurm 23.11.1, a native Himinbjorg, 3.0 TB free of 22 TB, the checkout as Q3 says.
- **F4 · Round 65 deferred here:** `run --keep|--restat|--redraw` and `sweep_runs` (I-297, V697); `stage sync` (I-296); I-298's `.tmp`. Round 64's I-294 (the overseer plans inside its turn; timed on a large study) and I-295 (two drills that pass without their event, before `hpc`).

## The pickup

Before P0, the implementing session reads round 65's close (Notes, Issues, its decisions) and writes its review's defects into P0a; it re-checks F1–F4 against `overhaul`'s head and `docs --drift`'s list (round 65's P10e2: `forge/scratch/drift-65.txt`), copied into P12b. A finding that changes a gate answer comes back as a question before building.

## The execution map

| Phase | Steps | Verified when | Blocked by | Size |
|---|---|---|---|---|
| P0 defects, loose ends | P0a1 a foreman never misses a message · P0a2 stale text · P0b the name clash (I-289) · P0c the `.tmp` sweep (I-298) | each a test, failing first | the pickup | S, S, S, S |
| P1 what the switch refused | P1a `run --keep`, `--restat`, `--redraw` · P1b `sweep_runs` (Q2) · P1c `stage sync` · P1d the chain ends what it began · P1e a synced Run · P1f P1's failures · P1g spares go last · P1h a foreman without a node · P1i a report only of a whole Run | today's behaviour, tested as today's tests did; the fast suite green | P0 | S, M, S, M, S, S, M, M, S |
| P12 migration, docs, base | P12a the rewrite script and the refusal · P12b the live docs · P12c G25's plan · P12d the base on this PC (L4) | the dry run on copies maps every Run, identities equal; `--drift` empty; `pixi` lock only gains | P1 | M, M, S, S |
| P14 the image (Q1 a) | P14a the relay and the venv · P14b a run inside an image, emulated | the emulated image run ends `done` | P12d | M, S |
| P7 the drills | P7d0 two drills that prove their event (I-295) · P7d2 on `hpc` · P7d3 on `param` | every drill passes on each real Slurm | P14 | S, S, S |
| ⏸ P13 | the review, then the merge, tag and push (L6) | the review's verdict; both suites at the merge commit | all | S |

**Order:** pickup → P0b → P0c → P1a → P1b → P1c (these built) → P0a1 → P0a2 → P1d → P1e → P1f → P1g → P1h → P1i → P12a → P12b → P12c → P12d → P14a → P14b → P7d0 → P7d2 → P7d3 → ⏸ P13.

## How a step is done

As round 65's, after its switch:
- **Where:** code in `~/Github/Heimdall-3` on `overhaul`; this round's files in the main checkout's `.plans/`, committed there by path.
- **Names:** `PY3=~/Himinbjorg/venv3/bin/python` (until P12d, then the base's); `CAP="systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0"`; `LIGHT="$CAP taskset -c 0-5 nice -n 10"`; `T="$LIGHT $PY3 -m pytest -q"`. From the worktree's root, once `pgrep -af pytest` is empty; `HOME` a scratch home in every test (round 65's P10e1).
- **New code:** its test first, failing. A behaviour carried from `heimdall-2-final` is tested by its old test's cases, ported.
- **Checks:** a step runs its own; a phase ends with the fast suite, `lint-imports` and the golden; the slow suite once at P1's and P12's end, alone.
- **After a slow test:** `pgrep -af forge/scratch` finds no test's process.
- **Commits:** one concern each, by path, never `-a`/`-A`, starting `Round 66 <step>:`, ending with the attribution line. Nothing pushed but L3's branch (P7d2) and L6's (P13).
- **The live doc:** `docs/live/overhaul*.md`, updated in the commit that changes what it says, until P12b folds them.
- **After each step:** a line in its phase file's log and in Progress; a decision off the plan also in [Implementation_Notes](Implementation_Notes.md).
- **Main merged in:** at the start if `main` moved; `test_copies` names what to port.
- **On a cluster:** reading by `ssh` is free; writing is in the drills' own worktree and venv (`~/Github/Heimdall-3`, `~/Himinbjorg/venv3` there) and the drills' scratch only; nothing of `~/Github/Heimdall`, `~/Himinbjorg/{machine.toml,base,stack,apps}` or a work dir there is touched.

## The stop rule

As round 65's: a failure outside the step is an Implementation_Issues entry and the step `blocked`; a golden difference blocks the step and its dependants, never fixed by a rewritten golden; anything needing the developer (a download past L3's and L4's, a write to a live file or a real work dir, a rebuild, an identity change, a push past L3's and L6's, a changed host key) is `blocked`, never done; a failed or interrupted test run restores nothing. **P12d** stops with the diff if the dry solve does more than add packages, or downloads past 400 MB (L4 a). **P13** stops for your word before the merge.

## Decision log

| | Decision | Why |
|---|---|---|
| RD11 | Round 66 ends at the merge; round 67 lands it (Q0 a) | real work dirs and two clusters, each its own risk |
| RD12 | The image carried before the merge (Q1 a) | L7 (a) meant `param` keeps running after the merge |
| RD13 | `sweep_runs` built on Slurm's dependencies and a direct chain (Q2 a) | daily use; needs no registry |
| RD14 | The drills last, before the review (A31) | round 64's Q6: they test the finished tree |
| RD15 | The new readers refuse an old Run naming the script (design 02 § Old Runs) | G15 a: no dual reading |
| RD16 | The rewrite script lives in `framework/utilities/rewrite/`, not only `forge/rewrites/` (design 02's place) | `forge/` is not the repo's: a script that writes your records is tested and versioned |
| RD17 | P0a1 before anything else | a launch that hangs for 30 minutes would spoil every drill and long run after it |
| RD18 | The chain's Runs still begin together, and the chain ends what it leaves (P1d) | the queue shows in `runs` from the start, as P1b built it |
| RD20 | A spare steps in by a rule on counts, not one spare a failure | a relaunch and a restarted overseer reach the same state |
| RD19 | P12a maps the retired key instead of the reader accepting it | one reading of each file (G15 a) |

## Not yet specified

- P12d: whether the solve only adds; the download's size (the dry solve).
- P7d3: Slurm 20.11's answers to the staff's `sacct` format and `--signal`, read at P14a on `param`.
- Round 67: [its outline](../67_overhaul_landing/00_Plan.md).

## Always / Never

- **Always:** golden green after every step; a carried behaviour tested by its old cases; every old Run form of F1 in the rewrite's tests; go light and memory-capped.
- **Never:** an identity or seed changed; anything rebuilt (the image included); a live file or real work dir written; a push but L3's branch and L6's merge; `tests/reference/` or `tests/golden/` changed; a cluster's own checkout, base or work dirs written; a host key accepted.

## Progress

- 2026-12-21: written while round 65 ends; Q0–Q4 open.
- 2026-12-22: stage-3 pickup at main `e07ea67e`, overhaul `63a9abc0`; code worktree clean. Developer accepts carrying round 65's missing gates and answers Q0–Q4 all (a). P0a has no review defects to repair; missing review remains a risk. Bounded testing explicitly authorised; no repeated full-suite cycles to chase perfection.
- 2026-12-22: P0b `c0a8babc`, focused/golden 16 passed; P0c cleanup logging `771bf8e4`, initiator/overseer 36 passed. P0c's actual planning time is blocked by the copied old snapshot's retired key, deferred to P12a; no threading guess. P1a `834886a2`, final focused/inherited/golden 106 passed. P1b `fd77a472`, focus 50 passed, named slow 1 passed/14.60s. P1c `49fe9ce1`, focus 130 passed, named emulated slow 1 passed/3.56s, entry/golden 15 passed/29.66s, imports 3 kept. Full fast then slow started once at `49fe9ce1`, detached launcher PID 2969880, `/tmp/heimdall-r66-p1-{fast,slow,gates}.log`, scratch `v3/pytest/r66-p1-{fast,slow}`. No gate result claimed. Code held unchanged during these runs; main-tree recording and read-only next-step research only. P0's broad regression check consolidated into this phase gate under the developer's bounded-testing instruction.
- 2026-12-22, the review of round 65, which read P0b–P1c too: P1's gates at `49fe9ce1`, slow 163 passed, fast 5 failed and 5683 passed, now P1f. P0b, P0c and P1a sound; P1b and P1c each with proven defects (P1d, P1e). P0a filled (I-299, I-301), P12a written again, I-294's timing moved there, Q5 and Q6 asked. Added on the developer's word: P1g (spares) and P1h (a foreman without a node). Q5–Q7 answered (a), Q8 a timeout. `overhaul`'s tip is `7e094092`: Pythia 8.319 listed as `new` (`dfc9731f`, the developer's order; Rivet 4.1.5 already was), the defaults as they were; V708.
- 2026-12-22, building again: P0a1 `651c9c0c`, a foreman hears every message; the hang is a test that failed every time and passes. P0a2 `8911f076`, no stale path left, held by a test. The developer: test efficiently, nothing unrelated to the change. Next: P1d.
- 2026-12-22: P1d `06b222db`, a chain ends what it began. P1e `30bdb401`, a synced Run without its keys, read as ended. Next: P1f.
- 2026-12-22: P1f `4e1447bd`, P1's own five failures. P1g `ff52da10`, spares last and stepping in; `work.db` is schema 2, and design 31's DDL with it. Next: P1h.
- 2026-12-22: P1h `5fd3be90`, a foreman without a node is retired. P1i `2a1f9414`, the report waits for the whole Run. P1's fast suite is running at `d5496dd8`. Next: P12a.
- 2026-12-22: P1 ended, `bc0a85b9`: 5,750 passed, its 2 failures fixed. P12a `67b35e54`, `73424e46`: old Runs refused by name and rewritten by `records_v3.py`, tried whole on copies of both work dirs; the overseer plans in a thread. No real work dir written. Next: P12b.
- 2026-12-22: P12b `e1fb47e7`, the live docs, and a wrong number gone from every Run's `status`, `show` and `points.json`. P12c: [design 33](../../design_plans/33_registry/00_Plan.md) written, R1–R7 for the developer after this round. Next: P12d.
- 2026-12-22: P12d `8eb1a9c5` (`fc970d6d` on `main`): the base has Heimdall's packages, 18 wheels gained and none of its own moved; no app's hash changed. P12's fast suite is running; P14a's test is written. Next: P12's phase end, then P14a.
- 2026-12-22: P14a, P14b, P7d0 built; P7d2: all seven drills pass on `hpc`. P7d3 **open**: `scancel` and `requeue` pass on `param`, `shards` got one foreman. The review's R1–R4 fixed.
- 2026-12-22, **the round's end, ⏸ P13**: `main` merged into `overhaul` (`2da718e2`). Fast suite there, in four parts: 5,880 passed, 6 skipped, 4 failed. One was a defect of P14a's records, fixed `ba4f5ddc` and its group run again; two are timings that passed on a quieter machine; one is the golden's place, 11 passed there. Not run whole again after that fix, which changes a test's list alone. Slow suite at `ba4f5ddc`, alone: 172 passed (31:47). `lint-imports`: 3 contracts kept. Next: the review by another session, of the diff since `6527e402`; then the merge, on the developer's word.
- 2026-12-22, the developer: `shards` on `param` waived, P7d3 closed; the Run needing `--accept` left out; design 33's gate all (a). Left: the review, then the merge on their word.

## The ledger

| Source | Item | Home |
|---|---|---|
| Round 65 | its review's defects: I-299, I-301 | P0a1, P0a2 |
| I-300 | errand files' `parallelism` | P12a, round 67 |
| I-302 · I-303 | the chain · a synced Run | P1d · P1e |
| the developer, 2026-12-22; I-261's lazy spares | spares last, stepping in | P1g |
| the developer, 2026-12-22; I-305 | a foreman that gets no node | P1h |
| the developer, 2026-12-22; I-306 | a report of part of a Run | P1i |
| I-289 | the name clash's message | P0b |
| I-298 | the publish's `.tmp` (A32) | P0c |
| I-294 | the overseer plans in its turn | P12a |
| I-297, V697 | `run --keep`, `--restat`, `--redraw`; `sweep_runs` | P1a, P1b |
| I-296 | `stage sync` · G25's plan · the drills on `hpc` | P1c · P12c · P7d2 |
| I-295 | two drills without their event | P7d0 |
| 07 P12a–c, P13 | rewrite, docs, G25's plan, merge | P12a–c, P13 |
| L3, L4, L6, L7 | drills, base here, merge, image | P7d2, P12d, P13, P14 |
| L5, L8, L9; the clusters' pulls | the landing | round 67 (Q0 a) |
| F2 | the old Run refusal | P12a |
| I-281, I-282, I-288, I-292, I-293 | `peak_rss_mb`, threads, a tool's lines, reproduction of a dealt point, tests under load | not this round (Postponed) |
