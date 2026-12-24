---
id: files
summary: every table and key of a work dir's heimdall.toml and a machine's machine.toml: type, default, values, effect, which wins
code: framework/core/primitives/paths.py, framework/core/offices/site.py, framework/core/execution/settings.py, framework/core/ui/settings.py, recipes/config/machine.template.toml
generated: true
---

# heimdall.toml and machine.toml

Generated from the code that reads them; change it there.

| File | Where | Says | Starts from |
|---|---|---|---|
| `heimdall.toml` | a work dir's root | what this work dir is, and its defaults for every run in it | `heimdall setup` writes it |
| `machine.toml` | Himinbjorg (`~/Himinbjorg`, or `$HIMINBJORG`) | this machine's stack build, its defaults for every work dir, and its sites | `recipes/config/machine.template.toml`, copied once |

**Which wins.** On a key both files hold, the work dir's wins over the machine's, key by key (`[run] log`'s too); `[run] keep`'s words add up instead, with `--keep`'s. A command-line flag wins over both. `[watch]`, `[disk]`, `[runs]`, `[ui]`, `[sites]`, `[clients]` and `[install]` are the machine's alone.

**Tables kept elsewhere.** `[slurm]` (either file; an errand file's `[slurm]` lies over them, a configuration's over that) has every key of [settings-cluster](settings/cluster.md); in `machine.toml` it also makes the machine a login node, and `[slurm.build]` gives a stack build's job its own keys. `machine.toml`'s `[settings]`, `[env]` and `[packages.<name>]` are the stack build's: [settings-stack](settings/stack.md).

**Mistakes.** `heimdall.toml` refuses any table or key not below, naming the known ones, and a value of the wrong kind. In `machine.toml`, `[watch]`, `[disk]`, `[runs]`, `[ui]`, `[sites]`, `[clients]` and `[run] log` refuse a key they do not know; a table no part of Heimdall reads, or a key of `[run]` other than `keep`, `log` and `with`, is silently unread.

## `heimdall.toml`

### `[work]`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `name` | string | the folder's name | — | The work dir's title: what `gjallarhorn <title>` and `heimdall recognise` call it, and what a site's twin is checked against. |

### `[framework]`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `expects` | string | written by `heimdall setup` | a git revision | The Heimdall revision the work dir was made by. A Heimdall without it in its history warns. |

### `[run]`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `keep` | list of strings | `[]` | `logs`, `journal`, `work`, `cache` | What every run here keeps beyond `records/` and `results/`: `logs`: every tool's whole output, in the launch's logs (as --log-intensity verbose); `journal`: every record of the launch, in its logs (as --log-intensity traces); `work`: a finished point's whole working folder (scratch files, copies, what its tools left); `cache`: card checks, converted reference data, the plot stage's working files and skip markers. The words of `machine.toml`, of `heimdall.toml` and of `heimdall run --keep` add up. |
| `with` | string | — | `direct`, `slurm` | How `heimdall run` runs its points when `--with` does not say: the work dir's over the machine's; unset, Slurm on a login node (a `machine.toml` with `[slurm]`), direct elsewhere. |

### `[run] log`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `head` | whole number, 0 or more | `100` | — | A drawing's failure log keeps its first this many lines. |
| `tail` | whole number, 0 or more | `200` | — | … and its last this many lines. |
| `digests` | whole number, 0 or more | `9` | — | Accepted, and read by nothing: every launch's logs are kept. |
| `full` | whole number, 0 or more | `3` | — | Accepted, and read by nothing: every launch's logs are kept. |
| `worker_every` | whole number, 0 or more | `60` | — | Accepted, and read by nothing: every launch's logs are kept. |
| `runs` | whole number, 0 or more | `5` | — | Accepted, and read by nothing: every launch's logs are kept. |
| `compact` | true or false | `true` | — | Accepted, and read by nothing: every launch's logs are kept. |

### `[sites.<site>]`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `work` | string | **required** for `--on <site>` | a path on the site | This work dir's twin on `<site>` (`~/` is the site's home); its one key. The site itself is `machine.toml`'s `[sites.<site>]`. |

## `machine.toml`

### `[install]`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `toolkit` | string | — | a toolkit's name, `""` none | `./install.sh`'s answer, written by it: a rerun asks nothing (`--yes`). |
| `tools` | list of strings | — | tool names | The tools added to the toolkit. |
| `from` | string | — | `source`, `conda-forge` | `conda-forge`: what exists ready-made is taken from there. |

### `[run]`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `keep` | list of strings | `[]` | `logs`, `journal`, `work`, `cache` | What every run here keeps beyond `records/` and `results/`: `logs`: every tool's whole output, in the launch's logs (as --log-intensity verbose); `journal`: every record of the launch, in its logs (as --log-intensity traces); `work`: a finished point's whole working folder (scratch files, copies, what its tools left); `cache`: card checks, converted reference data, the plot stage's working files and skip markers. The words of `machine.toml`, of `heimdall.toml` and of `heimdall run --keep` add up. |
| `with` | string | — | `direct`, `slurm` | How `heimdall run` runs its points when `--with` does not say: the work dir's over the machine's; unset, Slurm on a login node (a `machine.toml` with `[slurm]`), direct elsewhere. |

### `[run] log`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `head` | whole number, 0 or more | `100` | — | A drawing's failure log keeps its first this many lines. |
| `tail` | whole number, 0 or more | `200` | — | … and its last this many lines. |
| `digests` | whole number, 0 or more | `9` | — | Accepted, and read by nothing: every launch's logs are kept. |
| `full` | whole number, 0 or more | `3` | — | Accepted, and read by nothing: every launch's logs are kept. |
| `worker_every` | whole number, 0 or more | `60` | — | Accepted, and read by nothing: every launch's logs are kept. |
| `runs` | whole number, 0 or more | `5` | — | Accepted, and read by nothing: every launch's logs are kept. |
| `compact` | true or false | `true` | — | Accepted, and read by nothing: every launch's logs are kept. |

### `[watch]`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `columns` | whole number | `5` | 1 to 12 | Accepted, and read by nothing: the app lays its own tables. |

### `[disk]`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `free_gb` | number | `1` | 0 or more; `0` off | GB a run or a drawing needs free on each filesystem it writes (`records/`, `results/`, the runs registry), else refused before writing. |

### `[runs]`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `kill_grace` | number | `10.0` | — | s: a tool given SIGTERM and still alive is given SIGKILL after this (01 § The worker, 3) |
| `first_line` | number | `1800.0` | — | s: a tool that has said nothing yet is given this long, or its stall_after if that is longer: |
| `beat_min` | number | `0.5` | — | s: no beat sooner than this after the last, but a lifecycle change's (04, G22) |
| `beat_max` | number | `5.0` | — | s: a beat at least this often, the liveness signal (04, G22) |
| `spares` | string | `'last'` | — | a shard past its point's quorum: last (when no other task is ready) \| on_failure (only in a failed shard's place) |
| `lease` | number | `120.0` | — | s: a task's lease, renewed by any beat naming it; past it the task is suspect (01 § Leases) |
| `publish_every` | number | `10.0` | — | s: live/work.db published this often when it changed, and at the end (02, R2) |
| `busy_wait` | number | `60.0` | — | s: a task whose library entry another Run holds waits this long before it is handed out (R5) |
| `lost_after` | number | `60.0` | — | s: a foreman or worker unheard this long is lost (04, G22) |
| `rate_alpha` | number | `0.1` | — | the rate's BEMA weight a regular beat (04 § Rate): α_t = 1 − (1 − α)^{Δt / beat_max} |
| `rate_min_samples` | whole number | `3` | — | below this many samples, no rate is shown (04 § Rate) |
| `workers` | string | `'process'` | — | a foreman's workers: "process" (by forkserver) or "inline" (coroutines of it) (01, Q4) |
| `start_every` | number | `0.1` | — | s between two workers a foreman starts: each reads the Run from the shared disk as it starts |
| `retry_spread` | number | `1.0` | — | s: tries failing together do not start again together: the k-th to fail within a minute waits |
| `respawn` | whole number | `3` | — | a dead worker respawned in its slot at most this often, then the slot is closed (01) |
| `orphan_after` | number | `1800.0` | — | s: a foreman unheard by any overseer this long quits its workers and exits 3 (01) |
| `state_every` | number | `2.0` | — | s: .state files written this often when their seq moved (02, 04) |
| `requeues` | whole number | `5` | — | a task requeued by the staff more often than this fails, cause requeues (R4, P7c) |

### `[ui]`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `open` | string | `'auto'` | `auto`, `run`, `runs` | the page `heimdall` opens on: runs, run, or auto (Runs when one is live, else Run) |
| `theme` | string | `'light'` | `light`, `dark` | light or dark; `t` changes it for the session |
| `density` | string | `'normal'` | `compact`, `normal`, `full` | how much Watch shows a point: compact, normal or full; `+` and `-` change it for the session |
| `refresh` | number | `1.0` | 0.2 or more | s: Watch and the live Runs are read again this often |

### `[clients.<client>]`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `ssh` | string | **required** | — | A `Host` of `~/.ssh/config` reaching the client, its key locked to `rrsync -wo` there. |
| `inbox` | string | **required** | — | The folder a finished Run is pushed to, under that key's root. |
| `site` | string | the host's short name | — | This site's name on the client: where its Runs land (`sites/<site>/`). |

### `[sites]`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `connect_timeout` | number, above 0 | `8` | — | Seconds an ssh profile of a site has to answer. |
| `retrieve_warn` | number, above 0 | `1.0` | — | GB a `heimdall retrieve` fetches before it asks. |

### `[sites.<site>]`

| Key | Type | Default | Acceptable | Effect |
|---|---|---|---|---|
| `ssh` | string or list of strings | **required** | `Host`s of `~/.ssh/config` | The site's ssh profiles, tried in order. |
| `with` | string | `"direct"` | `direct`, `slurm` | How `heimdall run --on <site>` runs there unless `--with` says. |
| `route` | string | `"native"` | `native`, `image` | `image`: the site runs Heimdall from an Apptainer image, through its shim. |
| `heimdall` | string | `"~/Github/Heimdall"` | a path on the site | The site's Heimdall checkout (with `route = "image"`, the shim). |
| `himinbjorg` | string | the site's own | a path on the site | The site's Himinbjorg, when not where its loader finds it. |
