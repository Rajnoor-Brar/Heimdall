---
id: example-slurm
summary: a study on a Slurm cluster with a native stack, start to end: machine and work dir settings, the probe, the dry run, submitting, following, stopping, results home
code: framework/core/execution/sizing.py, framework/core/execution/slurm.py, framework/utilities/fetched/fetched.py, framework/core/offices/site.py
---

# A study on a Slurm cluster

You have an account on a Slurm cluster with no Apptainer, so Heimdall's stack is built there in your home (way B in [cluster](../setup/cluster.md); with Apptainer, see [image](image.md)). You run the [scale](scale.md) study as Slurm jobs and get its pages back on your workstation. The dry run below was run as written; the cluster parts follow the pages that own them.

**On this page:** [Once per cluster](#once-per-cluster) · [Once per work dir](#once-per-work-dir) · [The study's own settings](#the-studys-own-settings) · [Submitting](#submitting) · [Following and stopping](#following-and-stopping) · [Getting the results home](#getting-the-results-home) · [When it goes wrong](#when-it-goes-wrong)

## Once per cluster

```bash
git clone <Heimdall's repository> ~/Github/Heimdall && cd ~/Github/Heimdall
./install.sh                                      # answer the questions, then save (s): machine.toml's [install]
./install.sh --slurm --time 12:00:00 --cpus 8     # build with those answers in a Slurm job; prints its id and log
```

A rerun with the saved answers asks nothing (`./install.sh --yes`). Then tell Heimdall this is a Slurm login node:

```toml
# ~/Himinbjorg/machine.toml (this machine's, never in git)
[slurm]
account    = "my-group"
partitions = { short = "04:00:00", day = "1-00:00:00" }   # each job goes to the shortest that holds its time
setup      = ["module load gcc/13"]                       # lines a job runs before Heimdall loads

[slurm.build]
time = "12:00:00"                                         # a stack build submitted from here
```

A `[slurm]` table in `machine.toml` makes `heimdall run` submit by default here; `--here` keeps a run on the login node. Every key of these tables: [files](../../reference/files.md), [cluster settings](../../reference/settings/cluster.md).

Then check that a node sees what the login node sees:

```bash
heimdall utils sites --probe             # one 5-minute job: paths, Python, glibc, the apps' hashes, FIFOs, locks, clock
```

A `not held` or `unproven` lock means the points library's pooling is unsafe there; the probe's rows are explained in [cluster](../setup/cluster.md#the-probe).

## Once per work dir

The work dir must be on a filesystem the nodes see, at the same path.

```bash
heimdall utils setup /scratch/me/jets && cd /scratch/me/jets
```

`heimdall.toml` may hold this work dir's own Slurm defaults over the machine's, and say how runs go:

```toml
# heimdall.toml
[slurm]
qos = "normal"

[run]
with = "slurm"                           # here too on a machine without [slurm]: --with direct or --here overrides
```

## The study's own settings

Add a `[slurm]` table to the errand file of [scale](scale.md):

```toml
# configs/Demo/big.toml, beside [errand], [cfgs.*], [tools.*]
[slurm]
time        = "04:00:00"                 # each worker's limit: required in some layer
memory      = "8G"
sizes       = [8, 4]                     # workers of 8 CPUs, then of 4
max_jobs    = { 8 = 4 }                  # at most four 8-CPU workers
stop_before = 600                        # Slurm warns a worker this long before its time; it ends its shards cleanly

[slurm.finish]
time = "00:30:00"                        # the finish job: merges, post tools, pages, statistics
```

The layers, last winning: `machine.toml`, `heimdall.toml`, the errand file, a configuration's `slurm = { … }`, then `-D slurm.time=…`.

## Submitting

```bash
heimdall run Demo/big --with slurm --plan     # each script, the sbatch lines and the mix; writes nothing
heimdall run Demo/big --with slurm            # submit: a pre job, an array of workers, a finish job
```

The dry run prints every script in full, headed `── workers-8.sbatch (not written) ──`; its last line is the ordinary `heimdall run <Run> --as-configured --stages points` the job runs, which you can also type by hand. A worker runs as many shards at once as fit its CPUs and takes the next shard when one ends, so 24 shards need no 24 jobs.

Refused at the dry run as at the submission: `threads = 0` (it would put the login node's core count in every identity), a second submission while the first still has jobs queued or running (`--force` overrides, recorded), and a run-only option such as `--detach`.

## Following and stopping

```bash
heimdall runs                            # one entry: "on Slurm · 0/4 (23/24 shards)"
heimdall runs Demo/big/01_pt0            # each point, job and worker; progress, events/s and ETA
heimdall runs -w                         # follow the jobs live; Ctrl-C leaves them running
heimdall runs -w Demo/big/01_pt0/pt19    # follow one point and its tools' logs
heimdall runs -s                         # ask every job to end its points cleanly; a second -s scancels
heimdall log Demo/big/01_pt0             # every job's account, in the order they began
```

A stopped or timed-out submission loses only its running shards. Submit again and complete shards are skipped. Everything a submission wrote is under `records/Demo/big/01_pt0/launches/<stamp>/`: its scripts, Slurm logs, `launch.json` and `jobs.toml` ([slurm](../guide/slurm.md#a-submission)).

## Getting the results home

Two ways, both pulled from or pushed to your workstation.

**Pulled, from your workstation** ([sites](../guide/sites.md)):

```toml
# the workstation's machine.toml
[sites.hpc]
ssh  = ["hpc", "hpc-vpn"]                # Hosts of ~/.ssh/config, tried in order
with = "slurm"
```

```toml
# the workstation's heimdall.toml for the same study
[sites.hpc]
work = "/scratch/me/jets"
```

```bash
heimdall site init hpc                   # make the twin there
heimdall run Demo/big --on hpc           # send configs/, modules/, tools/, heimdall.toml, then submit there
heimdall site do hpc -- runs -w          # follow it from here
heimdall retrieve hpc Demo/big           # fetch records and results into sites/hpc/, read in place as hpc:Demo/big/01_pt0
heimdall plot hpc:Demo/big/01_pt0 -o ~/talk/pages    # draw it here, with this machine's look
heimdall unify hpc Demo/big/01_pt0       # or copy it into this work dir's records, under its next number
```

**Pushed, when the finish job ends:** `[slurm] sync = ["lab"]` in the errand file, and in the cluster's `machine.toml`:

```toml
[clients.lab]
ssh   = "lab"                            # a Host whose key the workstation locks to rrsync -wo
inbox = "Himinbjorg/inbox"
```

A sync job sends the Run (without its logs) into the workstation's inbox, three tries; `heimdall retrieve hpc` there picks it up. Setting up the locked key: [slurm](../guide/slurm.md#sent-to-a-client).

## When it goes wrong

- **A job failed:** `heimdall runs Demo/big/01_pt0` names it with its log's last line; `heimdall log Demo/big/01_pt0/launches/<job>` prints its Slurm log.
- **No TeX on the nodes:** the finish job makes `summary.html` and no `summary.pdf`, and its stats line says why ([plots-summary](../guide/plots-summary.md)).
- **A node without DNS or a different clock:** the probe sees one node only. Leave a bad node out with `[slurm] sbatch = ["--exclude=<node>"]`.
- **Another batch system** (HTCondor, PBS): not yet. Run `heimdall run` inside one allocation with a fixed `threads`; never `threads = $SLURM_CPUS_PER_TASK`, since `threads` is in every identity.
