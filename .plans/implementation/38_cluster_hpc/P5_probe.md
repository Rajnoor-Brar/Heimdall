# P5 `heimdall cluster --probe`

Design: [design 19 P1](../../design_plans/19_cluster/P1_hpc.md), item 2. Audit A1, C6, I-87.

## Steps

**P5.1 The checks** (`framework/runner/cluster_probe.py`), one function a side, each returning a dict written as JSON (no `tomli_w`: the module runs on a site before any stack, by the standard library, `runner.paths` and `runner.errors` alone):
- `here(folder)`, on the login node: `HEIMDALL` (`heimdall_root()`), Himinbjorg, the work dir, `os.cpu_count()`, glibc (`os.confstr("CS_GNU_LIBC_VERSION")`), `stat -f` type and free space of the work dir, Himinbjorg and `$TMPDIR`; a token (random) written to `folder/token`; the sha256 of `framework/bin/heimdall` and of each file in Himinbjorg's `apps/` bin folder.
- `node(folder)`, in the job: the same, plus `$SLURM_CPUS_PER_TASK`, `len(os.sched_getaffinity(0))`, the hostname, `time.time()` at start; the token read back; a non-blocking `flock` on `folder/lock` (which the login side holds: acquired means locks are this node's only); `mkfifo` in `folder`; conda-forge and PyPI reached in 5 s each (`urllib`, HEAD).
- Check: `python -m pytest -q tests/runner/test_cluster_probe.py -k checks`: both sides on this machine in `forge/scratch/`; the `flock` check with the lock held by a real second process reports `holds`, with no holder `not held: locks are this node's only`.
- Blocked by: —. Log: done 2026-12-02 (see Implementation_Notes: both sides check alike; the hosts seam; `OPTIONS` moved).

**P5.2 The command.** `cluster_probe.probe(work, settings)`, run as `python -m runner.cluster_probe probe` (a site without a stack) and as `heimdall cluster --probe` (no config; the parser's `config` optional with `--probe` only, refused otherwise). It loads `[cluster]` from `machine.toml` and the work dir's `heimdall.toml` only (no errand); `time` defaults to `00:05:00` and `cpus` to 2 for the probe. It writes `<work>/.cache/probe/<stamp>/`, runs `here()`, takes the `flock` on `lock` and keeps it, submits one job (a script of its own: `[cluster] setup` lines, then `cd` to the work dir and `exec <this Python> -m runner.cluster_probe node <folder>` with `PYTHONPATH` at Heimdall's `framework/`: no `gjallarhorn.sh`, so it runs before a stack exists; `script()` is not used, since `cluster.py` needs the stack's packages), then waits: every 5 s the job's state (`squeue`), the wait's length; Ctrl-C `scancel`s the job and says so; a 15-minute pending limit (`--wait MIN`) cancels with the job's pending reason. When `node.json` appears: the table, one row a check, `login | node | verdict` (same / differs / fails), the clock difference (node's start time against the login side's time when it saw the file, ± the 5 s poll), and the job's log path on a failure.
- Check: `python -m pytest -q tests/runner/test_cluster_probe.py -k command`: the test's `sbatch` stub runs the job's script at once in the background (a real process, so the lock and the token cross a process boundary); the table's rows; a stub `squeue` that keeps it pending past `--wait 0` cancels it.
- Blocked by: P5.1, P1. Log: done 2026-12-02; `--probe-wait`, not `--wait` (Implementation_Notes). A job that ends without its report is refused naming its log.

**P5.3 The live doc:** the probe's command and what each row means.
- Check: `python -m pytest -q tests/runner/test_docs.py`.
- Blocked by: P5.2. Log: done 2026-12-02.
