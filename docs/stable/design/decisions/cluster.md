---
id: decisions-cluster
summary: why Heimdall runs on a Slurm cluster and on other sites as it does: a machine's role, submissions and workers, the probe, sync to a client, twins, the image route
---

# Decisions: clusters, sites and images

- **V508** `threads = 0` and `[cluster] image` are refused at `--plan` as at a submission: the plan is where a user learns what a submission would do (D8, D9). Gave up: refusing at submission only.
- **V509** The guard's escape is `--force`, said and recorded in `jobs.toml`, so a site whose `squeue` is broken can still be used knowingly. Gave up: a guard that passes when `squeue` fails.
- **V510** A submission's state and cancel read `jobs.toml`, `point.toml` and `.complete`, never a plan, so an edit to the errand cannot hide its submission. Gave up: planning again (an auto-serial errand's Run moves with its baseline). Its errand-file lookup went with V587.
- **V511** A tool's `cores = 0` counts no core and an unset one is estimated, so a negligible tool (a yoda merge) need not widen every job by one CPU. Gave up: `0` meaning "estimated".
- **V512** A cluster job's CPUs are printed with their source at `--plan` and at a submission: a user sees why a job asks for 5 when they expected 4.
- **V514** The probe compares like with like: each check runs on both sides, the network and the fifo too, so a row's verdict is one comparison. Rows that differ by design (host, CPUs, free space) say so rather than `differs`. Gave up: node-only rows.
- **V515** `heimdall cluster --probe`'s wait is `--probe-wait`, not `--wait`: a `[heimdall] wait` preference reaches every command that has the option, and `run`'s `--wait` is one. Gave up: `--wait`, as design 19's P1 named it.
- **V516** On a real site the login node served the work dir by NFS: a `flock` crossed between nodes but not to the login node, so the library pools safely between jobs while a login-node run does not lock against them. The probe's lock row says `unproven` there.
- **V518** A machine is a Slurm site by machine.toml's `[cluster]`, and the role is read, never set: login there, compute in any Slurm job. Gave up: a role switch of its own, until a site needs one (`$HEIMDALL_ROLE`).
- **V519** On a login node heavy commands go to Slurm by themselves, `--here` keeping one: a note was easy to miss (`make -j 40` on hpc's). Gave up: running there unasked.
- **V569** `run --with slurm` replaces `heimdall cluster`, now refused (V620); `[run] with` (heimdall.toml over machine.toml) picks the way when no `--with` or `--here` says; a typed `--with slurm --plan` is the submission's dry run, writing nothing (round 59), a default one stays here.
- **V570** `[slurm]` is the table, `[cluster]` refused naming it (V620), `scheduler` refused. Data on disk keeps its name (`cluster/` folders, the registry's kind), as does the reference page's path. Gave up: renaming those, which old Runs would not follow.
- **V575** A submission's points run in workers, not an array: a run of no point named on the CPUs it asked, sharing shards by their locks; the mix by `sizes`, `max_jobs`, `cores`, or one a node (`spread`); `stop_before` the pause. Gave up: a task a point, whose CPUs idle while it waits on one tool.
- **V576** A Slurm submission is one registry entry, ended by its finish job with a verdict and the markers' counts, cancelled by `heimdall runs -s`; its kind stays `cluster` (V570), shown `on Slurm`. Gave up: each job writing the entry.
- **V577** `[slurm] sync` names the clients, `[slurm.sync_job]` the job's resources: one key cannot be both. Links go as files (`--copy-links`), as a staging tree puts a library link's target inside it. Gave up: one key for both; `--copy-unsafe-links`, which leaves broken links on the client.
- **V578** A site updates its Heimdall by `git pull --ff-only` from the pushed repository: the site holds no edit of its own. Gave up: a `site update` that rsyncs `.git` from the lab PC.
- **V579** (went with Heimdall 3) `run --on`'s escape from a twin's edit is `--overwrite-twin`: `run --overwrite` already answers a Run's question, and is passed on to the twin as typed. `site send` keeps `--overwrite`, as design 19 P4 named it. Gave up: one `--overwrite` for both.
- **V580** `retrieve` fetches links as files (`--copy-links`): rooted at the twin, a pooled point's library link is inside the transfer, and `--copy-unsafe-links` would keep it a broken link here. `--library` keeps links and fetches the library. Gave up: `--copy-unsafe-links`.
- **V581** The twin's own views go through one pass-through, `heimdall site do <site> -- <command>`, with a terminal, rather than `--on` on each of `status`, `log` and `runs`. A dropped master ends the command with its reconnect line (19 P4's "not yet specified"). Gave up: a site flag on every view.
- **V582** The sites code is in `site.py`, its handlers in `cli_house.py`. Datasets outside a work dir are not sent: no work dir reads one, and a site run needing one fails naming the path. Gave up: `sites.py` and `cli_sites.py`.
- **V583** Slurm stays on the host by a relay the shim serves, for Slurm's six commands alone: one path for a submission's chain (each `sbatch` needs the last id), `spread`, the state, cancel and the probe. Gave up: a `submit.sh` run after the image exits, which leaves the entry without its ids.
- **V584** An image's build is `<work>/build-images/<revision>/`, bound as `<work>/build`, since Rivet's and merge's `tool.toml` name `{work}/build/Rivet` in identity, context and env, and a folder inside `build/` would be emptied by `make clean`. Gave up: `<work>/build/<revision>/`.
- **V586** The partition follows the time by a site's table rather than one fixed partition: `hpc`'s default `day` stops at 1 day, so a longer job needed its errand file to know the site's names. The user's `partition` still wins. Gave up: a fixed `partition` per site.
- **V587** `heimdall run` starts or carries out a run, nothing else: a submission's state, cancel and sync are `heimdall runs`', the probe `heimdall utils sites --probe`; the old flags removed outright, on the user's word. Gave up: finding a submission from its errand file.
- **V588** (V619 since) A Slurm worker keeps its events in a file of its own beside its Slurm log, the Run's `run.jsonl` the finish job's: one file cannot hold jobs running at once without a lock across nodes, and a file a job is what a watch follows. Gave up: one `run.jsonl` for a submission.
- **V591** An image host runs a checkout over the image (`--dev`), not a new image per change: the apps are unchanged while the runner moves, and a 4 GB copy per change is gone; records name the checkout's revision, read on the host. Gave up: an image rebuilt per change; git in the image.
- **V618** A first `runs -s` on a Slurm launch is an ask each job heeds within a heartbeat, its points ended cleanly; a second, or `--force`, `scancel`s (design 29). An ask and its signal count once. Gave up: `scancel` first, Slurm's signals over the run's clean stop.

**Heimdall 3: an overseer's job and its foremen**, in place of a submission's pre, worker and finish jobs (V510, V575, V576, V588, V618)

- **V669** The overseer names a foreman when it submits it, so its job and its row are one from the start; every script is written at the launch.
- **V670** A foreman learns of its time limit by `SIGUSR1`, `stop_before` it.
- **V675** `kill` reads the job ids from the Run's records, so a dead overseer cannot block it.
- **V711** A sync's failure is not the Run's; a synced copy holds no key.
- **V713** A foreman job is given up when those up hold enough workers, when it waited past `retire_after` while another is up, or when Slurm says it can never start (the developer's).
- **V720** `[slurm] image` holds only inside the image it names: identities are of its binaries. Replaced V668.
- **V721** A foreman Slurm ends hands its tasks back at no try.
- **V723** A size `sbatch` refuses for good is given up at once; a limit that other jobs fill is waited for.
- **V725** With `spread` the overseer keeps off the nodes that hold a job of yours: one cluster ends a user's jobs on a node together.
- **V732** When that cannot be told, it is said, and the launch goes on.
- **V733** The foremen are kept as many as they were, `sinfo` asked again once a minute.
- **V726** At its time limit the overseer submits its own script again and leaves (the developer's).
- **V727** Five minutes before, by default, so a `time` not two minutes longer is refused.
- **V728** A paused Run is not handed over, as the pause lives in the overseer.
- **V729** A foreman that ended meanwhile is `gone`, not `lost`.
- **V730** What waits for the overseer's job is made to wait for the next one's.
