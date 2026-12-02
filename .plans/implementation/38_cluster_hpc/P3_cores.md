# P3 A tool's `cores = 0`; the CPUs a job asks for, explained; the docs

Design: [design 19 P1](../../design_plans/19_cluster/P1_hpc.md), items 6 and 7. Audit A9, D1, D2, D3.

## Steps

**P3.1 `cores = 0`.** `[tool.cores]` `min = 0`, its doc: `0: counts no core (a tool whose use is negligible)`. `execute.cores` tests `step.tool.cores is not None`; a point still counts at least 1 (`max(busiest, 1)`). The reference regenerated (`heimdall docs` as the docs tests name it).
- Check: `python -m pytest -q tests/runner -k "cores"`: a group of a generator (threads 4) and a table with `cores = 0` counts 4; with no `cores`, 5.
- Blocked by: —. Log: done 2026-12-02. `Tool.cores` became `int | None` (None: estimated), since 0 now counts none; `run.schema.json` regenerated with the reference.

**P3.2 The CPUs explained.** `cores(plan)` gains a sibling `cores_parts(plan) -> list[tuple[str, int, str]]` (tool, count, why: `threads`, `cores = N`, `threads + 1`, `one`), the busiest group's. `submit` prints, per job, `pre: 4 CPUs ([cluster] cpus)` or `points: 4 CPUs: the busiest point's busiest group, pythia 4 (threads) + yoda 0 (cores = 0) + rivet 1 (one)`; at `--plan` and at a submission alike.
- Check: `python -m pytest -q tests/runner/test_cluster.py -k cpus`: the line's text for both sources.
- Blocked by: P3.1. Log: done 2026-12-02. The finish job says `(the finish job's default)` when no `[cluster.finish] cpus` is set.

**P3.3 The docs.** `heimdall.def:3-4, 9` and `launch.sh:9, 40` say `heimdall u-env image` (D1). The live doc `docs/live/cluster-hpc.md` states: the two refusals; the guard and `--force`; status and cancel from the record; `cores = 0`; the CPU line; the bootstrap; the probe; S5's rule (a line the login shell needs and every Heimdall shell too, a module that Heimdall's own build needs: `setup_extra`; a line only a job needs, a module the nodes lack: `[cluster] setup`); D3's advice replaced (a fixed `threads`, `[cluster] cpus` to match, never `threads=$SLURM_CPUS_PER_TASK`). Its **Stable pages need:** `setup/cluster.md` (D2, D3, D4).
- Check: `python -m pytest -q tests/runner/test_docs.py` (the live doc's front matter and links).
- Blocked by: P1, P2, P3.1–2. Log: done 2026-12-02 for P1–P3; the bootstrap and the probe are written in at P4.4 and P5.3. `heimdall.def:10` also said `[cluster] image` runs the jobs: now says it is refused for now.
