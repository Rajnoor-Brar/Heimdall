---
id: live-sync
summary: design 19 P5 as built: a site's clients in machine.toml, [slurm] sync, the sync job after the finish job, --sync by hand, the probe's reach row; a site updated by git pull
affects: scale, cluster, settings-cluster
code: framework/runner/site.py, framework/runner/cluster.py, framework/runner/cluster_probe.py, framework/runner/cli.py, framework/schema/run.toml
issue: none
---

# A Run pushed to a client (live)

Round 46 P9, design 19 P5: a site sends a Run's results to an always-on client (the lab PC) when it ends, if a work dir asks.

## Now holds

- **A client** is machine.toml's `[clients.<name>]` on the site: `ssh`, a Host of the site's `~/.ssh/config` (its address, user and the sync key); `inbox`, a folder under the root the key is locked to on the client; `site`, this site's name there (else the host's short name). Other keys are refused (`site.clients`).
- **A work dir asks** with `[slurm] sync = ["lab"]` (any `[slurm]` layer). A name machine.toml does not know is refused when the submission is planned, `--plan` included, before anything is written (`site.checked`).
- **The sync job** follows the finish job, `afterany`: 1 CPU, `[slurm.sync_job]`'s resource keys over `[slurm]`'s, 30 minutes unless that table says. It runs `heimdall runs --sync <A>/<E>/<R>`, as one does by hand to send again (round 47 P0; once `heimdall run … --with slurm --sync`).
- **What is sent** (`site.sync`): into `<client>:<inbox>/<site>/<work name>/`, laid out as `retrieve` lays it out, `records/<A>/<E>/<R>/` without `logs/`, then the Run's `results/` and `reports/`. Every link is sent as what it names (`--copy-links`), so a pooled point's library link arrives as a folder holding the entry (X5). `--partial`, no `--delete`, `ssh -o BatchMode=yes`, three tries 1, 4 and 16 minutes apart. Then `sync.toml` beside the record, in a second transfer of its own: the site, the work dir, the Run, the submission's stamp, the time and the site's Heimdall revision. A reader trusts a Run that `sync.toml` names.
- **The outcome** goes into the submission's `jobs.toml`, `synced = { lab = "done" | "failed: <rsync's last line>" }`; `heimdall runs <A>/<E>/<R>` prints `synced to lab: …` and the sync job's line. The sync job exits 1 when a client failed. The Run's verdict stays the finish job's.
- **The probe** (`--probe`) has a row `reach client <name>` for each client of machine.toml, on the login node and on the probe's node: the client's ssh port as `ssh -G <Host>` resolves it, opened over TCP in 5 seconds.

## Updating Heimdall on a site

- **A site's checkout is updated by `git pull --ff-only`** in it, and never edited there. Its `origin` is the repository the lab PC pushes to.
- **What a pull may ask next** is the developer's to run, each named by what changed: `heimdall utils build` when an app's sources changed (it reruns their points, as a binary's hash is in each identity); `stack build` when recipes changed (`stack status` says `changed`); the venv when requirements changed (the import error names the package).
- `sync.toml` records the site's revision, so a client can say when a Run was made by a Heimdall other than its own (P11's reading of the inbox).
- Design 21's `site update` is replaced by this.

## Decisions

- **V578** A site updates its Heimdall by `git pull --ff-only` from the pushed repository (round 46 P10, gate 3 item 6): the site holds no edit of its own, and what a pull asks next stays the developer's. The section is here, not in `cluster-hpc.md` as P10.1 named it: that page is at the live pages' cap. Gave up: design 21's `site update` (an rsync of `.git` from the lab PC).
- **V577** `[slurm] sync` names the clients, and the sync job's resources are `[slurm.sync_job]` (round 46 P9.1). Design 19 P5 gave `sync` both meanings, a list and a table, which one TOML key cannot hold. The code is in `site.py` (rank 4), as a new module needs a row in the stable runner page's rank table. Links are sent with `--copy-links` rather than X5's `--copy-unsafe-links`: a staging tree of links (`records/<A>/<E>/<R>` → the Run) puts a library link's target inside the sent tree, where `--copy-unsafe-links` would keep it a link that is broken on the client. Gave up: one key for both, and the Run sent from its own folder in three transfers (rsync 3.1 on `hpc` makes no missing parents).

## Stable pages need

- `scale` § cluster: `[slurm] sync`, `[slurm.sync_job]`, `--sync`, machine.toml's `[clients]`, the key set up once (`authorized_keys`' `restrict,from=…,command="rrsync -wo <root>"`); `runner`'s rank table: `site.py`'s job now includes a site's clients.
