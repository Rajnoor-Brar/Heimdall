# Cores · ripe to clear

## K3 · Cores counted from the machine, not from what the process may use · P2 · confirmed by reading · overlaps cluster audit A2 (open) · score 24 · closed P3.1

The framework has two answers to "how many cores":
- `draw/pool.py:57` counts the cores this process may run on (`os.sched_getaffinity(0)`, which reflects `taskset` and a Slurm cgroup);
- every other place counts the machine's (`os.cpu_count()`).

The places that count the machine's:

| Where | What it sizes | In an identity |
|---|---|---|
| `execute.py:216` `auto_parallelism` | `parallelism = "auto"` | no |
| `session_plan.py:228-238`, `cli_runs.py:646` | the oversubscription notes | no |
| `cli.py:324` `cmd_build` | `utils build`'s `make -j` (a workstation's; a login node's is `login_cores`) | no |
| `config_chain.py:342`, `tools.py:133` | `threads = 0` | **yes** |

**What goes wrong:**
- **On the lab PC.** Its own rule is "go light: `taskset -c 0-5 nice -n 10`" (invariants), and the counts above ignore `taskset`:
  - a `parallelism = "auto"` run under `taskset -c 0-5` plans for every core of the machine and puts that many points' threads on six;
  - `utils build` runs `make -j <every core>` on six, and the memory of that many compilers is what the invariant says has taken the lab PC down.
- **In a Slurm job,** the same counts give the node's cores, not the allocation's (A2). A job runs one point, so `parallelism` is not used there today. The finish job's drawing already counts the allocation.

**Fix sketch.** A `paths.usable_cores()` (affinity, else `cpu_count`) for the first three rows, as A2 proposes. `threads = 0` is a separate question: it is in the identity, so changing what it resolves to changes the identity of every point with `threads = 0`. That is an ask-first change under the invariants. The options:
- (a) leave it on `cpu_count`, so its identity stays machine-wide and does not depend on `taskset`;
- (b) usable cores, so a run under `taskset` hashes another `threads`.

Recommended: (a), saying in `--plan` when `taskset` narrows the run below it.

**Closed when:** with `os.cpu_count` patched to 24 and the affinity to two cores, `auto_parallelism` and `utils build`'s `-j` count 2, and `--plan`'s note says 2. `threads = 0` is as decided.
