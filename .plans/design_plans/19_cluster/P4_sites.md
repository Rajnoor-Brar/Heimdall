# P4 · Sites, driven from the client

From the lab PC: `heimdall run X --on hpc --with slurm`, the usual views of what runs there, `retrieve` into a snapshot, `unify` when the user chooses. Audit file 07, refined by D1–D3, D7, D17, D20, D21 and gate 2 items 1–3.

## Context

- Nothing reaches another machine today; `runs -w` reads sockets in the local `/tmp` (`events.py:102`).
- A Run's number is chosen by `serials.choose` from baselines holding each tool's `exe_sha256` (`serials.py:69, 129-165`): only the site can number its Runs (D2).
- `u-lib archive` and `reinstate` pack and unpack an Assignment, the latter only into an empty one (`cli_parse.py:419-432`): `unify` is the same copy into a non-empty one, under a number the user picks.
- Identities hash binaries: a native site's points never match the lab PC's; an image's do (07).

## The design

**Where a site is described** (the client's `machine.toml`, then the work dir's `heimdall.toml`):

```toml
[sites.hpc]                       # machine.toml: how this device reaches the site
ssh   = ["hpc", "hpc-ts"]         # ~/.ssh/config Hosts, tried in order (a direct one, then one through a jump)
with  = "slurm"                   # the default for --on hpc
route = "native"                  # or "image"
heimdall   = "~/Github/Heimdall"  # native; image: shim = "~/bin/heimdall"
himinbjorg = "~/Himinbjorg"

[sites.hpc]                       # heimdall.toml: this work dir's twin there
work = "/users/home/<user>/work/<name>"
```

**Connecting** (D7, D20): each profile with `BatchMode` and `ConnectTimeout` (`[sites] connect_timeout = 8`); the first that answers is kept in `$HIMINBJORG/sites/<site>.toml` until it fails. Every connection goes through a master Heimdall opens (`ControlMaster=auto`, `ControlPath` in `$HIMINBJORG/sites/`, `ControlPersist = 10m`): the first one without `BatchMode` when a terminal is there, so a two-factor login is asked once. After connecting, the twin's `heimdall.toml` must name this work dir: two profiles that reach different machines are caught. `heimdall utils sites` tries each profile and says which answer, how fast, which is in use; `--via <profile>` forces one.

**The twin** (D7, gate 2 item 3): `heimdall site init hpc` refuses a target that is another work dir, sends the inputs, writes the twin's `heimdall.toml` naming its client. Heimdall on the site is the bootstrap's (P1) or the image's shim (P3). `heimdall site update hpc` pulls the twin's checkout and says whether apps would rebuild; a rebuild is asked (D21).

**Sending** (gate 2 item 2): rsync of `configs/`, `modules/`, `tools/`, `heimdall.toml`. The twin keeps a manifest of the last send (`<twin>/.heimdall/sent.toml`: each file's hash, the client's host, git revision and dirty flag, the time). Before sending, the twin's files are compared with that manifest: a file changed on the twin since refuses the send, naming it (`--overwrite` to send anyway). A send from another client is allowed and said ("last sent from <host> at <time>"): any clone of the work dir may drive the twin, and the manifest says who did last.

**Running and watching** (D17): `run --on hpc` sends, then runs `heimdall run …` on the twin over the master (`--with slurm`: the submission; direct: detached, as `--detach` does locally). The client's registry gets an entry of kind `site` naming the site, the twin and the twin's own entry id. `runs` shows it by one call a site (the twin's `heimdall runs --json`, batched); `status`, `log`, `-w`, `-s`, `--pause` are the twin's own commands run over ssh with a terminal. Heimdall revisions on the two ends are compared at each send; a difference is said, not refused.

**Retrieving** (D2): `heimdall retrieve hpc [A[/E[/R]]] [--library] [--logs]`: rsync from the twin into `sites/hpc/`, laid out as a work dir (`records/`, `results/`, `reports/`, optionally `library/`), never edited there; `sites/hpc/sync.toml` says what was fetched, when, from which revision. A fetched Run is read in place by `plot`, `status`, `diff`, `overlay` as `hpc:A/E/R`. `--plan` prints the size first; a size over `[sites] retrieve_warn` (default 1 GB) asks.

**Unifying** (D2, D3): `heimdall unify hpc A/E/R [--as A/E/R]`: the fetched Run copied into the client's `records/` and `results/`, under the client's next free number or the one named; its provenance `unified_from = "hpc:A/E/R"` and the site's revision. Refused: a `record.FORMAT` newer than the client's; a target that holds a Run. Identities are kept as made: native points are another machine's, so the client's plan never skips them, and a library merge is refused with that reason unless identities match (the same image). Marks, labels and plot documents naming the site's number are rewritten to the new one. One configuration on two sites is two fetched Runs, unified into two numbers (D3).

## Checks

- Tests: a "site" that is `localhost` through a fake ssh (a real `subprocess.CompletedProcess`), its twin in `forge/scratch/`: init, a send refused after an edit on the twin, a send from a second client allowed and said, `run --on` direct, `retrieve`, `unify` under a new number and under `--as`, `hpc:A/E/R` read in place.
- From the lab PC: 07's closed-when on `hpc` (`run --on hpc --with slurm`, `runs`, `retrieve`, `plot hpc:Demo/jets/01`, `unify`), then once with the Tailscale profile only.

## Milestone

07's closed-when, from the lab PC. **Pause here;** the plan closes after its review.

## Not yet specified

- How `runs -w` over ssh behaves when the master drops mid-watch (it should end with the reconnect command, not hang): tried at the phase.
- Datasets that live outside the work dir: named in `heimdall.toml` and sent, or required on the site already. Decided at the phase from the developer's work dirs' datasets (read, not named here).
