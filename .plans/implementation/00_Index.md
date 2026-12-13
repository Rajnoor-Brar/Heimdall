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
| 17 plot model | I-200's Paint parts, I-44, I-133, I-185, I-168 | L | none | not written; **to be rewritten without Paint** (round 24: I-162 closed as moot, I-195 and I-148 done; I-168's bars are round 26's) |
| 18 packages | I-50, I-51, I-52 | L | none | not written |
| 19 stack | I-55, I-56, I-58, I-59, I-60, I-61, I-62, I-65, I-57, I-63, I-66, I-88's lock and bootstrap | XL, split at pickup | the downloads move (Q7), MadGraph's interface (Q8), digests (Q6) | not written |
| 20 roots | I-75, I-86 (with the fake runtime) | M | none | not written |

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
- **Waiting, by decision:** I-80 on I-82; I-95 and I-96 change the identity, so they stay ideas; I-103 and I-104 are physics set-ups the developer chooses.

## Design plans 17 and 18 (runs control; command groups and the archive)

Rounds 36 and 37 closed 2026-12-02 (their record in [Notes](../Notes.md)); their folders are in git at that close's parent.

## Design plan 19's rounds (clusters and sites, approved 2026-12-02)

| Round | Phase of design 19 | Size | Ask-first inside | Status |
|---|---|---|---|---|
| 38 the cluster, safe on `hpc` | P1 | L (hours of build on `hpc`) | the downloads and the build on `hpc` (gate 2: yes); a pause before P6 | closed 2026-12-05 ([Notes](../Notes.md)); its folder in git at the close's parent |
| 39 a site's role | ahead of P2 (audit A5) | M | the build on `hpc` | closed 2026-12-05 ([Notes](../Notes.md)), with round 38 |
| 46 sites and shards | P2–P5, with design 22 | XL | see its row below | written 2026-12-05 |

The wrap-up's round 20 (I-75, I-86) overlaps design 19's P3: I-86 is built there, and round 20 keeps I-75 alone.

## Design plan 20's rounds (statistics decoupled, approved 2026-12-04)

Each round is written when the one before it closes (design 20's R5); the design's round files keep the whole in view.

| Round | Design | Size | Ask-first inside | Status |
|---|---|---|---|---|
| [40 legend names and quantity labels](40_legend/00_Plan.md) | [R40](../design_plans/20_stats/R40_legend.md) | M, 5 phases | none | built 2026-12-04 (`bb588d2`…`ebbc4e6`), to review |
| 41 drawing and looks | [R41](../design_plans/20_stats/R41_drawing.md) | L, 6 phases | none known (no download, no rebuild) | closed 2026-12-05: built (`791b0e7`…`3044fe5`), reviewed (three defects, fixed by round 42's P0); its record in [Notes](../Notes.md#round-41-drawing-and-looks-2026-12-04-to-05-stages-3-to-5) |
| 42 stats' numbers | [R42](../design_plans/20_stats/R42_stats.md) phases 1–4; round 41's defects (P0) | L, 7 phases | the packages (authorised if the dry solve moves nothing, X2) | closed 2026-12-06: built (`b49164b`…`e18812d`), reviewed (three defects, fixed by round 44's P0); its record in [Notes](../Notes.md#round-42-stats-numbers-2026-12-05-to-06-stages-3-to-5) |
| 44 stats' views | [R42](../design_plans/20_stats/R42_stats.md) phase 5 and round 42's S-16; round 42's defects, rounds 42 and 47 closed (P0) | L, 7 phases | the packages (round 42's X2, on a clean dry solve) | closed 2026-12-08: built (`b8b87e8`…`5b3a3df`), quick-reviewed (no defect against the plan; its summary defect fixed by round 50's P0.1); its record in [Notes](../Notes.md#round-44-stats-views-2026-12-05-to-08-stages-3-to-5) |
| 50 stats on the plot side | [R42](../design_plans/20_stats/R42_stats.md) phases 6–7 (Y3, called 48 then); round 44's summary defect, rounds 44 and 47 (Slurm watch) closed (P0) | L, 8 phases | the rewrite script's real run (Z1: dropped, its dry runs found no old form) | closed 2026-12-12: built (`c7246de`…`b64d9aa`), quick-reviewed (no defect against the plan); its record in [Notes](../Notes.md#round-50-stats-on-the-plot-side-2026-12-08-to-12-stages-3-to-5) |
| 43 documents: the engine and the summary | [R43](../design_plans/20_stats/R43_documents.md) E-1 to E-5, E-4b (W1, W2); round 50 closed (P0) | L, 8 phases | Heimdall's own TeX Live's download (P6.1 ⏸) | closed 2026-12-12: built (`191385b`…`a6d15c7`), reviewed (no defect against the plan); its record in [Notes](../Notes.md#round-43-documents-the-engine-and-the-summary-2026-12-12-stages-3-to-5) |
| [57 documents: the report, the gallery, the explorer](57_report_explorer/00_Plan.md) | [R43](../design_plans/20_stats/R43_documents.md) E-6 to E-8 (W1, U1), [R42](../design_plans/20_stats/R42_stats.md) A14; round 43 closed (P0) | L+, 9 phases | the rewrite script's real run (U2, asked at P8.3) | built 2026-12-12 (`bac5fb32`…`49f0cf1e`); waiting for review |

## The concurrency audit's round

| Round | Source | Size | Ask-first inside | Status |
|---|---|---|---|---|
| [45 concurrency](45_concurrency/00_Plan.md) | [audit concurrency](../audits/concurrency/00_Index.md) K1, K7, K2, K3, K4; `core_weight` | M, 5 phases | none (gate answered 2026-12-05; no identity moves) | built 2026-12-06 (`f9d026ab`…`5807d311`), suites 2026-12-13 at `1c884bdf`; waiting for review |

## Designs 19 (P2–P5) and 22's round

| Round | Source | Size | Ask-first inside | Status |
|---|---|---|---|---|
| [46 sites and shards](46_sites_shards/00_Plan.md) | [design 19](../design_plans/19_cluster/00_Plan.md) P2–P5, [design 22](../design_plans/22_shards/00_Plan.md) P0–P6 | XL, 14 phases | settled at its gate X1–X7: the identity change of combined points (22 item 1), the downloads and the image (19 gate 2), the key and `hpc`'s setup (19 gate 3), one push of `main` | built 2026-12-06 to 07; P8.2, P9.4 done on `hpc` 2026-12-13; waiting for review |

## The developer's requests

| Round | Source | Size | Ask-first inside | Status |
|---|---|---|---|---|
| 47 watching a Slurm submission | [design 24](../design_plans/00_Index.md), approved 2026-12-07 | M, 7 phases | none | closed 2026-12-08: built (`282aa57`…`a54ea0c`), quick-reviewed (no defect); its record in [Notes](../Notes.md#round-47-watching-a-slurm-submission-2026-12-07-to-08-stages-3-to-5) |
| 47 fills and hatching | the developer's request, 2026-12-05 (G1–G4) | S, 3 phases | none | closed 2026-12-06: built (`53ac04c`), reviewed (no defect); its record in [Notes](../Notes.md#round-47-fills-and-hatching-2026-12-05-to-06-stages-3-to-5) |
| [49 plot inputs, chain scopes](49_plot_inputs/00_Plan.md) | [design 23](../design_plans/23_plot_inputs_scopes/00_Plan.md), approved 2026-12-07 | M, 5 phases | none | built 2026-12-07 (`666354a`…`81d224f`), waiting for review |
| [51 plot input formats](51_plot_formats/00_Plan.md) | [design 25](../design_plans/25_plot_formats/00_Plan.md), approved 2026-12-08 | M, 5 phases | none | built 2026-12-08 (`011bb8a`…`cd0c328`), suites 2026-12-13; I1–I4 for the developer; waiting for review |
| [52 the stats views layout](52_view_layout/00_Plan.md) | [design 26](../design_plans/26_view_layout/00_Plan.md), approved 2026-12-08 | M, 6 phases | none | built 2026-12-08 to 09, the duets' contour 2026-12-13 (`41d771b0`); waiting for review |
| [53 the statistics folder](53_stats_folders/00_Plan.md) | the developer's request, 2026-12-08 (D1–D3) | S, 4 phases | none | built 2026-12-08 (`01e387c`, `2a3e143a`); waiting for review |
| [48 the image's host](48_image_host/00_Plan.md) | the developer's request, 2026-12-07 | S, 4 phases | none | built 2026-12-07 (`f9bad7b`); P3 by round 54 P7's pull, 2026-12-13; waiting for review |
| [54 spare shards](54_spare_shards/00_Plan.md) | [design 27](../design_plans/27_spare_shards/00_Plan.md) | M, 7 phases | the push (done), hpc's configs (P7, the developer's yes 2026-12-13) | built 2026-12-08 (`8cca4b2c`…`37bc601f`); P7 planned on hpc 2026-12-13; waiting for review |
| [55 pareto over category pairs](55_pareto_pairs/Plan.md) | the developer's request, 2026-12-09 | S | none | built (`472ff85a`); waiting for review |
| [56 a file's texts placed](56_file_native/Plan.md) | the developer's request, 2026-12-09 | S | none | built (`472ff85a`), its stable page `00f83398`; waiting for review |
| [58 one recipe system, one installer](58_recipes/00_Plan.md) | [design 28](../design_plans/28_recipes/00_Plan.md), approved 2026-12-12 | XL, 8 phases (P0, P1, P2, P4, P3, P5, P6, P7) | none inside: no build, no rebuild, nothing written in Himinbjorg; the lab PC's LHAPDF rebuild and the Mac's are the developer's after it | built 2026-12-12 to 13; waiting for review |
