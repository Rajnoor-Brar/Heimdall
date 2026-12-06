# P1 · The renames (X2)

Every old name is read until 2027-01-01 and said once a process as retired, naming the new one, the way every alias with that date is said (find the helper by `git grep -n 2027-01-01 framework/runner`). One commit a rename, each with its live-doc lines.

**P1.1 `shards` → `copies`** (S). [22 P1](../../design_plans/22_shards/P1_copies.md) whole: the schema's `[tool.copies]`; `_shard` → `_copies`; `logs/<point>/copies/`; `tools_point`'s `copy`; Rivet's `[shard] merge` → `[copies] merge`.
- Acceptance: `test_shards.py` → `test_copies.py` passes; a config with `shards = 4` plans as before and says it is retired; the golden identity file is unchanged.
- Check: `python -m pytest -q tests/runner/test_copies.py tests/runner/test_identity_golden.py tests/runner/test_house.py`.

**P1.2 `[cluster]` → `[slurm]`, `heimdall cluster` → `heimdall run --with slurm`** (M). Design 19 D10, D11; [19 P2](../../design_plans/19_cluster/P2_run_with_slurm.md) § Spelling:
- `run` gains `--with {direct,slurm}`, and `[run] with` as a settings key (machine.toml or a work dir's);
- on a login node, round 39's default (`cli._to_slurm`) becomes "`with` is `slurm` unless `--here`";
- `heimdall cluster X …` is a hidden alias that prints its new spelling and runs it;
- `--status`, `--cancel`, `--probe` move to `run --with slurm`;
- `[cluster]`, `[cluster.pre]`, `[cluster.finish]`, `[cluster.build]` and `login_cores` are read as `[slurm]` and its sub-tables;
- `scheduler` goes (S4): refused, naming that `[slurm]` is the table.
- Acceptance: today's `test_cluster.py`, `test_site.py` and the emulated cluster tests pass rewritten to the new spelling, plus one alias test each for the command and the table.
- Check: `python -m pytest -q tests/runner/test_cluster.py tests/runner/test_site.py tests/runner/test_cluster_probe.py tests/integration/test_cluster_emulated.py`.
- Files: `cli.py`, `cli_parse.py`, `cluster.py`, `site.py`, `config_check.py`, the schema (own hunks only), docs.

**P1.3 `HEIMDALL_MACHINE` → `HIMINBJORG`** (M). Design 19 D6; [19 P3](../../design_plans/19_cluster/P3_image_param.md) step 2 only. Every one of the 116 lines (`git grep -n HEIMDALL_MACHINE`) is rewritten, but one reader: `paths` (or wherever the root is read) takes `HIMINBJORG`, else `HEIMDALL_MACHINE` said as retired.
- `env/heimdall_env.sh`, `gjallarhorn.sh` and `launch.sh` export both for the release, so a child of an old shell and a new one agree.
- The rc blocks are not touched (invariants).
- Acceptance:
  - with only `HEIMDALL_MACHINE` set (an old rc block), every command finds Himinbjorg and says the retirement once;
  - `git grep HEIMDALL_MACHINE` finds only the alias, its test and the retirement note.
- Check: `python -m pytest -q tests/runner -m 'not slow'` (the variable reaches the tests' roots through `conftest.py`).
- Blocked by: P1.2 (one rename at a time).

Log:
- 2026-12-06 P1.1 done: `copies` (V568), `shards` read and said once, a folder's `[shard]` too; the copies' folder stays `shards/` (Notes: the golden file would change). Check: test_copies, test_identity_golden, test_house, test_keep, test_imports, test_docs, test_parallel, test_schema: 964 passed; the fast suite at 2967d8d with P1.1: 4405 passed, 11 failed: 2 test_cluster (the scratch wiped by another session's pytest; pass alone), 8 that fail at bare HEAD 6d8e477 too (test_palettes ×4, test_mpl_drawing, test_plot's palette wrap, test_sizes, test_plot_stage's run toml; another session's palette work), test_plot_stage's marks (passes alone).
- 2026-12-06 P1.2 done: `run --with {direct,slurm}`, `[run] with`, `--status`/`--cancel`/`--probe` on run, `heimdall cluster` an argv alias said once, `[slurm]` with `[cluster]` read and said wherever written, `scheduler` refused (V569, V570; Notes: the page path, the registry's kind and the folders keep their names). Check: test_cluster, test_site, test_cluster_probe, tests/integration/test_cluster_emulated.py: 10 + 161 passed; the fast suite at 78c34dd with P1.2: 4449 passed, 11 failed: the 8 that fail at bare HEAD, test_draw_stamps' min_spread and test_groups' `heimdall check` in docs/live/scales.md (another session's, at 78c34dd), and test_stack_build's template (mine: [cluster] beside [slurm] in MACHINE_TABLES; fixed, 161 passed).
- 2026-12-06 P1.3 done: `$HIMINBJORG` (V571), the old name read and said once, both exported by the loaders, `quit` takes out the old when it set it; job scripts, rc blocks, bootstrap, the isolated stack's loader and the image write only the new. Not done: the stable pages (Notes). Check: test_paths, test_setup, test_shellrc, test_bootstrap, test_stack_build; the fast suite at 5f269b9 with P1.3: 4447 passed, 15 failed: the 10 of P1.2's run that are not mine, and test_grand ×4 and test_draw_pool's budget (a slot wait timed out under the full suite's load; both files alone: 33 passed).
