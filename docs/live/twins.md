---
id: live-twins
summary: design 19 P4 as built: [sites] in machine.toml and heimdall.toml, profiles and the master, the twin, run --on, retrieve, <site>:A/E/R, unify
affects: scale, cluster, runs-listing
code: framework/runner/site.py, framework/runner/cli.py, framework/runner/cli_house.py, framework/runner/cli_parse.py, framework/runner/runs.py
issue: none
---

# A work dir's twins on sites (live)

Round 46 P11, design 19 P4: from the lab PC, a work dir's twin on a site is made, sent to, run in, watched, fetched from and unified.

## Now holds

- **A site** is machine.toml's `[sites.<site>]`: `ssh`, the Hosts of `~/.ssh/config` tried in order (a string or a list); `with` (`direct` or `slurm`, the default for `--on`); `route` (`native`: `heimdall` is the site's checkout and its `gjallarhorn.sh` is sourced; `image`: `heimdall` is the image's shim); `heimdall` (`~/Github/Heimdall` unless given); `himinbjorg` (exported when given). `[sites]` itself holds `connect_timeout` (8 s) and `retrieve_warn` (1 GB). The work dir's heimdall.toml says where its twin is: `[sites.<site>] work = "<folder there>"`, and nothing else. Any other key is refused (`site.sites_settings`, `site.site`).
- **Connecting** (`site.connect`): the profile kept in `<Himinbjorg>/sites/<site>.toml` first, then the others in order, each with `ConnectTimeout`; `--via <profile>` tries that one alone. Every ssh goes through a master in `<Himinbjorg>/sites/` (`ControlMaster=auto`, `ControlPersist=10m`), `BatchMode` unless a terminal is there, so a password or a second factor is asked once. The one that answers is kept. Its answer carries the site's Heimdall revision and the twin's heimdall.toml, whose `[work] name` must be this work dir's: two profiles that reach different machines are caught. None answering is refused, naming each profile's last line.
- **`heimdall utils sites [<site>]`** tries each profile with `true`, says which answer, in how many seconds, and which is in use. It exits 1 when none answers.
- **`heimdall site init <site>`** refuses a folder holding another work dir's heimdall.toml, or holding files and no heimdall.toml; then it sends.
- **Sending** (`heimdall site send <site>`, and each `run --on`): `configs/`, `modules/`, `tools/` and `heimdall.toml`, by `rsync -aR --delete` through the master. The twin's `.heimdall/sent.toml` is written last: each file's sha256, this host, this work dir's path, the Heimdall revision and dirty flag, and the time. Before sending, the twin's files are hashed there (`sha256sum`). A file changed, added or removed since the manifest refuses the send, naming the first five; `--overwrite` sends anyway (`--overwrite-twin` on `run --on`). A manifest from another host or work dir is said: `note: last sent from <host> (<work>) at <time>`. A different Heimdall revision on the site is said, never refused.
- **`heimdall run … --on <site> [--with slurm] [--via P] [--overwrite-twin]`** (`site.on_site`) sends, then runs in the twin the command line as typed, without `--on`, `--via` and `--overwrite-twin`. A config named by its path is named from the work dir. With slurm (`--with slurm`, or the site's `with`) it is submitted there; else it runs with `--detach`. Its output is printed here. An entry of kind `site` is written here: `site`, `twin`, `twin_id` (read from the twin's `configured:` line), `run`, `argv`.
- **`heimdall runs`** first reads each site's running entries (`site.refresh`), with one `heimdall runs --json --month` in the twin a site. An ended twin run ends the entry here with its state and counts. One still running shows `on <site>: <its state>`, in the current list as a submission is.
- **`heimdall site do <site> -- <command>`** runs a heimdall command in the twin with this terminal (`status`, `log`, `runs -w`, `runs -s`, `--pause`). A connection that drops (ssh's 255) ends with the line that reconnects: `the connection to <site> dropped; again: heimdall site do <site> -- …`.
- **`heimdall retrieve <site> [A[/E[/R]]] [--library] [--logs] [--plan] [--yes]`** (`site.retrieve`) fills `sites/<site>/`, laid out as a work dir and never edited.
  - First the inbox: a Run the site pushed into `<Himinbjorg>/inbox/<site>/<work name>/` (live-sync) whose `sync.toml` is newer than the last fetch is copied, and said with its Heimdall revision.
  - Then the twin: its `records/`, `results/` and `reports/` under the target. It is fetched without `records/…/logs/` unless `--logs`, and with the library when `--library`.
  - Links come as the files they name, unless `--library`.
  - The size is said first. `--plan` stops there. Past `retrieve_warn` it asks on a terminal, and `--yes` skips the asking.
  - `sites/<site>/sync.toml` says the site, the twin, when, the site's revision, and every target fetched so far.
  - When the site answers on no profile but the inbox had a Run, the inbox's alone are kept, and this is said.
- **`<site>:A/E/R` is read in place** by any command (`site.read_in_place`, before the command runs): records, results and reports become `sites/<site>/`'s for that command. One site a command.
- **`heimdall unify <site> A/E/R [--as A/E/R]`** copies a fetched Run into this work dir's `records/`, `results/` and `reports/`.
  - It takes the next free number of its Errand here (over records and results), or the one named. Links are copied as files.
  - The Run's `.toml`, `.json` and `.yaml` files naming `A/E/R` are rewritten to the new name.
  - `unified.toml` beside the record says `unified_from = "<site>:A/E/R"`, the site's revision and the time.
  - Refused: a Run never fetched; a record format newer than this Heimdall's; a target that holds a Run.
  - The points keep the site's identities, and the library is never merged.

## Decisions

- **V579** `run --on`'s escape from a twin's edit is `--overwrite-twin`: `run --overwrite` already answers a Run's question, and is passed on to the twin as typed. `site send` keeps `--overwrite`, as design 19 P4 named it. Gave up: one `--overwrite` for both.
- **V580** `retrieve` sends links as files with `--copy-links`, not X5's `--copy-unsafe-links`. Under `-R` the transfer is rooted at the twin, so a pooled point's library link is inside it, and `--copy-unsafe-links` would keep it a link that is broken here. `--library` keeps links and fetches the library beside them. Gave up: `--copy-unsafe-links`.
- **V581** The twin's own views go through one pass-through, `heimdall site do <site> -- <command>`, with a terminal, rather than `--on` on each of `status`, `log` and `runs`. A dropped master ends the command with its reconnect line (19 P4's "not yet specified"). Gave up: a site flag on every view.
- **V582** The sites code is in `site.py`, and the handlers in `cli_house.py`: a new runner module needs a row in the stable runner page's rank table, and that page is not ordered edited. Datasets outside a work dir (19 P4's "not yet specified") are not sent: none of the developer's work dirs reads one from outside, and a run on the site that needs one fails, naming the path. Gave up: `sites.py` and `cli_sites.py`.

## Stable pages need

- `scale` § sites: `[sites]` in both files, the profiles and the master, `site init|send|do`, `run --on`, the `site` entry in `runs`, `retrieve` with the inbox, `<site>:A/E/R`, `unify`.
- `runner`'s rank table: `site.py` now holds a client's sites as well as a site's clients.
- `layout`: heimdall.toml's `[sites.<site>] work`; `sites/<site>/` in a work dir.
