# 07 · Driving clusters from a client work dir

The developer's proposal (2026-12-02): cluster commands use an ssh profile set in a TOML or by a flag, several clusters each with its work dir target; a `cluster/<name>/` folder in the client's work dir where cluster commands are coordinated; `run` syncs execution records; a `retrieve` command syncs results, records, reports, optionally the library; a `unify` command merges a cluster's results and records into the client's work dir. Today nothing reaches another machine: every command is local, and `runs -w` reads sockets in the local `/tmp` (`events.py:102`).

## What the code fixes for it

- **A Run's number is the work dir's.** `serials.choose` (`serials.py:129-165`) takes the newest Run of a label whose recorded baseline matches, else a new number; the baseline holds each tool's `exe_sha256` (`serials.py:69`). The cluster's `Demo/jets/03` and the client's `Demo/jets/03` can be other Runs: `unify` renumbers.
- **Identities are the binaries'.** Paths in an identity are portable (`{work}`, `{apps}`, `{machine}`: `paths.py:521-584`), `exe_sha256` is not (`tools_argv.py:34`). A native cluster build (routes A, C) never shares a point with the lab PC: its points come over as another machine's, and libraries do not pool (I-175's reason). **The same image on both ends** (route B) gives the same identities: then a cluster's points *are* the client's, a client plan skips them, and a library merge pools. That is the strongest case for the image so far.
- **Packing exists.** `heimdall u-lib archive` packs an Assignment (records with its library, results, reports, configs and modules) and `reinstate` unpacks one, but only into an Assignment that holds nothing (`cli_parse.py:419-432`). `unify` is that, into a non-empty one.
- **The name `cluster` is taken** inside a Run: `records/<A>/<E>/<R>/cluster/` holds its submissions (`cluster.py:56`), and `cluster` is a reserved word for sweeps (`sweep.py:84`) and `clean` (`house_clean.py:35`). The client's folder should have another name: `remotes/<name>/`.

## The design, as proposed and refined

**Where a cluster is described:**

```toml
# machine.toml (the client's Himinbjorg): the sites this device reaches
[remotes.hpc]
ssh   = ["hpc", "hpc-ts"]        # Hosts of ~/.ssh/config, tried in order: the direct one, then one through a jump
                                 # (ProxyJump: a Tailscale node, a gateway); user, key, ControlMaster are ssh's
route = "native"                 # "native" (A, C: Heimdall there in $HEIMDALL, Himinbjorg in $HIMINBJORG) or "image"
heimdall   = "~/Github/Heimdall" # native: the checkout there
himinbjorg = "~/Himinbjorg"
[remotes.param]
ssh   = ["param"]
route = "image"
image = "~/images/core-conda.sif"

# heimdall.toml (this work dir): where its twin is on each site
[remotes.hpc]
work = "/users/home/v25034/work/high-energy"
```

**Fallback profiles** (the developer's word, 2026-12-02): `ssh` is a list, tried in order, each with `BatchMode` and a short `ConnectTimeout` (`[remotes] connect_timeout = 8`, seconds); the first that connects is used, and kept for the next commands (`<HIMINBJORG>/remotes/<site>.toml`: which profile, since when) until it fails, then the list is tried from the top again. Every hop is ssh's (`ProxyJump`, `ProxyCommand` in `~/.ssh/config`); Heimdall only names Hosts. After connecting, the site is checked to be the same: its twin's `heimdall.toml` names this work dir, so two profiles that reach different machines are caught. `heimdall utils remotes` tries each profile of each site and says which connect, how fast, and which is in use. `--via <profile>` forces one.

`--on hpc` picks one; `[run] on = "hpc"` in a work dir makes it the default. `heimdall utils remotes` lists them, with each site's reachability and route.

**One work dir, one twin a site** (the developer's word, 2026-12-02: "one instance of a workdir on both client and cluster"): a work dir and its twin on a site are one work dir, the same name and the same repository; a work dir has at most one twin a site, named by `[remotes.<name>] work`. `heimdall remote init hpc` makes it there (`heimdall setup` and a clone of the work dir's repository, or the three input folders sent), and refuses a target that is another work dir. Each twin records the other in its `heimdall.toml`, so a command on the site knows its client.

**`remotes/<name>/` in the client's work dir,** one owner per folder: the client owns `configs/`, `modules/`, `tools/`; the cluster owns what it makes; the client's mirror of it is `remotes/<name>/`, laid out as a work dir's own (`records/`, `results/`, `reports/`, optionally `library/`), plus `submissions/` (each submission's `jobs.toml`, scripts and the registry entry) and `sync.toml` (what was sent and fetched, when, at which revision).

**The commands:**

| Command | Does | Moves |
|---|---|---|
| `heimdall run X [cfg] --on hpc` | sends the inputs, runs `heimdall run` (or the submission) on the site, mirrors the submission's record | up: `configs/`, `modules/`, `tools/`; down: the submission's record |
| `heimdall runs`, `status`, `runs -w`, `runs -s`, `log` | as for a local run; a remote one through one ssh call a site (`squeue`, the markers) | nothing kept |
| `heimdall retrieve hpc [A[/E[/R]]] [--library] [--logs]` | fetches the site's products into `remotes/hpc/` | down: `records/`, `results/`, `reports/`; `library/` and logs when asked |
| `heimdall unify hpc A/E/R` | makes a fetched Run the client's own: copied into `records/` and `results/` under the client's next free number, its provenance naming the site and its number there | within the client |

**Inputs up:** by git (the work dir's own repository: the commit sent is recorded with the submission, so a Run says exactly what it ran) or by rsync of the three input folders. **Outputs down:** rsync, never edited on the client.

**Reading without unifying:** plot, status, diff and overlay address a fetched Run where it is, as `hpc:Demo/jets/03`, so a comparison across machines needs no copy. `unify` is for making a cluster's Runs the client's own (before a cluster account ends, or to draw them with the client's).

## What `unify` must decide

- **Numbers:** a new one on the client, the site's in its provenance (`unified_from = "hpc:Demo/jets/03"`).
- **Identities:** kept as made. Native-built points are another machine's: the client's plan never skips them, and its `--as-configured` refuses them as changed, as C2's check does. Image-built ones from the client's own image are the client's.
- **The library:** merged only where identities can match (the same image); otherwise refused with the reason, as I-175 found.
- **Formats:** the records' `record.FORMAT` and the Heimdall revisions on both ends compared first; a newer site's records into an older client refused.
- **Marks, labels, plot documents** that name the site's numbers: rewritten to the new number, or the Run's plot document drawn again.

## Questions for the design plan

- **Q10 · The model.** (a) the client drives (this file), the login node for what the client cannot do; (b) the login node only. **Recommend (a),** built after rounds A and B make the cluster itself work: the client is a layer over a working site.
- **Q11 · Inputs up.** (a) git (the commit recorded); (b) rsync. **Recommend (a),** with (b) for a work dir that is not a repository.
- **Q12 · The folder's name.** `remotes/<name>/`, since `cluster` is taken inside a Run, reserved for sweeps and for `clean`. **Recommend.**
- **Q13 · Reading fetched Runs in place** (`hpc:A/E/R`) before or instead of `unify`. **Recommend both:** in place first, `unify` when asked.
- **Q15 · The twin's making.** (a) `heimdall remote init <site>` clones the work dir's repository there and runs `setup`; (b) the user makes it by hand and names it. **Recommend (a),** refusing a target that is another work dir.
- **Q14 · A local Heimdall on the client.** Needed for `retrieve` and `unify` and to draw fetched Runs; not for driving. **Recommend:** the client is a full Heimdall (the lab PC is), and a stack-less client (a laptop) can drive and fetch, drawing what it fetched once it has the plot stage.

**Closed when:** from the lab PC, `heimdall run Demo/jets --on hpc` submits, `heimdall runs` shows the submission's progress, `heimdall retrieve hpc Demo/jets` fetches it into `remotes/hpc/`, `heimdall plot hpc:Demo/jets/01` draws it, and `heimdall unify hpc Demo/jets/01` makes it the client's next Run with its provenance naming the site.
