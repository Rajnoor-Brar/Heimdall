---
id: live-overhaul-old-runs
summary: what of a work dir made before the overhaul the new tree refuses, and how each is changed
affects: errand-file, scale, run-tree, runs-listing
issue: I-300
---

# Work dirs made before the overhaul

## Now holds

- `parallelism` is refused, in an errand file and in a Run's snapshot. It said two things, each now a key of its own:

  | Old | New |
  |---|---|
  | `[errand] parallelism = K`, or `"auto"` | `[local] workers = K`, or `"auto"` |
  | `[cfgs.<name>] parallelism = K` | `[cfgs.<name>.local] workers = K` |
  | the cores a Slurm job had by it | `[slurm] sizes` |

  It is in no identity: changing it reruns nothing.
- **A Heimdall 2 Run** (one with `config/` and no `configs/`) is not read: `show`, `status`, `log`, `plot`, `run` into it and the results API refuse it by name and print the command that rewrites it. `heimdall runs` lists the others and says how many it left out.
- **The rewrite** is `framework/utilities/rewrite/records_v3.py <work dir>`, run by hand, once a work dir. `--dry-run` writes nothing there. It refuses a work dir with a live Run of either Heimdall. What it does to a Run:
  - `config/` becomes `configs/`, last of all, so an interrupted rewrite is finished by running it again. `parallelism` in its files becomes `[local] workers`.
  - A point's working folder `logs/<point>/` goes into `points/<point>/`. A point that is a link into the library stays that link, the library is never touched, and its working folder goes to `logs/000-imported/work/`.
  - `launches/`, `cluster/`, `run.jsonl`, `log/` and each file as it was before a change go to `logs/000-imported/`. `heimdall log <run> --old` lists them. Nothing is written over or deleted.
  - Its tries go into a new `live/work.db` as launch 0, held by `imported`; `points.json` names the folders where they are now.
- **Identities are checked first.** Each point's `identity.json` is compared with the point planned again. Equal, or stale before the rewrite (its inputs had changed since, or its tool folder now calls a setting inert): the Run is rewritten. Any other difference leaves the Run as it is and names the settings. `--accept <run>` rewrites it all the same and keeps the points in `logs/000-imported/accepted.json`. A Run whose files no longer plan at all is rewritten, and that is said.
- `--verify all`, or one Run's name, makes the check again on rewritten Runs. `--configs` changes the key in the work dir's own errand files, but for `configs/legacy/`: it prints the diff, keeps each file as it was, then reads every errand and plans one point of each configuration. Each use writes its record to `forge/rewrites/records_v3/`.

## No longer holds

- One key for the workers here and the cores of a Slurm job.
- `config/`, `launches/`, `cluster/`, `run.jsonl`, `log/` and `logs/<point>/` in a Run's folder.

## Stable pages need

- `errand-file`, `scale`: `parallelism` gone, the two keys above.
- `run-tree`: `logs/000-imported/` and launch 0; `runs-listing`: the line that says what is not listed.
