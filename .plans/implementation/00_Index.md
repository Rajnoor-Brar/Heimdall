# Implementation rounds

The config forms' rounds 01–04 closed 2026-11-30 (their records in [Notes](../Notes.md); their design plan in git at that close's parent, `.plans/design_plans/14_config_forms/`). The rounds below are the wrap-up's.

The wrap-up's design plan (approved 2026-11-29, its gate Q1–Q20) left `.plans/` at round 13's close, on the developer's order; it is in git at the close's parent (`.plans/design_plans/13_wrap_up/00_Plan.md`). What still binds the rounds below is here. Each round is written at its pickup, decision-complete from the gate, and reviewed before its close. One round runs at a time.

| Round | Issues | Size | Ask-first inside | Status |
|---|---|---|---|---|
| 13 safety net | I-186, I-164, I-170, I-178, I-129, I-77, I-124, I-183, I-196, I-198, I-199, I-13, I-76 | L | dev tools (Q5) | closed 2026-11-30 ([Notes](../Notes.md)); I-178 open |
| 21 records (built before 14; design plan 15) | I-203, I-197, I-184; the records audit's R1–R21 | L, in 8 phases | none | closed 2026-11-30 ([Notes](../Notes.md)); I-204 held |
| 14 retirements and nits | I-25, I-29, I-30, I-68, I-41, I-139, I-172, I-191, I-193, I-194, I-200 (but Paint's), I-130's note, I-150 | M | work dir 2's card (Q15: yes) | not written |
| 15 session and CLI | I-187, I-188, I-189, I-190, I-132, I-166, I-167, I-160, I-141, I-142, I-105's wording, I-177 (I-197, I-184 and I-203 moved to round 21) | M | none | not written |
| 16 ranking | I-154, I-159, I-169, I-136's notes | M | none | not written; I-155, I-156, I-192 closed by round 42 |
| 17 plot model | I-200's Paint parts, I-133, I-185, I-168 | L | none | not written; **to be rewritten without Paint** (round 24: I-162 closed as moot, I-195 and I-148 done; I-168's bars are round 26's) |
| 18 packages | I-50, I-51, I-52 | L | none | not written |
| 19 stack | I-55, I-56, I-58, I-59, I-62, I-65, I-57, I-63, I-66, I-88's lock and bootstrap | XL, split at pickup | the downloads move (Q7), MadGraph's interface (Q8), digests (Q6) | not written |
| 20 roots | I-75 (I-86 built by round 46) | M | none | not written |

## Design plan 16's rounds (matplotlib only, approved 2026-11-30)

Rounds 22–24 closed 2026-12-01 and rounds 25–35 on 2026-12-02; their records in [Notes](../Notes.md). The rounds, `mpl_common.md` and design plan 16 are in git at the close commit's parent. The wrap-up's rounds 14–20 are not interleaved with others without the developer's word; round 17 may now be rewritten.

## The gate's answers that still bind (2026-11-29)

Every answer took the recommendation.

| Q | Asked | Answer |
|---|---|---|
| Q1 | ideas | build I-141, I-142, I-105's `--plan` wording, I-177 in round 15; I-175, I-176 dropped; the other ideas stay ideas |
| Q2 | reviews | each round is reviewed by a fresh session from a brief in its folder, unless the developer orders otherwise |
| Q6 | digests | versioned: an old-version stamp reads as current, so nothing rebuilds until rebuilt for another reason |
| Q7 | downloads | both: `forge/downloads/` renamed to `~/Himinbjorg/downloads/` (the old place read for a release); Geant4's data through the downloader from the files on disk |
| Q8 | MadGraph | I-66 in round 19, its download named first, built detached and light |
| Q9 | scoring | I-136's rules all accepted as decision notes; `area` kept |
| Q10 | reference | a cell's reference is its object's path plus its file's sha256, a column of a format-4 table; the label rule kept for older tables |
| Q11 | thresholds | "bad" is the 95th percentile of a metric for a true curve under its own errors, by toys; the target in the registry's `why` |
| Q12 | merges | the `merge` post tool retired, `plotmerge` → `bundle` (superseded 2026-11-30: a bundle is a quantity's group of values, V452, so `plotmerge` keeps another name, I-133), the `merged` figure a set; old names refused with the new one in the hint |
| Q13 | `only`'s log (`fill_only` from round 02) | kept in `records/<A>/<E>/<R>/` as built; a decision note in round 14 |
| Q14 | bar formats | both kept; parallel bar graphs, one figure a layout, fonts once; PNGs byte for byte |
| Q15 | work dir 2 | yes, in round 14: the card backed up, its `= 0` line deleted, every configuration `--plan`ned |
| Q17 | compares | once a job: a queued sweep's last member draws it; `plot-stage.md:50` corrected (I-189) |
| Q19 | `cluster --plan` | writes nothing; prints each script and the sbatch lines (I-187) |
| Q20 | an old `tag` file | refused when read, and `tag` as a label key, naming the file; no work dir holds one (I-194) |

**The second gate's assumptions that stand** (correct any): a queue lock per user (I-197); below a row's width the live view drops the bar, then the rate, and never wraps (I-190); a style bound has one source both backends and `check` read (I-195).

**Assumptions for every wrap-up round:** nothing is pushed; nothing rebuilds App_Pythia, App_yd2rt, a module program or a Rivet plugin, or changes what an identity or seed hashes (Paint may be rebuilt in round 17); `tests/reference/` is unchanged; no work dir is written but work dir 2's card (Q15); each round runs with implementation autonomy and stops at its end for its review; a stale claim in an issue is corrected at its round; builds and suites go light, a long build detached.

## Not a round's

- **The developer's hands:** I-07 (detach, watch, ssh, `--resume-queue` after a real reboot), I-131 (TAB completion on the lab PC and the cluster), I-88's GL viewers; I-82 (the Mac), I-85 (a real Apptainer image), I-87 (a real Slurm); I-180, I-181, I-182 (work dirs 1 and 2); Notes' list of scratch and backups to delete.
- **Waiting, by decision:** I-95 and I-96 change the identity, so they stay ideas; I-103 and I-104 are physics set-ups the developer chooses.

## Design plans 17 and 18 (runs control; command groups and the archive)

Rounds 36 and 37 closed 2026-12-02 (their record in [Notes](../Notes.md)); their folders are in git at that close's parent.

## Rounds 38–58 (designs 19–28, the concurrency audit, the developer's requests)

Every round of designs 19, 20, 22, 23, 25–28, the concurrency audit's round 45 and the developer's requests (rounds 47, 48, 53, 55, 56) is closed: rounds 38–39 on 2026-12-05, 41 on 2026-12-05, 42 on 2026-12-06, 47 (fills) on 2026-12-06, 44 and 47 (Slurm watch) on 2026-12-08, 50 and 43 on 2026-12-12, and rounds 40, 45, 46, 48, 49, 51, 52, 53, 54, 55, 56, 57 and 58 on 2026-12-13, reviewed together at `1c866840`. Their records are in [Notes](../Notes.md#rounds); their folders, design plans 19–28 and the audits cluster, concurrency, shards, stats and data in code are in git at the close commit's parent. What they left open is I-251 to I-266 and the lines added to I-55, I-57, I-82, I-178, I-207, I-209, I-237 and I-248 in [Issues](../Issues.md).

## Design 31's rounds (the overhaul)

[Design 31](../design_plans/31_overhaul/00_Plan.md), approved 2026-12-19, is built in seven rounds (round 64's Q1 a, round 66's Q0 a) on the branch `overhaul` in the worktree `~/Github/Heimdall-3`, one at a time, each reviewed by another session before the next. Each round after 61 is written at its pickup from (round 65 beside round 64 and round 66 outlined, on the developer's word of 2026-12-20, each re-verified at its pickup) [07](../design_plans/31_overhaul/07_Phases.md), re-verified against the code then. Every question that could be asked in advance is in round 61's gate (RQ1–RQ7, L1–L9); a later round asks only what its own findings raise.

| Round | Design 07's steps | Ends at | Ask-first inside | Status |
|---|---|---|---|---|
| 61 the ground | P0–P4, P11, re-cut: worktree, venv3, skeleton, golden planning modules copied, the task graph, `work.db`, the initiator's steps 1–6, logstreams, `recipes/` | both old suites and `tests3` green | RQ1 (the venv's download, about 70 MB), answered (a) | closed 2026-12-19 ([Notes](../Notes.md)): `overhaul` `9f228ae1`…`8ad17371`, `45b228ac`, not pushed; its defects I-275–I-277 go to round 62's P0 |
| 62 the staff, direct | P5 (worker), P6 (overseer, foreman, states, asks, the Demo end to end), P8 (progress, ETA); the initiator's steps 7–8; `heimdall stage` | ⏸ M1: a real direct study on a copy of a work dir | RQ6, answered (a): the developer's named work dir, a Pythia errand | closed 2026-12-19 ([Notes](../Notes.md)): `overhaul` `47970391`…`11be8398`, `d35d41a8`, not pushed; M1 every point equal; its defect I-278 and issues I-279, I-280 go to round 63's P0 |
| 63 Slurm and the app | P7a–c (submission, keys, loss), P9 (watcher, app) | ⏸ M2: you use the app on a live run | RQ7 | closed 2026-12-20 ([Notes](../Notes.md)): `overhaul` `13d07318`…`b40c0201`, `99083143`, `main` `d4f3bcae`, `d25786ed`, not pushed; M2 on your word; its defects I-283, I-284 go to round 64's P0 |
| 64 plots, stages, readers, drills | P7d (drills), P10a–c (readers, painter and plots), the late stages; round 63's defects and `main`'s failing tests | both suites green; the drills on the emulated Slurm | L1–L2, answered (a) | closed 2026-12-21 ([Notes](../Notes.md)): `overhaul` `133957c5`…`c2e2dc63`, `efc49c70`, `main` P0d's six, not pushed; its defects I-290, I-291 go to round 65's P0 |
| 65 the rest moved, the switch | P10d–e (documents, reports, offices, schemas, standard, `make`; the switch) | both suites green on the new tree | none | closed 2026-12-22 ([Notes](../Notes.md)): `overhaul` `f1ffff21`…`63a9abc0`, not pushed; its defects I-299, I-301 go to round 66's P0a |
| 66 the gaps, migration, the drills | round 65's defects; I-289; `run --keep/--restat/--redraw`, `sweep_runs`, `stage sync`; spares last, foremen given up; P12 (the rewrite script, live docs, G25's plan, the base here); the image on `param`; the drills on `hpc` and `param` | both suites green; the drills on both clusters | L3, L4, L6, L7 answered (a) | closed 2026-12-22 ([Notes](../Notes.md)): `overhaul` `c0a8babc`…`d6744777`, pushed for the clusters; its merge (P13) and its defects I-307 to I-310 go to round 67's P0 |
| [67 the landing](67_overhaul_landing/00_Plan.md) | I-307 to I-310; the merge (L6); your errand files brought over, old Runs left (Q6); `hpc` and `param` pulled and installed; L8 the crystallise; every open issue against the new tree; L9 the clean-up | the clean-up | L4, L5, L6, L8, L9 answered (a) | written in full 2026-12-22; Q1–Q6 answered, Q7 and Q8 proposed; next, on your order |
| 68 the app, from the prototype | [design 34](../design_plans/34_app/00_Plan.md) | ⏸ U2: you use all of it | U1–U6 | its design written 2026-12-22, ahead of design 33 on the developer's word; its gate open; not written |
| 69 the launches' registry and queue | [design 33](../design_plans/33_registry/00_Plan.md) | two launches never share a CPU by accident; a queue of launches | none: its R1–R7 answered (a) | proposed (round 67's Q8); not written |

