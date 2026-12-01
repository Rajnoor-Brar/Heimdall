# Implementation rounds

The config forms' rounds 01–04 closed 2026-11-30 (their records in [Notes](../Notes.md); their design plan in git at that close's parent, `.plans/design_plans/14_config_forms/`). The rounds below are the wrap-up's.

The wrap-up's design plan (approved 2026-11-29, its gate Q1–Q20) left `.plans/` at round 13's close, on the developer's order; it is in git at the close's parent (`.plans/design_plans/13_wrap_up/00_Plan.md`). What still binds the rounds below is here. Each round is written at its pickup, decision-complete from the gate, and reviewed before its close. One round runs at a time.

| Round | Issues | Size | Ask-first inside | Status |
|---|---|---|---|---|
| 13 safety net | I-186, I-164, I-170, I-178, I-129, I-77, I-124, I-183, I-196, I-198, I-199, I-13, I-76 | L | dev tools (Q5) | closed 2026-11-30 ([Notes](../Notes.md)); I-178 open |
| 21 records (built before 14; design plan 15) | I-203, I-197, I-184; the records audit's R1–R21 | L, in 8 phases | none | closed 2026-11-30 ([Notes](../Notes.md)); I-204 held |
| 14 retirements and nits | I-25, I-29, I-30, I-68, I-41, I-139, I-172, I-191, I-193, I-194, I-200 (but Paint's), I-130's note, I-150 | M | work dir 2's card (Q15: yes) | not written |
| 15 session and CLI | I-187, I-188, I-189, I-190, I-132, I-166, I-167, I-160, I-141, I-142, I-105's wording, I-177 (I-197, I-184 and I-203 moved to round 21) | M | none | not written |
| 16 ranking | I-192, I-154, I-156, I-155, I-159, I-169, I-136's notes | M | none | not written |
| 17 plot model | I-200's Paint parts, I-44, I-133, I-185, I-168 | L | none | not written; **to be rewritten without Paint** (round 24: I-162 closed as moot, I-195 and I-148 done; I-168's bars are round 26's) |
| 18 packages | I-50, I-51, I-52 | L | none | not written |
| 19 stack | I-55, I-56, I-58, I-59, I-60, I-61, I-62, I-65, I-57, I-63, I-66, I-88's lock and bootstrap | XL, split at pickup | the downloads move (Q7), MadGraph's interface (Q8), digests (Q6) | not written |
| 20 roots | I-75, I-86 (with the fake runtime) | M | none | not written |

## Design plan 16's rounds (matplotlib only, approved 2026-11-30)

Rounds 22 (stat bars), 23 (the engine) and 24 (Paint retired) closed 2026-12-01; their record in [Notes](../Notes.md). The rest, written 2026-11-30, decision-complete from [design plan 16](../design_plans/16_mpl_only/00_Plan.md)'s gates. What every one of them shares: [mpl_common.md](mpl_common.md). One round at a time, in this order; each built only on the developer's order.

| Round | Design 16 | Size | Ask-first inside | Status |
|---|---|---|---|---|
| [25 mpl native](25_mpl_native/00_Plan.md) | P4 | L | **⏸ at P4.7**: `changed.txt` read | written |
| [26 stats speed](26_stats_speed/00_Plan.md) | P6 § A, § C (items 11, 12) | M | none | written |
| [27 axes](27_axes/00_Plan.md) | P5a (items 1, 5, 7, 8) | M | none | written |
| [28 legend](28_legend/00_Plan.md) | P5b (items 2, 9, 10) | M | none | written |
| [29 sources](29_sources/00_Plan.md) | P5c (item 3) | M | none | written |
| [30 pads](30_pads/00_Plan.md) | P5d (item 6) | M | none | written |
| [31 fits](31_fits/00_Plan.md) | P5e (item 4) | M | iminuit's download (Q11: yes; P5e.0 names it first) | written |
| [32 canonical](32_canonical/00_Plan.md) | catalogue C1–C9 | L | none | written; its assumptions open to correction |
| [33 sweep colours](33_sweep_colours/00_Plan.md) | catalogue R1 | M | none | written; assumptions open |
| [34 landscape](34_landscape/00_Plan.md) | catalogue F1 | M | none | written; assumptions open |
| [35 working](35_working/00_Plan.md) | catalogue F5, H6 | M | none | written; assumptions open |

The wrap-up's rounds 14–20 and these are not interleaved without the developer's word; round 17 may now be rewritten.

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
- **Waiting, by decision:** I-80 on I-82; I-95 and I-96 change the identity, so they stay ideas; I-103 and I-104 are physics set-ups the developer chooses.

## Design plans 17 and 18 (runs control; command groups and the archive), approved 2026-12-01

Ordered by the developer ahead of rounds 25–35, built in the session that wrote them.

| Round | Design | Size | Ask-first inside | Status |
|---|---|---|---|---|
| [36 runs control](36_runs_control/00_Plan.md) | 17 P1–P3 | L | none | built; its review waits |
| [37 command groups](37_command_groups/00_Plan.md) | 18 P1–P2 | L | none | built; its review waits |
