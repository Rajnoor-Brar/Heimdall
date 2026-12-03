---
id: live-cluster-hpc-proven
summary: what heimdall cluster proved on a real Slurm site (hpc): the site's facts, the stack built in jobs, the Demo's 4 points and finish, the probe's table
affects: cluster
---

# The cluster, proven on hpc (live)

What round 38 ran on `hpc`, a real Slurm site, on 2026-12-02 and 03. It replaces "Proven so far" in [setup/cluster](../stable/setup/cluster.md) at crystallising; [live-cluster-hpc](cluster-hpc.md) holds what changed in the code.

## The site

- Slurm, partition `day` (MaxTime 1 day, no memory limit: no job asks `--mem`), account `gen`. Nodes of 8, 12, 16, 20, 24 and 64 CPUs; n89 has 16 CPUs and 13 GB.
- `/users/home` is ext4 on the login node `n199`, NFS v3 (`local_lock=none`) on the nodes, with no quota for the account. A `flock` crosses between nodes, not with the login node (V516).
- glibc 2.28; a Python 3.11 at `/usr/bin/python3.11` beside the system's 3.6, which `bootstrap.sh` took.
- Nodes reach conda-forge, PyPI and root.cern in about a second, but **n76 has no DNS**: a job there has no network. The probe checks one node, so it cannot see one such node.
- A node's clock ran up to 61.5 s ahead of the login node's.
- No `pdflatex` on the nodes: the finish job's `summary.pdf` is not made (`summary.html` is).

## What ran

- **The stack**, by `sh recipes/bootstrap.sh --slurm --partition day --time 23:00:00 --cpus 8 --account gen`, in eight jobs, each failure fixed and the job resubmitted. ROOT 6.42.00 took 3 h 14 min on 8 cores, Rivet 4.1.5 1 h 40 min; every recipe's checks passed. The fixes: V517 (a job's CPUs), FastJet 3.5.3's patch, ROOT 6.42's CFITSIO and its xrootd's systemd, CMake into `lib/` ([live-recipes-2026-12](recipes-2026-12.md)).
- **The apps** by `heimdall utils build --framework -j 4` on the login node.
- **The Demo**: `heimdall utils setup ~/heimdall-demo --example jets`, `[cluster]` account, partition and `time = "04:00:00"`. `heimdall cluster Demo/jets --plan` said `points: 22 CPUs: the busiest point's busiest group, pythia 12 (threads) + rivet.1 1 (one) + …`; submitted, the 4 points (1,000,000 events each) ran in about 3 min each on a 64-CPU node, the finish in 1 min 37 s: combine, post, 76 plots, statistics. `--status` while it ran, after an edit of the errand (a new baseline), and at the end (`4 of 4 point(s) complete`) agreed with `heimdall status`; a second submission was refused by the guard. `squeue` empty after.

## The probe through heimdall

`heimdall cluster --probe` in the Demo's work dir (n87, 2 CPUs):

| check | verdict |
|---|---|
| heimdall, Himinbjorg, work dir paths | same |
| Python (3.12.16, the stack's), glibc (2.28) | same |
| file system: work dir, Himinbjorg | differs: ext2/ext3 on the login node, nfs on the node |
| file system: `$TMPDIR` | same (xfs) |
| fifo in the probe's folder, token | same |
| sha256: heimdall, App_Pythia, App_PythiaCheck, App_yd2rt | same |
| reach conda-forge, PyPI | same |
| lock | unproven: the login node serves this file system |
| host, CPUs, free `$TMPDIR` | differ, by design |
| clock: node − login | −3.6 s |

## Stable pages need

- setup/cluster.md: "Proven so far" rewritten from this page: the stack built in jobs, the Demo run, the probe's rows on a real site, a node without network.
