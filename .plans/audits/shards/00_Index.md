# Audit · shards, combine and the Slurm names (round 46 P0, design 22 P0) · ripe to clear once round 46 closes

Stage 1, read only, at `5807d31` (after round 45). What design 22 (shards) and design 19's P2 (workers) reshape, file by file: every place a combined group, today's `shards`, `[cluster]`, `heimdall cluster` or `HEIMDALL_MACHINE` is meant.

## The sweep

```
git grep -n -E "combine|COMBINED|MERGE_TAG|shards|\.shard\b|\[cluster|heimdall cluster|HEIMDALL_MACHINE" -- framework tests docs
```

At `5807d31`: **833 lines in 169 files.** Each file is in the table below, with its kinds, the phase of round 46 that changes it, and its lines. The findings files say what each code touch point assumes and the test that fails on today's code once its phase builds.

Kinds: **G** a combined group (`combine`, `COMBINED`, `MERGE_TAG`); **C** today's `shards` (to be `copies`, P1.1) or an interface's `.shard`; **S** `[cluster]` or `heimdall cluster` (P1.2, P5); **M** `HEIMDALL_MACHINE` (P1.3). A docs or test line follows its code's phase: docs are rewritten in that phase's live doc and at crystallising, tests with the step that changes what they check.

| Area | File |
|---|---|
| [combine](01_combine.md) | the combine stage, its planning, running, records and every reader of a group's folder |
| [copies](02_copies.md) | today's `shards = K` and `Interface.shard` |
| [identity and library](03_identity_library.md) | what a combined point and a shard hash; seeds; the library |
| [slurm](04_slurm.md) | `[cluster]`, `heimdall cluster`, the array, `jobs.toml`, `cpus`, the three `squeue` parsers |
| [machine variable](05_machine_variable.md) | `HEIMDALL_MACHINE` |
| [cores](06_cores.md) | shards as the unit of scheduling: round 45's `demand`, `cluster.cpus`, the live cap |

## Every file of the sweep

| File | Lines | Kinds | Phase | Where |
|---|---|---|---|---|
| `docs/MAP.md` | 9 | CGS | P1.1, P3, P4, P6, P1.2, P5 | 25, 61, 72, 77, 87, 114, 126, 149, 150 |
| `docs/client/CONTEXT.md` | 5 | GMS | P3, P4, P6, P1.3, P1.2, P5 | 43, 66, 76, 148, 165 |
| `docs/live/cluster-hpc-proven.md` | 3 | GS | P3, P4, P6, P1.2, P5 | 3, 24, 28 |
| `docs/live/cluster-hpc.md` | 12 | S | P1.2, P5 | 3, 11, 12, 13, 15, 18, 19, 23, 30, 34, 41, 47 |
| `docs/live/concurrency.md` | 3 | CS | P1.1, P1.2, P5 | 14, 18, 36 |
| `docs/live/seeds-library.md` | 1 | G | P3, P4, P6 | 14 |
| `docs/live/site-role.md` | 7 | S | P1.2, P5 | 12, 13, 14, 15, 26, 31, 33 |
| `docs/live/stats-sets.md` | 1 | G | P3, P4, P6 | 21 |
| `docs/reference/commands.md` | 3 | GS | P3, P4, P6, P1.2, P5 | 32, 36, 151 |
| `docs/reference/keys.md` | 4 | CG | P1.1, P3, P4, P6 | 29, 38, 61, 101 |
| `docs/reference/settings/cluster.md` | 7 | CGS | P1.1, P3, P4, P6, P1.2, P5 | 3, 10, 20, 84, 140, 148, 156 |
| `docs/reference/settings/errand.md` | 8 | GS | P3, P4, P6, P1.2, P5 | 28, 64, 150, 152, 218, 268, 424, 494 |
| `docs/reference/settings/plot.md` | 5 | G | P3, P4, P6 | 30, 375, 508, 604, 970 |
| `docs/reference/settings/stack.md` | 1 | M | P1.3 | 20 |
| `docs/reference/settings/tools.md` | 2 | C | P1.1 | 12, 150 |
| `docs/stable/design/decisions/architecture.md` | 1 | M | P1.3 | 36 |
| `docs/stable/design/decisions/chain.md` | 2 | C | P1.1 | 3, 15 |
| `docs/stable/design/decisions/identity.md` | 1 | S | P1.2, P5 | 31 |
| `docs/stable/design/decisions/quantities.md` | 1 | G | P3, P4, P6 | 11 |
| `docs/stable/design/decisions/run.md` | 1 | G | P3, P4, P6 | 24 |
| `docs/stable/design/decisions/stack.md` | 1 | S | P1.2, P5 | 15 |
| `docs/stable/design/glossary.md` | 1 | M | P1.3 | 13 |
| `docs/stable/design/principles.md` | 1 | G | P3, P4, P6 | 12 |
| `docs/stable/guide/errand-file.md` | 3 | CS | P1.1, P1.2, P5 | 9, 104, 109 |
| `docs/stable/guide/housekeeping.md` | 1 | S | P1.2, P5 | 26 |
| `docs/stable/guide/outputs.md` | 4 | CGS | P1.1, P3, P4, P6, P1.2, P5 | 20, 24, 29, 53 |
| `docs/stable/guide/paths.md` | 1 | G | P3, P4, P6 | 74 |
| `docs/stable/guide/plots-curves.md` | 1 | G | P3, P4, P6 | 47 |
| `docs/stable/guide/plots-figures.md` | 1 | G | P3, P4, P6 | 54 |
| `docs/stable/guide/plots-sets.md` | 1 | G | P3, P4, P6 | 74 |
| `docs/stable/guide/plots.md` | 1 | G | P3, P4, P6 | 36 |
| `docs/stable/guide/ranking.md` | 1 | G | P3, P4, P6 | 32 |
| `docs/stable/guide/scale.md` | 14 | CGS | P1.1, P3, P4, P6, P1.2, P5 | 3, 18, 21, 40, 47, 91, 94, 101, 106, 111, 112, 113 … |
| `docs/stable/guide/sweeps.md` | 1 | G | P3, P4, P6 | 38 |
| `docs/stable/guide/validation.md` | 1 | G | P3, P4, P6 | 26 |
| `docs/stable/guide/watching.md` | 2 | CG | P1.1, P3, P4, P6 | 18, 38 |
| `docs/stable/internals/connections.md` | 3 | C | P1.1 | 39, 42, 45 |
| `docs/stable/internals/cxx-kits.md` | 2 | CG | P1.1, P3, P4, P6 | 61, 67 |
| `docs/stable/internals/data-model.md` | 1 | G | P3, P4, P6 | 12 |
| `docs/stable/internals/identity.md` | 1 | G | P3, P4, P6 | 43 |
| `docs/stable/internals/layout.md` | 2 | MS | P1.3, P1.2, P5 | 9, 58 |
| `docs/stable/internals/live-runs.md` | 1 | G | P3, P4, P6 | 30 |
| `docs/stable/internals/run-flow.md` | 6 | GS | P3, P4, P6, P1.2, P5 | 3, 25, 37, 46, 76, 80 |
| `docs/stable/internals/runner.md` | 3 | GS | P3, P4, P6, P1.2, P5 | 52, 54, 82 |
| `docs/stable/internals/stages.md` | 1 | G | P3, P4, P6 | 9 |
| `docs/stable/internals/testing.md` | 2 | M | P1.3 | 11, 33 |
| `docs/stable/internals/tool-contract.md` | 2 | CG | P1.1, P3, P4, P6 | 53, 64 |
| `docs/stable/setup/cluster.md` | 3 | S | P1.2, P5 | 14, 16, 22 |
| `docs/stable/setup/environment.md` | 1 | M | P1.3 | 45 |
| `docs/stable/setup/fresh-machine.md` | 2 | MS | P1.3, P1.2, P5 | 13, 28 |
| `docs/stable/setup/stack.md` | 1 | S | P1.2, P5 | 30 |
| `docs/stable/start/everyday.md` | 1 | G | P3, P4, P6 | 46 |
| `docs/stable/start/model.md` | 3 | GM | P3, P4, P6, P1.3 | 29, 52, 62 |
| `docs/stable/tools/merge.md` | 2 | CG | P1.1, P3, P4, P6 | 3, 16 |
| `docs/stable/tools/overview.md` | 1 | C | P1.1 | 16 |
| `docs/stable/tools/pythia.md` | 2 | CG | P1.1, P3, P4, P6 | 29, 31 |
| `docs/stable/tools/rivet.md` | 5 | C | P1.1 | 3, 25, 29, 32, 34 |
| `docs/stable/tools/sherpa.md` | 1 | G | P3, P4, P6 | 39 |
| `framework/bin/heimdall` | 1 | M | P1.3 | 11 |
| `framework/plot/figures/curves.py` | 1 | G | P3, P4, P6 | 6 |
| `framework/runner/cli.py` | 12 | S | P1.2, P5 | 106, 112, 124, 125, 127, 140, 146, 147, 150, 182, 193, 207 |
| `framework/runner/cli_parse.py` | 2 | S | P1.2, P5 | 142, 561 |
| `framework/runner/cli_runs.py` | 5 | S | P1.2, P5 | 38, 329, 330, 383, 384 |
| `framework/runner/cluster.py` | 30 | GS | P3, P4, P6, P1.2, P5 | 1, 8, 11, 17, 75, 79, 81, 84, 85, 91, 117, 126 … |
| `framework/runner/cluster_probe.py` | 7 | S | P1.2, P5 | 1, 14, 38, 41, 206, 215, 217 |
| `framework/runner/config.py` | 14 | CGS | P1.1, P3, P4, P6, P1.2, P5 | 194, 308, 333, 393, 421, 438, 466, 468, 470, 471, 472, 474 … |
| `framework/runner/config_check.py` | 4 | S | P1.2, P5 | 1, 66, 71, 82 |
| `framework/runner/config_model.py` | 6 | CGS | P1.1, P3, P4, P6, P1.2, P5 | 185, 189, 233, 276, 287, 289 |
| `framework/runner/configure.py` | 2 | G | P3, P4, P6 | 85, 88 |
| `framework/runner/docs.py` | 2 | S | P1.2, P5 | 138, 139 |
| `framework/runner/execute.py` | 4 | CG | P1.1, P3, P4, P6 | 34, 326, 709, 811 |
| `framework/runner/execute_prelim.py` | 1 | C | P1.1 | 142 |
| `framework/runner/house_clean.py` | 3 | G | P3, P4, P6 | 21, 27, 108 |
| `framework/runner/house_explain.py` | 3 | CS | P1.1, P1.2, P5 | 92, 148, 259 |
| `framework/runner/house_status.py` | 4 | GS | P3, P4, P6, P1.2, P5 | 372, 716, 751, 761 |
| `framework/runner/image.py` | 1 | S | P1.2, P5 | 7 |
| `framework/runner/knowledge.py` | 1 | S | P1.2, P5 | 207 |
| `framework/runner/paths.py` | 9 | CMS | P1.1, P1.3, P1.2, P5 | 7, 76, 77, 92, 99, 413, 414, 419, 440 |
| `framework/runner/plot_checks.py` | 7 | G | P3, P4, P6 | 182, 185, 186, 195, 249, 332, 369 |
| `framework/runner/plot_data.py` | 8 | CG | P1.1, P3, P4, P6 | 143, 157, 183, 185, 186, 193, 195, 237 |
| `framework/runner/plot_pages.py` | 4 | G | P3, P4, P6 | 161, 208, 238, 306 |
| `framework/runner/plotdoc.py` | 8 | G | P3, P4, P6 | 7, 10, 59, 542, 543, 564, 572, 736 |
| `framework/runner/post.py` | 25 | CG | P1.1, P3, P4, P6 | 18, 19, 34, 35, 43, 134, 150, 153, 155, 160, 163, 165 … |
| `framework/runner/record.py` | 8 | CG | P1.1, P3, P4, P6 | 278, 279, 280, 510, 511, 512, 559, 622 |
| `framework/runner/record_snapshot.py` | 5 | G | P3, P4, P6 | 52, 122, 133, 141, 153 |
| `framework/runner/runs_recorder.py` | 1 | G | P3, P4, P6 | 19 |
| `framework/runner/schema.py` | 3 | S | P1.2, P5 | 136, 277, 292 |
| `framework/runner/session.py` | 5 | GS | P3, P4, P6, P1.2, P5 | 76, 269, 408, 417, 422 |
| `framework/runner/session_jobs.py` | 1 | S | P1.2, P5 | 47 |
| `framework/runner/session_plan.py` | 11 | CGS | P1.1, P3, P4, P6, P1.2, P5 | 39, 83, 153, 157, 268, 300, 346, 347, 348, 357, 359 |
| `framework/runner/shellrc.py` | 3 | M | P1.3 | 38, 39, 47 |
| `framework/runner/site.py` | 11 | S | P1.2, P5 | 5, 7, 26, 28, 52, 54, 64, 70, 71, 100, 124 |
| `framework/runner/stages.py` | 13 | G | P3, P4, P6 | 26, 82, 90, 120, 127, 129, 131, 132, 135, 136, 157, 223 … |
| `framework/runner/sweep.py` | 2 | GS | P3, P4, P6, P1.2, P5 | 25, 126 |
| `framework/runner/sweep_sets.py` | 14 | G | P3, P4, P6 | 117, 119, 145, 346, 347, 357, 358, 498, 854, 856, 869, 870 … |
| `framework/runner/tools.py` | 15 | CG | P1.1, P3, P4, P6 | 5, 79, 80, 96, 138, 140, 147, 158, 176, 179, 190, 191 … |
| `framework/runner/tools_argv.py` | 8 | G | P3, P4, P6 | 145, 236, 238, 304, 395, 407, 418, 420 |
| `framework/runner/tools_cards.py` | 8 | G | P3, P4, P6 | 2, 85, 86, 89, 90, 91, 95, 97 |
| `framework/runner/tools_check.py` | 5 | G | P3, P4, P6 | 31, 39, 44, 55, 110 |
| `framework/runner/tools_folders.py` | 1 | G | P3, P4, P6 | 26 |
| `framework/runner/tools_point.py` | 3 | G | P3, P4, P6 | 59, 168, 213 |
| `framework/runner/watch.py` | 1 | G | P3, P4, P6 | 394 |
| `framework/runner/watch_reducer.py` | 3 | G | P3, P4, P6 | 137, 138, 188 |
| `framework/schema/run.schema.json` | 39 | CGS | P1.1, P3, P4, P6, P1.2, P5 | 14, 128, 134, 144, 204, 395, 437, 476, 592, 698, 804, 910 … |
| `framework/schema/run.toml` | 46 | CGS | P1.1, P3, P4, P6, P1.2, P5 | 30, 52, 181, 182, 184, 187, 256, 391, 414, 469, 471, 688 … |
| `framework/stats/merge.py` | 1 | G | P3, P4, P6 | 7 |
| `framework/templates/work/heimdall.toml` | 4 | S | P1.2, P5 | 3, 10, 11, 13 |
| `framework/tools/merge/tool.toml` | 1 | G | P3, P4, P6 | 24 |
| `framework/tools/rivet/tool.toml` | 1 | C | P1.1 | 36 |
| `tests/conftest.py` | 3 | M | P1.3 | 15, 41, 87 |
| `tests/fixtures/work/configs/Demo/inproc_jets.toml` | 1 | C | P1.1 | 23 |
| `tests/fixtures/work/configs/Demo/inproc_validation.toml` | 1 | C | P1.1 | 22 |
| `tests/fixtures/work/configs/Demo/jets.toml` | 3 | C | P1.1 | 25, 109, 110 |
| `tests/fixtures/work/configs/Demo/seed_sweep.toml` | 5 | CG | P1.1, P3, P4, P6 | 2, 15, 27, 33, 48 |
| `tests/fixtures/work/modules/Demo/Inproc/Stamp.hh` | 1 | G | P3, P4, P6 | 3 |
| `tests/fixtures/work/modules/Demo/Rivet/photo_eic.cc` | 1 | G | P3, P4, P6 | 86 |
| `tests/golden/identity_parts.json` | 88 | C | P1.1 | 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104 … |
| `tests/integration/test_cluster_emulated.py` | 3 | GS | P3, P4, P6, P1.2, P5 | 1, 50, 62 |
| `tests/integration/test_gates_combine.py` | 3 | G | P3, P4, P6 | 1, 29, 69 |
| `tests/integration/test_gates_p1.py` | 5 | G | P3, P4, P6 | 5, 6, 9, 75, 97 |
| `tests/integration/test_gates_shards.py` | 8 | C | P1.1 | 26, 57, 66, 69, 70, 71, 81, 82 |
| `tests/integration/test_library_share.py` | 2 | G | P3, P4, P6 | 29, 179 |
| `tests/integration/test_modules_p4.py` | 1 | C | P1.1 | 65 |
| `tests/integration/test_plot_stage.py` | 2 | G | P3, P4, P6 | 1441, 1443 |
| `tests/integration/test_read_only_root.py` | 1 | M | P1.3 | 34 |
| `tests/reference/legacy_run/plugin/photo_eic.cc` | 1 | G | P3, P4, P6 | 77 |
| `tests/runner/helpers.py` | 1 | S | P1.2, P5 | 118 |
| `tests/runner/test_across.py` | 2 | G | P3, P4, P6 | 45, 63 |
| `tests/runner/test_bifrost.py` | 2 | M | P1.3 | 2, 23 |
| `tests/runner/test_bootstrap.py` | 2 | M | P1.3 | 53, 187 |
| `tests/runner/test_cards_tools.py` | 11 | G | P3, P4, P6 | 18, 19, 24, 29, 46, 53, 71, 94, 104, 111, 119 |
| `tests/runner/test_cluster.py` | 26 | GMS | P3, P4, P6, P1.3, P1.2, P5 | 1, 67, 120, 131, 144, 147, 151, 157, 164, 165, 167, 169 … |
| `tests/runner/test_cluster_probe.py` | 4 | MS | P1.3, P1.2, P5 | 1, 25, 30, 32 |
| `tests/runner/test_combine.py` | 12 | G | P3, P4, P6 | 1, 3, 20, 35, 44, 46, 64, 65, 67, 71, 72, 74 |
| `tests/runner/test_derived_axes.py` | 1 | G | P3, P4, P6 | 40 |
| `tests/runner/test_docs.py` | 1 | S | P1.2, P5 | 200 |
| `tests/runner/test_doctor.py` | 1 | M | P1.3 | 95 |
| `tests/runner/test_generators.py` | 5 | G | P3, P4, P6 | 28, 30, 91, 120, 121 |
| `tests/runner/test_house.py` | 2 | CS | P1.1, P1.2, P5 | 42, 46 |
| `tests/runner/test_image.py` | 1 | M | P1.3 | 29 |
| `tests/runner/test_keep.py` | 2 | CM | P1.1, P1.3 | 22, 40 |
| `tests/runner/test_layers.py` | 1 | G | P3, P4, P6 | 456 |
| `tests/runner/test_layers_of_a_study.py` | 1 | M | P1.3 | 25 |
| `tests/runner/test_lifecycle.py` | 1 | M | P1.3 | 193 |
| `tests/runner/test_messages_v3.py` | 1 |  |  | 24 |
| `tests/runner/test_parallel.py` | 1 |  |  | 272 |
| `tests/runner/test_paths.py` | 8 | MS | P1.3, P1.2, P5 | 44, 52, 188, 190, 192, 224, 248, 266 |
| `tests/runner/test_plan.py` | 10 | G | P3, P4, P6 | 151, 156, 167, 210, 217, 218, 220, 222, 223, 236 |
| `tests/runner/test_plot.py` | 1 | G | P3, P4, P6 | 935 |
| `tests/runner/test_process_generators.py` | 5 | G | P3, P4, P6 | 73, 75, 81, 95, 96 |
| `tests/runner/test_report.py` | 2 | G | P3, P4, P6 | 36, 637 |
| `tests/runner/test_report_build.py` | 3 | GM | P3, P4, P6, P1.3 | 35, 447, 465 |
| `tests/runner/test_runs.py` | 2 | G | P3, P4, P6 | 251, 259 |
| `tests/runner/test_schema_walk.py` | 1 | G | P3, P4, P6 | 90 |
| `tests/runner/test_scratch.py` | 1 | M | P1.3 | 13 |
| `tests/runner/test_seeds.py` | 4 | G | P3, P4, P6 | 36, 144, 147, 150 |
| `tests/runner/test_selectors.py` | 2 | G | P3, P4, P6 | 160, 325 |
| `tests/runner/test_set_merge.py` | 6 | G | P3, P4, P6 | 72, 130, 132, 133, 166, 167 |
| `tests/runner/test_setup.py` | 5 | M | P1.3 | 222, 231, 261, 287, 333 |
| `tests/runner/test_shards.py` | 9 | C | P1.1 | 1, 18, 31, 36, 40, 86, 87, 89, 91 |
| `tests/runner/test_shellrc.py` | 4 | M | P1.3 | 42, 43, 94, 109 |
| `tests/runner/test_site.py` | 12 | MS | P1.3, P1.2, P5 | 17, 29, 47, 71, 72, 75, 80, 86, 95, 117, 130, 159 |
| `tests/runner/test_snapshot.py` | 1 | G | P3, P4, P6 | 460 |
| `tests/runner/test_stack_build.py` | 1 | S | P1.2, P5 | 140 |
| `tests/runner/test_stages.py` | 7 | G | P3, P4, P6 | 16, 19, 54, 58, 67, 82, 85 |
| `tests/runner/test_sweeps.py` | 3 | G | P3, P4, P6 | 153, 161, 466 |
| `tests/runner/test_tool_packages.py` | 1 | M | P1.3 | 21 |
| `tests/runner/test_tool_path.py` | 1 | M | P1.3 | 31 |
| `tests/support.py` | 2 | M | P1.3 | 15, 22 |
