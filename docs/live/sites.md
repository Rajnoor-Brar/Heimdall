---
id: live-sites
summary: design 19 as built: run --with slurm and [run] with, [slurm] (once [cluster]), $HIMINBJORG (once $HEIMDALL_MACHINE), the old names read and said
affects: cluster, scale
code: framework/runner/cli.py, framework/runner/groups.py, framework/runner/paths.py, framework/runner/config_imports.py, gjallarhorn.sh
issue: none
---

# Sites (live)

## Now holds

- **`heimdall run --with slurm`** (round 46 P1.2, design 19 D10) submits a configuration as Slurm jobs, as `heimdall cluster` did: the same plan, refusals, scripts, record and registry entry (its kind is still `cluster`). `--status`, `--cancel`, `--probe` (with `--probe-wait`) and `--force` are `run`'s options; `--status`, `--cancel` and `--probe` go only with slurm, and are refused otherwise. `--force` goes with slurm (submit without checking the last submission) or with `--here` on a login node (round 45's K7). `--with slurm` and `--here` together are refused. `run` takes no errand with `--probe`, and needs one otherwise.
- **Which way a run goes** (`cli._via`): `--with direct|slurm`; else `--here`, a worker, a cluster job or a sweep's member: direct; else **`[run] with`**, a work dir's `heimdall.toml` over `machine.toml`'s, `"slurm"` or `"direct"`; else slurm on a login node (machine.toml has `[slurm]`); else direct. Unless `--with slurm` was typed, a look (`--plan`) and a later stage alone stay here; `--why` and `--show-config` always do. With slurm, a run-only option (`--detach`, `--queue`, `--journal`, …, `--stages`) is refused, naming what sent it there.
- **`heimdall cluster X …` is `heimdall run X … --with slurm`** (`groups.SPELLED`), a hidden alias until 2027-01-01: its argv is rewritten before parsing and replayed in the new form (`groups.canonical`), and `heimdall cluster is now heimdall run --with slurm` is said once (never in a worker).
- **`[slurm]` is the table** (D11): an errand file's `[slurm]` and a configuration's `slurm`, a work dir's `heimdall.toml [slurm]`, Himinbjorg's `machine.toml [slurm]` (which makes a login node), with the sub-tables `[slurm.pre]`, `[slurm.finish]`, `[slurm.build]` and `login_cores`, keys unchanged. `[cluster]` is read as `[slurm]` until 2027-01-01 wherever it is written (each errand file as it is read, `config_imports._form`; a configuration's `cluster` and `-D cluster.<key>=…` in `config._retired`; `heimdall.toml` and `machine.toml` in `paths._slurm_table`), said once a process (`errors.say_retired`); a file with both is refused. `recipes/build_stack.py` takes `[slurm]` and `[cluster]` in machine.toml.
- **`scheduler` is gone** (D11): `[slurm] scheduler`, wherever written, is refused naming `[slurm]` as Slurm's table. A submission's `jobs.toml` still says `scheduler = "slurm"`.
- **`$HIMINBJORG` is Himinbjorg** (round 46 P1.3, design 19 D6): `paths.himinbjorg()` reads it, else its old name `$HEIMDALL_MACHINE`, said once a process (`$HEIMDALL_MACHINE is now $HIMINBJORG`), until 2027-01-01, else `~/Himinbjorg`. `gjallarhorn.sh` and `env/heimdall_env.sh` take `HIMINBJORG`, else the old name (said on an interactive shell), and export both for the release, so a child of an older script agrees; `launch.sh`, `framework/bin/heimdall`, `recipes/bootstrap.sh`, `build_stack.py`, `machine.py` and the Mac build read the new name, else the old. What is written names only the new: a job script's `export HIMINBJORG=…`, an isolated stack's loader, a new rc block (`bifrost --shell install`), bootstrap's job, the image's environment. An rc block already written is not edited: it says the old name, which is read. The tests' `conftest.py` points both names at the shadow root, so no test reaches the live root by either.
- Kept under their names, as data on disk or code: the submissions' folder `<Run>/cluster/`, the registry's kind `cluster`, `HEIMDALL_CLUSTER_JOB`, the module `cluster.py`, `Configuration.cluster`. The reference page stays `docs/reference/settings/cluster.md` (`settings-cluster`), as a stable page links it; it lists `[slurm]`. A job script's own lines say `heimdall slurm: …`.

## No longer holds

- `heimdall cluster` as a command (an alias until 2027-01-01); `[cluster]` as the table's name (read until then); `[cluster] scheduler`; `$HEIMDALL_MACHINE` as Himinbjorg's variable (read until 2027-01-01; V247's "keeps its name" is replaced by V571). Where `live-site-role`, `live-cluster-hpc` and `live-cluster-hpc-proven` say `heimdall cluster` or `[cluster]`, read `heimdall run --with slurm` and `[slurm]`.

## Decisions

- **V569** `run --with slurm` replaces `heimdall cluster`, an argv alias until 2027-01-01 said once; `[run] with` in heimdall.toml over machine.toml's picks the way when no `--with` or `--here` says; typed `--with slurm` sends a `--plan` to the submission's dry run, a default one keeps it here (design 19 D10, round 46 P1.2).
- **V570** `[slurm]` is the table, `[cluster]` read as it until 2027-01-01 wherever written and said once a process, a file with both refused; `scheduler` refused (D11). What is data on disk keeps its name (`cluster/` folders, the registry's kind), and so does the reference page's path, linked from a stable page. Gave up: renaming those, which old Runs and the stable pages would not follow.

- **V571** `$HIMINBJORG` names Himinbjorg (design 19 D6), replacing V247; `$HEIMDALL_MACHINE` is read when it is unset until 2027-01-01 and said once, and the shell loaders export both for the release. Rc blocks on disk keep the old name until their owner rewrites them (`bifrost --shell install`).

## Stable pages need

- `scale` (its § cluster: `heimdall run --with slurm`, `[slurm]`, `[run] with`), `everyday`, `setup/cluster`, `layout` (heimdall.toml's `[slurm]` and `[run] with`), `site-role`'s and `cluster-hpc`'s crystallised text: the new names. The reference page `settings/cluster.md` may move to `settings/slurm.md` once `scale` links it there.
- `glossary`, `layout`, `testing`, `environment`, `fresh-machine`, `model` (and so `docs/client/CONTEXT.md`, generated from it): `$HEIMDALL_MACHINE` → `$HIMINBJORG`; `decisions/architecture`'s V247: replaced by V571.
