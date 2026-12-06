# P9 · Results pushed to the lab PC (design 19 P5)

The design is [19 P5](../../design_plans/19_cluster/P5_sync.md), under the new names: `[slurm] sync`, `[slurm.sync]`, `heimdall run <A>/<E>/<R> --with slurm --sync`. Gate 3 items 1–5 and 7.

**P9.1 The code** (M).
- `[clients.<name>]` in machine.toml (`ssh`, `inbox`), and `[slurm] sync = [<client>, …]`.
- A client not in machine.toml is refused at `--plan`.
- The sync job comes after the finish job (`afterany`, 1 CPU, `[slurm.sync]` over `[slurm]`, 30 min by default). It runs `heimdall run <A>/<E>/<R> --with slurm --sync`, which for each client:
  - rsyncs `records/<A>/<E>/<R>/` without `logs/`, plus `results/…` and `reports/…`, into `<inbox>/<site>/<work name>/`;
  - uses `--copy-unsafe-links` (X5), `--partial`, no `--delete`, three tries 1, 4 and 16 min apart;
  - writes `sync.toml` last;
  - records the outcome in `jobs.toml` (`synced`), printed by `--status`.
- A failing sync never changes the Run's verdict.
- Acceptance: 19 P5 § Checks' tests, plus a pooled point (a library link) arriving as a real folder with its files.
- Check: `python -m pytest -q tests/runner/test_sync.py tests/runner/test_cluster.py`.
- Files: `cluster.py` (or `cluster_sync.py`), `cli_parse.py`, the schema (own hunks), `tests/runner/test_sync.py` (new). Stub `rsync`, `ssh`, `sbatch` first on PATH.

**P9.2 The probe's row** (XS): "reach client lab", meaning the client's port 22 from the login node and from the probe's node.
- Check: `python -m pytest -q tests/runner/test_cluster_probe.py`.

**P9.3 The key and the client** (S, gate 3 item 7). On `hpc`:
- `ssh-keygen -t ed25519 -N "" -f ~/.ssh/heimdall_sync`;
- `~/.ssh/config` backed up, and `Host lab` added (HostName 172.19.7.227, the lab PC's user, IdentityFile `~/.ssh/heimdall_sync`, IdentitiesOnly yes);
- `machine.toml` backed up, and `[clients.lab] ssh = "lab", inbox = "Himinbjorg/inbox"` added.

On the lab PC:
- `~/.ssh/authorized_keys` backed up;
- one line added: `restrict,from="<hpc's addresses>",command="rrsync -wo <home>" <the key>`. The addresses are read from the lab PC's sshd log after one connection with the key, before `restrict` is added, or from `hpc`'s login and node addresses (`hostname -I` on each).
- `~/Himinbjorg/inbox/` is made.

Each command and backup path goes in Progress.

**P9.4 The milestone** (S).
1. The Demo with `[slurm] sync = ["lab"]`: its Run appears in the lab PC's `~/Himinbjorg/inbox/hpc/<demo>/` with nothing typed on the lab PC, `sync.toml` last.
2. The key cannot read (`rsync -e "ssh -i ~/.ssh/heimdall_sync" lab:x .` refused) and opens no shell.
3. `Host lab` is pointed at a closed port, and a second run records `failed`. The port is restored, and `--sync` by hand sends it. Nothing on the lab PC is stopped.

- Check: the above, in Progress.

Blocked by: P8. Log:
- 2026-12-06: P9.1 and P9.2 built while P8.2's workers queued behind the developer's Sherpa jobs (the step's own allowance). `site.clients`/`checked`/`sync`, the sync job in `cluster.submit`, `--sync` in `run`'s parser and `_cluster_record`, `synced` in `--status`, `[slurm] sync` and `[slurm.sync_job]` in the schema, the probe's `reach client <name>`. Checks: `tests/runner/test_sync.py` (7), `test_cluster.py`, `test_cluster_probe.py` (with the new row's test), `test_imports`, `test_sizes`, `test_docs`.
- 2026-12-06: P9.3 done. On `hpc`: `ssh-keygen -t ed25519 -N "" -C heimdall-sync-hpc -f ~/.ssh/heimdall_sync`; `~/.ssh/config` had none, and was made with `Host lab` (HostName 172.19.7.227, User rajnoor, IdentityFile `~/.ssh/heimdall_sync`, IdentitiesOnly yes, BatchMode yes); `~/.ssh/known_hosts` backed up (`.bak-20261206`) and given the lab PC's ed25519 host key, its fingerprint `SHA256:gqUr4tes…Hjk` checked against the lab PC's own; `~/Himinbjorg/machine.toml` backed up (`.bak-20261206-sync`) and given `[clients.lab] ssh = "lab"`, `inbox = "Himinbjorg/inbox"`. On the lab PC: `~/.ssh/authorized_keys` backed up (`.bak-20261206`), the key added as `restrict,from="10.8.1.19",command="/usr/bin/rrsync -wo /home/rajnoor"`; `~/Himinbjorg/inbox/` made. The address: `ss` on the lab PC saw the login node come from `10.8.1.19`, and a node's route to the lab PC goes through the login node (`ip route get` on `n78`: via 192.168.1.199), so one address covers both. Checked: a write from the login node and from a job on `n78` (178786 before `from=`, 178787 after) arrive; a read is refused (`reading from write-only server is not allowed`); a command is refused (`SSH_ORIGINAL_COMMAND does not run rsync`).
- 2026-12-06 23:40: **P9.4's milestone, in part.** The workers (178796) completed; the sync job (178798, `afterany` on the finish) completed, and the Run is in the lab PC's inbox: `~/Himinbjorg/inbox/hpc/heimdall-demo/records/Demo/jets/22_p9_sync` and its results. The finish job (178797) failed in the statistics stage: `ModuleNotFoundError: No module named 'scipy'` (`stats/analyses/rankstats.py`), as `hpc`'s base predates scipy in `recipes/base.toml`; P12.0's stack build gives it. The failed port was not tried live (a client at a closed port is `test_sync`'s; on `hpc` it means editing `[clients.lab]` and three waits).
