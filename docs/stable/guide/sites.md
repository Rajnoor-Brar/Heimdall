---
id: sites
summary: running from this machine on another: a site and its profiles, the twin work dir, site init|send|do, run --on, retrieve and the inbox, reading <site>:A/E/R in place, unify
code: framework/utilities/fetched/fetched.py, framework/core/offices/site.py, framework/core/cli/rec.py, framework/core/cli/lib.py, framework/utilities/reproduce/reproduce.py, framework/core/cli/commands.py
---

# Sites

A **site** is another machine that runs this work dir's studies, in a **twin**: a work dir there holding this one's configs, modules and tools. A Slurm site runs them as [submissions](slurm.md).

**On this page:** [Connecting](#connecting) · [Sending and running](#sending-and-running) · [Fetching](#fetching)

```toml
# machine.toml (this machine's)
[sites.hpc]
ssh   = ["hpc", "hpc-vpn"]       # Hosts of ~/.ssh/config, tried in order
with  = "slurm"                  # direct or slurm: the default for --on
route = "native"                 # native: the site's checkout; image: the image's shim
```

```toml
# heimdall.toml (the work dir's)
[sites.hpc]
work = "/users/me/studies/jets"  # where its twin is
```

`heimdall` (the site's checkout, `~/Github/Heimdall` unless given) and `himinbjorg` are a site's other keys; `[sites]` holds `connect_timeout` and `retrieve_warn`. Any other key is refused.

## Connecting

The profile last kept (`<Himinbjorg>/sites/<site>.toml`) is tried first, then the others, each with a connect timeout; `--via <profile>` tries that one alone. Every ssh goes through one master a site (kept 10 minutes), so a password or a second factor is asked once. A profile's answer carries the site's Heimdall revision and the twin's `heimdall.toml`, whose `[work] name` must be this work dir's: two profiles that reach different machines are caught. `heimdall utils sites [<site>]` tries each profile and says which answers, in how many seconds; `heimdall utils sites [<site>] --probe` checks the site's Slurm from a node ([cluster](../setup/cluster.md)).

## Sending and running

- **`heimdall site init <site>`** makes the twin, refusing a folder holding another work dir's `heimdall.toml`, or files and none.
- **`heimdall site send <site>`** sends `configs/`, `modules/`, `tools/` and `heimdall.toml`, and writes the twin's `.heimdall/sent.toml` last: each file's sha256, this host, this work dir and the Heimdall revision. A twin file changed, added or removed since is refused, naming the first five; `--overwrite` sends anyway. A manifest from another host or work dir is said, and so is a different Heimdall revision on the site; neither is refused.
- **`heimdall run … --on <site>`** sends (`--overwrite-twin` past a twin's edit), then runs the command line as typed in the twin: submitted with Slurm (`--with slurm`, or the site's `with`), else detached. Its output is printed here, and an entry of kind `site` is written here; `heimdall runs` reads each site's running entries first: one still running shows `on <site>: <its state>`, and one ended ends this entry with its state and counts.
- **`heimdall site do <site> -- <command>`** runs a heimdall command in the twin with this terminal (`status`, `log`, `runs -w`, `runs -s`, `--pause`). A dropped connection ends with the line that reconnects.

## Fetching

- **`heimdall retrieve <site> [A[/E[/R]]] [--library] [--logs] [--plan] [--yes]`** fills `sites/<site>/`, laid out as a work dir and never edited. First the inbox: a Run the site sent (`[slurm] sync`) into `<Himinbjorg>/inbox/<site>/<work name>/` and not fetched yet is copied. Then the twin's records, results and reports, without the logs unless `--logs`, links fetched as the files they name unless `--library` fetches the library beside them. The size is said first; past `retrieve_warn` it asks, and `--yes` skips the asking. When the site answers on no profile, the inbox's Runs alone are kept, and said.
- **`<site>:A/E/R`** is read in place by any command: its records, results and reports are `sites/<site>/`'s for that command.
- **`heimdall unify <site> A/E/R [--as A/E/R]`** copies a fetched Run into this work dir under the next free number of its Errand (or the one named), its files naming `A/E/R` rewritten, `unified.toml` saying where it came from. The points keep the site's identities, and the library is never merged. A Run never fetched, a newer record format, or a target holding a Run is refused.
