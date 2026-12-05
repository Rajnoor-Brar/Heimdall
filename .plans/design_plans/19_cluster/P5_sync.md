# P5 · Results pushed to an always-on client; updating a site

A site sends a Run's results to a client that is always on (the lab PC) when the Run ends, if a work dir asks for it; and Heimdall on a site is updated by `git pull`. The developer's asks of 2026-12-05 ("configure heimdall on cluster to recognise clients, specifically always on clients, so that it can trigger rsync from its end at end of a run and sync automatically if configured so"; "simple git and pull would suffice"). Gate 3 in [00_Plan](00_Plan.md), answered 2026-12-05: every item as recommended.

## Context

- **A submission is three jobs chained by dependencies** (`cluster.py:296-392`): pre, the points array (`afterok` on pre), finish (`afterany` on the points), each written as `<job>.sbatch` into `records/<A>/<E>/<R>/cluster/<stamp>/` and its ids kept in the submission's record (`keep`, `cluster.py:353`). Each job's keys are `[cluster]`'s with `[cluster.pre]` or `[cluster.finish]` over them (`job_settings`, `cluster.py:90`). A fourth job is one more entry in `jobs` and in `previous`.
- **What a Run leaves in a work dir:** `records/<A>/<E>/<R>/` (`points/` precious, `logs/` safe to delete, `plots/`, `config/`, `cluster/`), `results/`, `reports/` (`paths.py:319-341`). P4's `retrieve` lays a site's Run out the same way under `sites/<site>/`.
- **Nothing in Heimdall runs rsync or ssh today** (`grep rsync framework/runner` finds nothing). rsync on `hpc` is 3.1.3, on the lab PC 3.5.2, with `rrsync` at `/usr/bin/rrsync`.
- **Reach, measured 2026-12-05:** `hpc`'s login node and node n87 open the lab PC's port 22 at its institute address 172.19.7.227 (wifi, `wlx…`); the lab PC's Tailscale address (100.76.90.93) is not reached from `hpc`. n76 has no DNS and is excluded by machine.toml's `sbatch` already.
- **A work dir's name** is `heimdall.toml`'s `[work] name`, else its folder's name (`paths.py:111`); the same file is sent to a twin (P4), so a site and a client agree on it.
- **Design 19 said otherwise in three places,** each brought to gate 3:
  - D17, "the client drives": here the site starts a transfer.
  - D21, `heimdall site update <site>`: the developer now wants plain `git pull`.
  - "Never write into the developer's work dirs, or a twin of one, outside a command the developer runs": a push lands outside every work dir (G3-3), so this still holds.
- **`hpc`'s checkout has no remote to pull from:** its `origin` is `~/heimdall.bundle`, from the first copy; P1's rounds updated it by rsync of `.git` and `git reset --hard`. `https://github.com/Rajnoor-Brar/Heimdall` is public and `hpc` reads it (`git ls-remote`, 2026-12-05).

## The design

**A client, on the site** (machine.toml: how this site reaches it):

```toml
[clients.lab]
ssh   = "lab"                     # a Host of the site's ~/.ssh/config (address, user, key: the sync key)
inbox = "Himinbjorg/inbox"        # on the client, relative to the rrsync root its key is locked to
```

**A work dir asks** (heimdall.toml, or any `[cluster]` layer): `[cluster] sync = ["lab"]`. With none, nothing is sent: a site sends only where told.

**The sync job.** `heimdall cluster` (and `run` on a login node, round 39) adds a fourth job after the finish job, `--dependency=afterany`: one CPU, `[cluster.sync]` resource keys over the others, a default `time` of 30 min. It runs `heimdall cluster <A>/<E>/<R> <cfg> --sync`, which for each client:
- rsyncs the Run into `<inbox>/<site>/<work name>/`, laid out as `retrieve` lays it out: `records/<A>/<E>/<R>/` without `logs/`, and the Run's `results/` and `reports/`. No `--delete`, `--partial`, with three tries 1, 4 and 16 min apart;
- writes `sync.toml` beside it last: the site, the Run, the time, the site's Heimdall revision and the submission stamp. A reader trusts only a Run that `sync.toml` names;
- says each client's outcome in its log and in the submission's record (`synced = {lab = "done" | "failed: …"}`), which `--status` prints.

A sync that fails never fails the Run: the Run's verdict is the finish job's.

**By hand:** `heimdall cluster <A>/<E>/<R> --sync` on the site sends again (a client that was off). rsync sends only what changed.

**The key** (set up once, by the developer, at P5's milestone; the steps in the live doc):
- On the site: `~/.ssh/heimdall_sync`, ed25519, no passphrase, because a batch job uses it.
- On the client: in `authorized_keys`, `restrict,from="<the site's addresses>",command="rrsync -wo <root>"`. The key can then only write under one folder, cannot read and has no shell.

**The probe** gets one row: "reach client lab", meaning the client's port 22 from the login node and from the probe's node.

**Reading on the client.** A pushed Run is in `<Himinbjorg>/inbox/<site>/<work name>/`, outside every work dir. P4's `retrieve <site>` takes it from there when `sync.toml` is newer than the twin's last answer. Until P4, the files are read where they are. `unify` stays the developer's command (D2).

**Updating Heimdall on a site.** The update is `git pull --ff-only` in its checkout, and there is no command for it. A checkout with local edits refuses, and is never edited on the site. The live doc lists what a pull may ask for next, each run when the developer chooses:
- `heimdall utils build`, if apps' sources changed: it reruns their points;
- `bifrost`/`stack build`, if recipes changed (`stack status` says "changed");
- the venv, if requirements changed (the error names the package).

`sync.toml` records the site's Heimdall revision, and the client says so when it differs from its own. `hpc`'s `origin` becomes GitHub's.

## Checks

- **Tests:**
  - stub `sbatch`, `rsync` and `ssh` first on PATH (as in `test_site.py`);
  - the sync job's script and its `afterany` on the finish job;
  - no job without `sync`;
  - `--sync` by hand;
  - a failing rsync recorded, the Run's verdict untouched;
  - `logs/` left out;
  - `sync.toml` written last;
  - `--status`'s line;
  - a client not in machine.toml refused at `--plan`.
- **On `hpc`, the Demo** with `sync = ["lab"]`:
  - its results appear in the lab PC's `~/Himinbjorg/inbox/hpc/<demo>/` with no command typed on the lab PC;
  - the key cannot read (`rsync hpc-key lab:… .` refused) and cannot open a shell;
  - a second run with `Host lab` pointed at a closed port records `failed`; with the port restored, `--sync` by hand sends it. Nothing on the lab PC is stopped.
- **Update:** `git pull --ff-only` on `hpc` from GitHub, from `751b3ec` to the pushed head.

## Milestone

The Demo synced to the lab PC by itself, and `hpc` updated by `git pull`. **Pause here.**

## Not yet specified

- The site's addresses for `from=`: read from the lab PC's sshd log after the first connection, at the phase.
- Whether the lab PC's 172.19.7.227 is a fixed lease: unknown to the developer (G3-5). A change is one line in `hpc`'s `~/.ssh/config`; the probe's "reach client lab" row is the first to show it.
