# 19 Clusters and sites

Stage 2 of [work](../../../docs/rules/work.md). Source: the audit [cluster](../../audits/cluster/00_Index.md) (01–07), its measurements on `hpc` and probes of `param` (05), and the developer's decisions made while it was written. Status: **approved 2026-12-02.** Gate 1 answered 2026-12-02 (the developer: "rest design as you recommend, with documented reasons; then we learn from errors as we go"); gate 2 answered the same day, every item as recommended. **P5 appended 2026-12-05; gate 3 answered the same day, every item as recommended.**

## What it makes

Heimdall on a cluster as on the lab PC: `heimdall run X` on a login node with `--with slurm`, or from the lab PC with `--on hpc --with slurm`, and the usual views (`runs`, `status`, `log`, `-w`) for either. Points run in workers that pull them, sized by the user's mix. A site reached natively (route A or C) or through an image (route B), with one set of names for where Heimdall, Himinbjorg and the image are.

| Phase | Builds | Milestone (a pause) |
|---|---|---|
| [P1](P1_hpc.md) · `hpc`, as it is | the bootstrap, the refusals, status and cancel from the record, CPUs per tool, the probe | the Demo's 4 points by today's `heimdall cluster` on `hpc` |
| [P2](P2_run_with_slurm.md) · `run --with slurm`, workers | `cluster` folded into `run`; `[slurm]`; workers in a mix; the submission in the usual views | the Demo on `hpc` as 4×8 + 16×2 workers, watched by `heimdall runs` |
| [P3](P3_image_param.md) · the image, `param` | the 2.17 floor tried first; `HIMINBJORG`; planning inside the image; the shim | the Demo on `param` |
| [P4](P4_sites.md) · sites from the client | `[sites]`, ssh profiles, the twin, `run --on`, remote views, `retrieve`, `unify` | 07's closed-when, from the lab PC |
| [P5](P5_sync.md) · results pushed, sites updated | `[clients]`, `[cluster] sync`, a sync job after the finish job, the locked key; `git pull` as the update | the Demo synced to the lab PC by itself; `hpc` updated by `git pull` |

Later, on evidence (not designed here, each an issue at the close): node-local scratch (A6), notifying (A8, I-144), cost estimates to stop before a point cannot finish (I-145), sizes chosen by the queue (Q8b's (b)), `sbatch --test-only` sizing, quota estimates in `--plan`, Docker (QI5), HTCondor and PBS (I-105).

## Gate 1 (2026-12-02): the answers

The developer's own words first, then "as recommended", each with the reason it stands on.

| # | Decided | Why |
|---|---|---|
| D1 | **`--on` names a site, `--with` how it runs:** `heimdall run X --on hpc --with slurm`. No `--on` is here; no `--with` is the site's own `with`, else direct. | The developer's word. A site is where (here, or over ssh); `--with` is the scheduler. Each is one word a reader can guess. |
| D2 | **A site's Runs are numbered by the site.** `retrieve` copies them as they are into the client's `sites/<site>/`, a snapshot; on the client the user decides, at `unify`, the number or name each takes. | The developer's word (their "Q5"). Planning happens on the site, so only it can number; a snapshot never edits what it copies. |
| D3 | **One configuration on two sites is two Runs,** one in each site's folder, each unified as D2. | The developer's word (their "Q6"). Native builds give other identities on each site, so one Run cannot hold both. |
| D4 | Workers' mix **by the cap** (Q8b (a)): largest size first until its `max_jobs` or `cores` is reached, then the next. | The developer's word; measured on `hpc` (05: 4×8 then 16×2 reached 40 cores, every 8/4 mix 32). |
| D5 | **Build ourselves:** a site's modules (Spack, `module load`) only bootstrap; our own Python and stack after. | The developer's word. |
| D6 | **`HEIMDALL`** is the checkout; **`HIMINBJORG`** replaces `HEIMDALL_MACHINE`; `HIMINBJORG_IMAGE` and `HEIMDALL_IMAGE` inside an image only (QI1). | The developer's naming. |
| D7 | One twin a site for a work dir; a site's ssh is a list of profiles tried in order. | The developer's word (07). |
| D8 | `threads = 0` refused with `--with slurm` (Q2 (a)). | `os.cpu_count()` counts the whole node (measured), and `threads` is in the identity: the login node's count differs from a node's, so nothing would run. |
| D9 | `[cluster] image` refused until P3 (Q4 (a)). | Its jobs hash the image's binaries against a host plan: every point `changed` (C2). |
| D10 | `run --with slurm` replaces `heimdall cluster`, which stays a hidden alias until **2027-01-01** (I-211's date) (Q3 (a)). | A cluster is a place to run, not another command; one date for every alias. |
| D11 | **`[cluster]` becomes `[slurm]`,** read under its old name until 2027-01-01; `scheduler` goes (Q5, S4). | `--with slurm` reads `[slurm]`; a second scheduler (I-105) gets a table of its own, which is what `scheduler = "slurm"` pretended to choose. |
| D12 | CPUs a job asks for: a tool's `cores = 0` (counts none), `[slurm] cpus = N` kept, the sum printed by `--plan` (Q6 (a)). | The developer: a parallel tool whose use is negligible should not cost queue time. |
| D13 | Workers replace the array (Q8 (a)); one size is `sizes = [c]`. | One mechanism; the array is its special case. Pull and array measured a draw (243 s vs 250 s), so nothing is lost. |
| D14 | The bootstrap: a site Python ≥ 3.9 if one is found (PATH, then `module load`), else pixi (static) and its Python, to run `build_stack.py` once (Q7 (a)). | `hpc` has 3.6 and no module; `param` has 3.11 only through Spack. D5 allows a helper. |
| D15 | The base on a site: conda where it solves, with the glibc floor taken from the host (`base_glibc`, default the host's); else the image (Q1). | `hpc` (2.28) solves as it is; `param` (2.17) is to be tried (F1). |
| D16 | The image's entry on a host is a shim it installs (QI2 (a)); Slurm stays on the host, the image writing the submission (QI3 (a)); extending is a new image, an overlay only for trying (QI4 (a)); PDF sets baked, plus a host folder bound in (QI6 (a)); Docker later (QI5). | `param` has no Python for a checkout; binding the host's Slurm into an image breaks across glibcs. |
| D17 | **The client drives** (Q10 (a)); remote views run the twin's own command over ssh; reading a fetched Run in place and `unify` both (Q13); a stack-less client may drive and fetch (Q14). | The client is a layer over a site that works by itself: nothing remote is new code but sending, fetching and unifying. |
| D18 | **Workers end by Slurm's warning:** each worker is sent `SIGUSR1` `[slurm] stop_before` before its time limit; a worker's pause ends it once its running points end. | `SIGUSR1` is already a pause: no point more starts, running ones end (`stopping.py:13`). A paused worker would otherwise hold its CPUs idle until the limit. |
| D19 | **Points are shared between workers by `PointLock`,** as two sessions on one machine share them today (`execute.py:487-494`): a worker is `heimdall run <A>/<E>/<R> --as-configured` with its allocation as its budget. | No new claim mechanism: the lock exists, names its holder's host and pid (`record.py:416`), and the kernel frees it when the holder dies. Needs `flock` across nodes: the probe checks (P1). |
| D20 | **Remote ssh through a master Heimdall opens** per site (`ControlMaster`, `ControlPersist`), interactively the first time when a terminal is there. | One login serves every later call: two-factor sites ask once, and `param`'s session-count limit sees one session. |
| D21 | Heimdall on a twin is updated by `heimdall site update <site>`, which pulls and says whether apps would rebuild; a rebuild is asked, as locally. | A rebuild changes every identity there (invariants). |

## Gate 2 (2026-12-02): answered, every item as recommended

The developer: "site it is"; "yes rsync, always intended that"; "sure do all that". The items as they were asked:

1. **The client's folder: `sites/<site>/`, not `cluster/<site>/`.** The developer wrote `cluster/` ("or whatever works best"). Recommended: `sites/`, because `--on` names a site and a site may be a workstation over ssh (`--with direct`), and because `cluster` already names a Run's submissions folder (`records/<A>/<E>/<R>/cluster/`, `cluster.py:56`) and is reserved in sweeps and `clean` (`sweep.py:84`, `house_clean.py:35`): two "cluster" folders of different meaning would confuse a reader and a grep.
2. **Inputs up by rsync, not git.** The audit recommended git (Q11). Recommended now: **rsync** of `configs/`, `modules/`, `tools/` (and `heimdall.toml`), with the client's git state (revision, dirty) and a hash of what was sent recorded in the submission. Why the change: the developer's work dirs are not pushed anywhere, and a run on the lab PC needs no commit, so a run `--on hpc` should not either. Edits made on the twin are caught by a manifest the twin keeps of the last send (P4): a send over them is refused, naming the files.
3. **The twin is made by `heimdall site init <site>`** (Q15), which sends the work dir's inputs as in 2 and writes the twin's `heimdall.toml`; Heimdall itself on the site is the bootstrap's (P1), not this command's.
4. **Downloads, each named before it runs** (invariants): (a) pixi on `hpc` for the bootstrap (pixi's static Linux binary from GitHub releases, about 25 MB) and the stack's packages from conda-forge (several GB, the same set as the lab PC's base); (b) pixi on `param` and conda-forge's repodata for the 2.17-floor solve (about 25 MB plus about 100 MB, a solve only, nothing installed); (c) the image built on the lab PC (Ubuntu 24.04 from Docker Hub and the stack's packages: a few GB, I-85). Recommended: yes to all three, each at its phase, (b) before (c).
5. **Building the stack on `hpc`** (hours, in a Slurm job, in the developer's account). Recommended: yes, at P1, after the probe shows the home is visible from a node.

Assumptions standing until corrected: the clusters are `hpc` and `param`; both Slurm with sacct; one user per checkout; studies are chains of tens to hundreds of points, minutes each; the developer's work dirs are git repositories not pushed anywhere.

## Gate 3 (2026-12-05): P5, answered, every item as recommended

The developer's asks: an always-on client that a site sends results to by itself at a Run's end, when configured; updating Heimdall on a site by `git pull`. Each with a recommendation. The developer chose every recommendation, item 7 in full (the closed port in place of stopping sshd). On item 5 the developer does not know whether 172.19.7.227 is a fixed lease: it stays one line in `hpc`'s `~/.ssh/config`.

1. **The site pushes** to an always-on client, by a key locked on the client to `rrsync -wo` in one folder (no read, no shell, `from=` the site's addresses). The other way: the client pulls on a timer with the key it has: safer, but a daemon on the client and no trigger at the Run's end. Recommended: push. **Amends D17** ("the client drives") for this one transfer; everything else stays driven by the client.
2. **A sync job after the finish job** (`afterany`, 1 CPU, `[cluster.sync]` keys, 30 min unless given), not a last step of the finish job: a failing finish still sends what exists, and a failing sync never fails the Run. Recommended: the job.
3. **Where it lands: `<Himinbjorg>/inbox/<site>/<work name>/` on the client,** outside every work dir, laid out as `retrieve`'s; P4's `retrieve` takes it from there. The other way: straight into the work dir's `sites/<site>/`: the key could then write into every work dir, against this plan's Never. Recommended: the inbox.
4. **What is sent:** the Run's `records/<A>/<E>/<R>/` without `logs/`, and its `results/` and `reports/`; never the library (a native site's points are another machine's, D2); never `--delete`. Recommended as said.
5. **The client's address** is a Host in the site's `~/.ssh/config`, never in a Heimdall file: today 172.19.7.227, the lab PC's institute wifi address. Is it a fixed lease? If not, a change is that one line. Recommended: as said; ask IT for a fixed lease or a name if it changes.
6. **Updating a site is `git pull --ff-only`, with no command: replaces D21's `site update`.** The live doc lists what a pull may ask for next (`utils build`, `stack build`, the venv), each the developer's to run. `hpc`'s `origin` set to GitHub's. `sync.toml` records the site's revision, and the client says when it differs. Recommended.
7. **At the phase, on `hpc` and the lab PC** (outward-facing; asked here so the round need not ask): make `~/.ssh/heimdall_sync` on `hpc` (no passphrase); add its line, locked as in 1, to the lab PC's `~/.ssh/authorized_keys` (backed up first); a `Host lab` in `hpc`'s `~/.ssh/config`; `[clients.lab]` in `hpc`'s machine.toml; `hpc`'s `origin` to GitHub; for the test of a client that is off, stop the lab PC's sshd for a minute (or point the Host at a closed port instead, recommended: nothing on the lab PC stops). Recommended: yes to all, the closed port in place of stopping sshd.

Assumptions: the lab PC stays on and on the institute network; one always-on client for now (the design takes a list); pushing needs P4 for nothing but reading in place.

## Always / Never

- Always: a job is an ordinary `heimdall run`; every refusal a local run has, a job has.
- Always: what a submission did is read from its record (`jobs.toml`), never by planning again.
- Always: a fetched Run is a snapshot: `retrieve` never edits it, `unify` copies from it.
- Always: every remote command is the twin's own `heimdall` command over ssh, except sending, fetching and unifying.
- Never: change what an identity or a seed hashes in this plan. `threads` stays in the identity and comes from the plan, never from a worker's size.
- Never: a site's libraries as the base (D5); a site's Slurm bound into an image (D16).
- Never: write into the developer's work dirs, or a twin of one, outside a command the developer runs.
- Never: name a real study, or a real work dir, in a test or in Heimdall's docs.

## Decision log

- 2026-12-02: audit written; gate 1 answered (D1–D21). D2 and D3 are the developer's answers to the questions numbered 5 and 6 in the summary of ambiguities (where a Run is numbered; one configuration on two sites), not the audit's Q5 and Q6.
- 2026-12-02: departures put to gate 2: the folder's name (`sites/`), inputs by rsync.
- 2026-12-02: gate 2 answered as recommended: `sites/<site>/`; inputs by rsync; `site init` sends by rsync; the three downloads, each at its phase; the stack built on `hpc` in a job. Plan approved.
- 2026-12-05: P5 appended at the developer's ask ("append 22 as part of 19"): results pushed by a site to an always-on client, and `git pull` as a site's update; it would amend D17 for one transfer and replace D21. Gate 3 asked.
- 2026-12-05: gate 3 answered, every item as recommended: the site pushes in a sync job (D17 amended for this transfer); the inbox, without `logs/`; the address a Host line, its lease unknown; `git pull --ff-only` replaces D21; the setup of item 7 approved for P5's round, the closed port for the offline test.
- 2026-12-05: P2–P5 written as round 46, combined with design 22 (the developer's ask): renames first, `hpc` before `param` (P4 before P3), no pauses at milestones, one push of `main` at P5's update step, transfers copy library links (`--copy-unsafe-links`).

## Progress

- [x] Audit (`.plans/audits/cluster/`).
- [x] Gate 1 answered.
- [x] Gate 2 answered; plan approved (2026-12-02).
- [x] P1 built (round 38) and a site's role (round 39), both closed 2026-12-05 (Notes).
- [x] Rounds written: P1 (round 38); P2–P5 with design 22 as [round 46](../../implementation/46_sites_shards/00_Plan.md) (2026-12-05).
- [x] P5 appended (2026-12-05): results pushed to an always-on client, `git pull` as a site's update.
- [x] Gate 3 answered (2026-12-05).
