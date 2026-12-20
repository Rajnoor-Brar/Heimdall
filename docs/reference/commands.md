---
id: commands
summary: every heimdall command and its arguments
code: framework/runner/cli.py
generated: true
---

# Commands

Generated from the CLI's help; change it there. The groups: `heimdall utils` (the work dir and its errand files: setup, checks, tools, the schema, HEPData records), `heimdall u-res` (results: statistics, rankings, reports and overlays of what Runs drew), `heimdall u-rec` (records: compare, mark, reproduce and clean what runs recorded), `heimdall u-lib` (the points library, and an assignment's archives), `heimdall u-env` (this machine: the stack, images, which Heimdall and work dir).

## `heimdall run`

plan and run a configuration

| Argument | Meaning |
|---|---|
| `[config]` | configs/<folder>/<E>[.toml], ./path from the work dir, or a record <A>/<E>/<R> (what it ran with: its snapshot) |
| `[configuration]` | overrides [errand].configuration; under [errand].sweep_runs, runs only it |
| `--plan` | say what it would do: the plan; run nothing |
| `--why` | for each point that would run, what changed since it last completed; run nothing |
| `--show-config` | print each configuration's resolved values and where each came from; run nothing |
| `--card TOOL` | with --plan: that tool's card for the first point, each line with where its value comes from |
| `--points SEL` | only these points: tags, indices, names, globs or quantity=tag, comma-separated |
| `--detach` | start the job in the background and return: heimdall runs -w follows it, heimdall runs -s stops it (on a terminal, a job started without it leaves on d too) |
| `--queued-to JOB` | queue the run in another's queue (a job: N, pid:N or id:<tail>, as heimdall runs lists them), in its last place: it starts, detached, when the job it is behind ends (done, failed, stopped or lost; heimdall runs -s --hold holds it until heimdall runs --dispatch) |
| `--queue` | join the grand queue: it starts, detached, when one of the queue's slots is free, first in first out (heimdall runs --queue-slots K: how many at once) |
| `--priority` | with --queued-to: in that queue's first place, behind its head (the job that was there is then behind this one) |
| `--overwrite` | answers the question a Run with other points asks: overwrite it (its points the config has not removed, the config's new ones appended) |
| `--new-serial` | answers the question a Run with other points asks: a new serial, that Run untouched |
| `-D, --define KEY=VALUE` | override one value for this command (repeatable), in the file's own names: -D errand.events=100 |
| `--with direct\|slurm` | how its points run: direct (here) or slurm (as Slurm jobs, sbatch: a pre job, a point per array task, a finish job); default [run] with in heimdall.toml or machine.toml, else slurm on a login node (machine.toml has [slurm]), else direct |
| `--here` | on a Slurm login node (machine.toml has [slurm]): run it on this node, not as Slurm jobs |
| `--force` | with --here on a login node: run beside the latest submission's jobs still pending or running; with slurm: submit without checking the previous submission's jobs (a site whose squeue fails), said and recorded in jobs.toml |
| `--on SITE` | send the work dir's inputs to its twin on SITE ([sites.SITE]), then run it there |
| `--via PROFILE` | with --on: reach the site by this ssh profile alone |
| `--overwrite-twin` | with --on: send though a file changed on the twin |
| `--mark NAME` | mark each Run this job makes or resumes (over the one it has and its configuration's mark): a letter or digit, then letters, digits, . _ + -, at most 40 |
| `--rerun` | ignore skip-unchanged; under a serial the file sets, overwrite points made from other inputs |
| `--stages LIST` | these stages, in their order, in place of the configuration's [errand] stages: pre, points, combine, post, stats, plot, report (comma-separated; skip-unchanged, --rerun to run one again) |
| `--restat` | the stats stage measures every set again, even one whose inputs are unchanged |
| `--redraw` | draws every stats drawing again; measures nothing whose inputs are unchanged |
| `--wait` | a point another session is running: wait for it (default: skip it, naming who runs it) |
| `--journal` | also write every event but heartbeats to records/…/status.jsonl (for heimdall runs -w --file and replay): about 2 MB a point per million events at one thread, for Pythia |
| `--logs` | keep every tool's whole output in records/…/logs/<point>/<tool>.full.log (its digest, <tool>.log, is always kept) |
| `--keep WHAT` | also keep (comma-separated): logs, journal, work, cache on run; cache, style on plot; cache on stats (style: --with's style written into each document; a mistyped word is told what each means). Also heimdall.toml's and machine.toml's [run] keep |

## `heimdall plot`

draw Runs' pages from their plot documents

| Argument | Meaning |
|---|---|
| `AE\|AER…` | a Run <A>/<E>/<R>, <A>/<E> (each of its Runs), <A>/<E>/across (the errand's own), or a folder holding a plot.toml |
| `--with FILE` | this file's style for the drawing: an errand file's [plot], [stats] and [ranking] as a run of the document's configuration writes them, or a plot file's [plot] (configs/<A>/<E>, ./… or /…) |
| `--sets NAMES` | draw these sets only (comma-separated; default: the document's [plot].draw, else totality (or every set for across)); points=SEL, last, is a set of those points, in SEL's order, in the folder points/ |
| `--points SEL` | only these points: tags, indices, names, globs or quantity=tag, comma-separated |
| `-o, --out DIR` | draw the one target's document into DIR, not beside it (a one-off) |
| `--plan` | say each set's batches and their curves, from the complete points; draw nothing; with --keep style: what would change, written nowhere |
| `--stages LIST` | these of a plot document's stages, in their order, in place of plot alone: stats, plot, report (comma-separated) |
| `--restat` | measure every set again, even one whose inputs are unchanged since it was last measured |
| `--redraw` | draws every stats drawing again; measures nothing whose inputs are unchanged |
| `--working` | also draw each page's working file, <page>.working.<fmt>: what the engine did, marked (the page itself unchanged) |
| `--head-to-head PAGE\|all` | the summary plays this page's curves pairwise ("<stratum>/<object>", an observable, or all), over [ranking].head_to_head |
| `--keep WHAT` | also keep (comma-separated): logs, journal, work, cache on run; cache, style on plot; cache on stats (style: --with's style written into each document; a mistyped word is told what each means). Also heimdall.toml's and machine.toml's [run] keep |
| `--detach` | draw in the background: configured here, then a job of its own (heimdall runs lists it, heimdall runs -w follows it); on a terminal a drawing is such a job anyway, followed here |

## `heimdall docs`

the docs as one searchable page: settings, pages by reader, their graph

| Argument | Meaning |
|---|---|
| `--drift` | instead: pages whose code changed since the docs were last crystallised, with no live doc naming them |
| `--no-open` | build it and print where, without opening a browser |

## `heimdall status`

each configuration's points: complete, stale, running, failed or stopped (when, and why), incomplete or to run; its events, seeds and tools

| Argument | Meaning |
|---|---|
| `[CONFIG\|AER]` | one errand file, or a Run, <A>/<E>/<R> (its folder NN_<label>) (default: every errand file) |
| `[configuration]` | one configuration of it |
| `-D, --define KEY=VALUE` | override one value for this command (repeatable), in the file's own names: -D errand.events=100 |
| `--json` | the rows as JSON: one object per row, keyed by the columns |

## `heimdall runs`

the current list: the live, queued, held and paused jobs, each with its index [N]; with --5, --10, --20 or --50 the latest jobs, with --week or --month jobs of the last 7 or 28 days

| Argument | Meaning |
|---|---|
| `[JOB]` | a job's block and, on a terminal, its keys: heimdall runs -i JOB (a job: N, pid:N or id:<tail>, as heimdall runs lists them); a Slurm submission's with its state, or <A>/<E>/<R> for a Run's latest submission |
| `--5` | show the latest 5 jobs, including ended ones |
| `--10` | show the latest 10 jobs, including ended ones |
| `--20` | show the latest 20 jobs, including ended ones |
| `--50` | show the latest 50 jobs, including ended ones |
| `--week` | show all jobs from the last 7 days |
| `--month` | show all jobs from the last 28 days |
| `-w, --watch JOB` | attach the live view to a running job (default: the latest job); with --file, a file's events instead |
| `-s, --stop JOB` | stop a running job as s in its view does (default: your only running job in this work dir): its points end cleanly, a rerun resumes; a second stop kills its tools at once |
| `--resume JOB` | resume a paused job: its own command again, detached, in its work dir and checkout (its complete points skipped); a lost one whose manager died mid-launch: the phases it had not ended, in the same launch |
| `--pause JOB` | pause a running job as p in its view does: no point more starts, its running points end, then heimdall runs --resume continues it; a second --pause stops them at once |
| `--forget JOB` | drop a paused job from the current list (its entry is kept) |
| `--cancel JOB` | end a queued or held job unrun: it leaves its queue, and the job behind it is then behind the one it was behind |
| `--dispatch JOB` | start a queued or held job now, before its turn: it heads a queue of its own, the jobs behind it following it |
| `--prioritise JOB` | move a queued or held job to its queue's first place, behind its head: the jobs it passes are then behind it |
| `--again JOB` | run a failed, stopped or lost run's own command again, detached, from its records' config snapshot (its complete points skipped); not a running or paused one |
| `--resume-queue JOB` | relaunch the lost jobs of this job's queue, in their places, each behind the one before it, each from its Run's config/: what was configured |
| `--sync JOB` | send a Slurm submission's Run (a JOB, or <A>/<E>/<R> for its latest) to the clients its [slurm] sync names, as its sync job does after the finish job |
| `-i, --index JOB` | a job's block, and on a terminal a prompt of what to do with it: watch, stop, pause, resume, run again, forget (the word typed to confirm) |
| `--jobs ('JOB', 'M')` | change a running job's points at once to M, while it runs (never stops a running point; lowering waits for them to end, unless --force) |
| `--clean` | remove ended runs from the registry, whole chains of attempts, older than a day (--older, --all, --state choose; --plan only lists): their entries, logs and asks, never records/ |
| `--queue-slots K` | the grand queue's slots: how many of its jobs run at once (heimdall run … --queue joins it) |
| `--merge ('Q1', 'Q2')` | append queue Q1's waiting jobs, in order, after queue Q2's last (a job of each, or grand); Q1's running head stays |
| `--queued-to JOB` | with --resume or --again: queue the relaunch in another's queue (a job: N, pid:N or id:<tail>, as heimdall runs lists them), in its last place, as heimdall run --queued-to does |
| `--priority` | with --queued-to: in that queue's first place, behind its head |
| `--force` | with --jobs: the running points over M with the least progress stop now and run again later, from their start; with -s on a Slurm submission: scancel its jobs at once, not asking first |
| `--older DAYS` | with --clean: the chains whose last attempt ended more than DAYS ago (default 1) |
| `--all` | with --clean: ended chains of any age |
| `--keep-logs` | with --clean: keep their logs |
| `--plan` | with --clean: list what it would remove, and remove nothing |
| `--yes` | with --clean: remove without asking |
| `--file EVENTS.JSONL` | with -w: follow a job's events.jsonl (launches/<stamp>/jobs/<id>/), or a --journal job's status.jsonl, instead |
| `--hold` | with -s: hold the jobs behind it (until heimdall runs --dispatch), instead of letting the next start |
| `--no-wait` | with -s: ask it to stop and return, without waiting for it to end |
| `--state S[,S]` | only the runs (with --clean: the chains whose latest attempt is) at these stages or in these states (live: every stage): running, plotting, measuring, reporting, live, queued, held, paused, failed, stopped, done, lost, not run, submitted, on Slurm, ended, cancelled, forgotten, exit, unknown |
| `--plots` | with --5 … --month: the finished heimdall plot jobs too (a live one is always in the current list) |
| `--json` | the listed runs as JSON: one object per run, keyed by the columns |

## `heimdall log`

a record's own account, a point's attempts and logs, or a tool's log

| Argument | Meaning |
|---|---|
| `AER[/POINT[/TOOL]]` | a record, <A>/<E>/<R>, then a point and a tool, or a path under records/ |
| `--run N` | the Nth run before the last (1: the one before): its launches, [run] log.runs of them kept, then an older Run's log/ |
| `--full` | the whole logs (a job with --logs) instead of the digests |
| `--attempt N` | an earlier attempt's logs, from the point's history/ |

## `heimdall show`

what a Run, a point or a tool did, read from its record: identity, seed, tools, cross section, products, attempts

| Argument | Meaning |
|---|---|
| `AER[/POINT[/TOOL]]` | a Run, <A>/<E>/<R>, then a point and a tool, or a path under records/ |
| `--parts` | a point's identity parts too (what its identity hashes) |
| `--json` | the view as JSON |
| `--log` | the logs, as heimdall log prints them (--full and --attempt imply it) |
| `--full` | the whole logs (a job with --logs) instead of the digests |
| `--attempt N` | an earlier attempt's logs, from the point's history/ |

## `heimdall site`

this work dir's twin on a site: init it, send to it, do a command there (-- runs -w)

| Argument | Meaning |
|---|---|
| `action` |  |
| `site` | a site of machine.toml's [sites] |
| `--via PROFILE` | reach the site by this ssh profile alone |
| `--overwrite` | send though a file changed on the twin |
| `rest…` | with do: the command, after -- |

## `heimdall retrieve`

a site's Runs fetched into sites/<site>/ (its pushed ones from the inbox first), read in place as <site>:A/E/R

| Argument | Meaning |
|---|---|
| `site` | a site of machine.toml's [sites] |
| `--via PROFILE` | reach the site by this ssh profile alone |
| `[A[/E[/R]]]` | what to fetch (default everything) |
| `--library` | the library too, links kept as links |
| `--logs` | the Runs' logs/ too |
| `--plan` | say the size; fetch nothing |
| `--yes` | fetch beyond [sites] retrieve_warn unasked |

## `heimdall unify`

a fetched Run copied into this work dir's records, under its next number

| Argument | Meaning |
|---|---|
| `site` | a site of machine.toml's [sites] |
| `--via PROFILE` | reach the site by this ssh profile alone |
| `A/E/R` |  |
| `--as A/E/R` | the number it takes here |

## `heimdall help`

a command's help: heimdall help <command>, or <group> [command]

| Argument | Meaning |
|---|---|
| `command…` |  |

## `heimdall refresh`

reload this shell's environment (gjallarhorn.sh's shell function)

## `heimdall quit`

leave this shell's environment (gjallarhorn.sh's shell function)

## `heimdall cd`

cd to a work dir's folder: heimdall cd ASSIGNMENT [configs|modules|results|records|logs] (gjallarhorn.sh's shell function)

## `heimdall bifrost`

the environment's packages (conda-forge; -python: PyPI), added, dropped or shown; --shell: gjallarhorn's block in ~/.bashrc and ~/.zshrc

| Argument | Meaning |
|---|---|
| `PACKAGE…` | conda-forge packages ("gsl=2.8", "gsl 2.8.*"), or PyPI ones with -python |
| `-python, --python` | PyPI packages, by their pip names |
| `--drop` | take the packages out |
| `--shell install\|remove` | write (or take out) gjallarhorn and bifrost in ~/.bashrc and ~/.zshrc |
| `--conda` | -c, -conda: the tools (recipes) ready-made from conda-forge, what they need too |
| `--build` | -b, -build: the tools built here from their recipes; -b@<toolkit>: with its changes |
| `--yes` | switch without asking (it reruns points and rebuilds) |
| `--here` | with -b or -c on a Slurm login node: build on this node, not as a Slurm job |

## `heimdall utils context`

what an AI working in a work dir needs first: the model, a whole errand file, commands, where to read more

## `heimdall utils tools`

every tool folder: the work dir's tools/, Himinbjorg's, Heimdall's

| Argument | Meaning |
|---|---|
| `NAME \| new NAME…` | a folder to show, or new and a folder to make |
| `--json` | the rows as JSON: one object per row, keyed by the columns |
| `--package RECIPE` | heimdall utils tools new: a recipe the tool runs ([tool] packages; again for more) |
| `--runs COMMAND` | heimdall utils tools new: its program ([tool] executable) |
| `--from SOURCE` | heimdall utils tools new: the folder it starts from (exec, module: a copy; any other: extends it) |

## `heimdall utils explain`

a key of an errand file: its type, default and meaning (the schema's)

| Argument | Meaning |
|---|---|
| `key` | e.g. plot.axes.y.gutter, errand.events, cfgs.pdf.threads, quantities.<q>.points, rivet.analyses |

## `heimdall utils check`

check errand files: every configuration loaded, validated and planned

| Argument | Meaning |
|---|---|
| `CONFIG…` | configs to check (default: every configs/<folder>/*.toml with an [errand]) |
| `-D, --define KEY=VALUE` | override one value for this command (repeatable), in the file's own names: -D errand.events=100 |

## `heimdall utils ls`

every config and its configurations

| Argument | Meaning |
|---|---|
| `[assignment]` | only this assignment's errand files |
| `--json` | the rows as JSON: one object per row, keyed by the columns |

## `heimdall utils setup`

make a work dir: the key folders, heimdall.toml and the template's files (never overwrites)

| Argument | Meaning |
|---|---|
| `dir` | the work dir's folder: new, empty, or a work dir to complete |
| `--assignment A` | also configs/<A>/ with a starter errand file and card, and modules/<A>/ |
| `--git yes\|new` | commit what was added (only that), in the git repository the folder is in, or a new one when it is in none; --git=new: a repository of its own even inside another |
| `--adopt` | make a work dir of a folder that has files but no heimdall.toml |
| `--name NAME` | the work dir's name in heimdall.toml (default: the folder's) |
| `--example NAME` | also a working example assignment to run first: jets (the guide's Demo assignment: Pythia → Rivet → pages against ZEUS data) |
| `--refresh` | bring the framework's own files (Makefile, README/HEIMDALL.md, CLAUDE.md, .vscode, the .gitignore block) up to today's template, as a diff; never the user's files |
| `--yes` | with --refresh: write without asking |

## `heimdall utils recognise`

record work dirs by title, in Himinbjorg's workdirs.toml (gjallarhorn <title> goes to one)

| Argument | Meaning |
|---|---|
| `[path]` | a work dir, or a folder to search below (default: here) |
| `--as TITLE` | record the work dir under this title instead |
| `--list` | every title, its path, and whether it is still a work dir |
| `--forget TITLE` | take a title out of the record |
| `--path TITLE` | print the work dir of TITLE (gjallarhorn asks this) |

## `heimdall utils build`

compile the work dir's module programs and Rivet plugins (make all)

| Argument | Meaning |
|---|---|
| `targets…` | make goals: all (the default), docs, or one source, <path>/<X>.exe or <path>/<x>.so |
| `--framework` | Heimdall's apps instead (framework/Apps/) |
| `--tests` | with --framework: the C++ tests too |
| `--clean` | empty the build first |
| `--configure` | probe the toolchain again (rewrite flags.mk) |
| `-j, --jobs N` | parallel jobs (default: every core) |
| `--plan` | say what it would do: what make would do (make -n); build nothing |

## `heimdall utils sites`

each ssh profile of a site tried: which answer, how fast, which is in use

| Argument | Meaning |
|---|---|
| `[site]` | a site of machine.toml's [sites] |
| `--via PROFILE` | reach the site by this ssh profile alone |
| `--probe` | on a Slurm login node, or SITE's twin over ssh: one short job comparing what a node sees with the login node (paths, file systems, locks, the tools' hashes, the network) |
| `--probe-wait MIN` | with --probe: minutes its job may stay pending before it is cancelled (default 15) |

## `heimdall utils hepdata`

a HEPData record's YAML archive (size said first) into datasets/hepdata/, in datasets.toml, pinned with its sha256: "hepdata:ins<N>v<V>/d01-x01-y01" its table

| Argument | Meaning |
|---|---|
| `record` | ins<N> (its latest version) or ins<N>v<V> |
| `--list` | the saved record's objects, read from datasets/hepdata/, no network |

## `heimdall u-res stats`

measure Runs' statistics from their plot documents, drawing no page

| Argument | Meaning |
|---|---|
| `AE\|AER…` | a Run <A>/<E>/<R>, <A>/<E> (each of its Runs), <A>/<E>/across (the errand's own), or a folder holding a plot.toml |
| `--sets NAMES` | measure these sets only (comma-separated; default: [stats].sets, else [plot].draw, else every set) |
| `--stages LIST` | these of a plot document's stages, in their order, in place of stats alone: stats, plot, report (comma-separated) |
| `--restat` | measure every set again, even one whose inputs are unchanged since it was last measured |
| `--redraw` | draws every stats drawing again; measures nothing whose inputs are unchanged |
| `--plan` | say each set, and whether it is kept or measured; read nothing |
| `--head-to-head PAGE\|all` | the summary plays this page's curves pairwise ("<stratum>/<object>", an observable, or all), over [ranking].head_to_head |
| `--detach` | measure in the background: a job of its own (heimdall runs lists it, heimdall runs -w follows it) |
| `--keep WHAT` | also keep (comma-separated): logs, journal, work, cache on run; cache, style on plot; cache on stats (style: --with's style written into each document; a mistyped word is told what each means). Also heimdall.toml's and machine.toml's [run] keep |

## `heimdall u-res rank`

a Run's leaderboard, marginals and baseline from its statistics.csv, drawing nothing

| Argument | Meaning |
|---|---|
| `AE\|AER` | a Run, <A>/<E>/<R> (its folder NN_<label>); or <A>/<E>, each of an errand's Runs, or <A>/<E>/across, the errand's own: for <A>/<E>, a row for each of its Runs (their loss over the pages they share) |
| `--sets NAMES` | these sets' statistics only (comma-separated; default: every set found) |
| `--by QUANTITIES` | marginals by these quantities (comma-separated), over the table's own [ranking].by |
| `--baseline q=tag` | deltas against a baseline: quantity=tag[,quantity=tag…], or a point's name, over the table's own |
| `--trim ALPHA` | the marginals' trim α (0 to under 0.5), over the table's own [ranking].trim |
| `--head-to-head PAGE\|all` | play this page's curves pairwise ("<stratum>/<object>", an observable, or all), over [ranking].head_to_head |
| `--detail` | each point's metric values too ([ranking].detail) |
| `--method` | each table's whole record of how its numbers were made, and no table |
| `--by-value` | each varied quantity's values, each with its [stats] best_n best points by loss (best_by_value.csv), and no leaderboard |
| `--by-observable OBS` | one observable's leaderboard (its points by their loss on it) and its marginals (its whole name, or its last part), and no other table |
| `--within Q=V…` | the set's leaderboard of the points with these values (quantity=value, each), their places as ranked, and no other table |
| `--analysis ID` | one analysis' tables as the set holds them (marginals, ensemble, head_to_head, …), and no other table |
| `--json` | the same numbers as JSON |

## `heimdall u-res report`

a quick report of Runs' pages and numbers, built only when asked into reports/, where results/ has its sources (a folder's: its report.toml)

| Argument | Meaning |
|---|---|
| `RECIPE.toml\|SOURCE…` | sources alone: one folder's report.toml (else the default report), or the default over several: <A>/<E>/<R>, <A>/<E>, a path or a glob; or a recipe first, always named .toml (<A>/<E>.toml under configs/, ./… or /…: a recipe of its own, an errand file's [report], a report.toml), then its sources, which replace its [report].from |
| `--plan` | say what it would do: its sources, sections and figures, each copied or drawn for the report; nothing written |
| `--init SOURCE` | write the recipe RECIPE.toml (<A>/<E>.toml) once: SOURCE's sets and pages, listed |
| `--stages LIST` | these of a plot document's stages, in their order, in place of report alone: stats, plot, report (comma-separated) |
| `-o, --output DIR` | build into DIR (default: its recipe's [report].output, else reports/<A>/<E>/<R>/ as results/ has its sources) |
| `--head-to-head PAGE\|all` | its statistics play this page's curves pairwise ("<stratum>/<object>", an observable, or all) |

## `heimdall u-res overlay`

overlay any YODA/ROOT files, with no errand file

| Argument | Meaning |
|---|---|
| `FILE…` | YODA or other files plot reads (.yoda, .yoda.gz, .yoda.h5, .root, .csv, .tsv, .zip, .tar.gz, .tgz or .yaml) |
| `-o, --output OUTPUT` | where the pages go (default results/plots/<first file>) |
| `--labels LABELS` | legend labels, comma-separated, one per file |
| `--objects GLOB…` | only these YODA paths |
| `--formats FORMATS` | pdf, png, svg, eps (default pdf,png) |
| `--ratio` | a ratio panel against the first curve |
| `--style FILE` | a style file over framework/plot/style/base.toml |
| `--ref ANALYSIS[:GLOB]` | draw Rivet's reference data for the analysis as data (its /REF objects matching the pages' objects; GLOB: only these), found as Rivet finds it |
| `--data FILE` | draw this YODA's objects as data (/REF/… or the same path) |

## `heimdall u-rec diff`

what two Runs of one Errand did differently: the config each ran with, and each point's identity parts, tool by tool

| Argument | Meaning |
|---|---|
| `AER` | a Run, <A>/<E>/<R> (its folder NN_<label>) |
| `AER` | the other Run of it: <A>/<E>/<R2>, or its folder <R2> alone |
| `--points SEL` | these points only (names or globs, comma-separated) |
| `--full` | every line of a file's or a point's difference |
| `--json` | the same as JSON |

## `heimdall u-rec mark`

a Run's mark and labels: show them, set them (word, or key=value; key= removes), or --clear them

| Argument | Meaning |
|---|---|
| `AER` | a Run, <A>/<E>/<R> (its folder NN_<label>), or a path under records/ or results/ |
| `WORD…` | a mark to give it (a letter or digit, then letters, digits, . _ + -, at most 40), or key=value: a label an across page can draw as @key (key= removes it) |
| `--clear` | remove its mark and labels |

## `heimdall u-rec reproduce`

run a finished point again, from its provenance, beside it

| Argument | Meaning |
|---|---|
| `provenance` | records/…/<point>/provenance.json |
| `--anyway` | run it even though the setup changed since |

## `heimdall u-rec clean`

remove what the runner made and no plan uses: working folders (records/…/logs/) and .cache/ (a point's records with --records)

| Argument | Meaning |
|---|---|
| `[config]` | one config (default: every config, and the unused caches) |
| `--plan` | say what it would do: what it would remove; remove nothing |
| `-D, --define KEY=VALUE` | override one value for this command (repeatable), in the file's own names: -D errand.events=100 |
| `--yes` | delete without asking |
| `--records` | also the records no plan has (provenance, identities, completion): asked for even with --yes |

## `heimdall u-lib list`

the points library's points, and who links them

| Argument | Meaning |
|---|---|
| `[A]` | an Assignment (default: every one) |
| `--json` | the entries as JSON, one object per entry |

## `heimdall u-lib verify`

the library's points checked: complete for their keys, their links resolving (it reports only)

| Argument | Meaning |
|---|---|
| `[A]` | an Assignment (default: every one) |

## `heimdall u-lib prune`

the library's points no Run links, removed (it only says what it would do unless --yes)

| Argument | Meaning |
|---|---|
| `[A]` | an Assignment (default: every one) |
| `--yes` | do it (without it, it only says what it would do) |
| `--plan` | say what it would do (the default); do nothing |
| `--duplicates` | also the <name>.adopted-duplicate folders adopt kept |

## `heimdall u-lib adopt`

a Run's complete points taken into the library (it only says what it would do unless --yes)

| Argument | Meaning |
|---|---|
| `AER` | the Run <A>/<E>/<R> whose complete points it takes in |
| `--yes` | do it (without it, it only says what it would do) |
| `--plan` | say what it would do (the default); do nothing |

## `heimdall u-lib archive`

an assignment packed into archives/<A>-<date>.tar.gz (records with its library, results, reports, a copy of its configs and modules), read back, then cleared but its configs and modules

| Argument | Meaning |
|---|---|
| `A` | the Assignment |
| `--plan` | say what it would pack and clear; write nothing |
| `--with-logs` | the records' working folders (logs/) too |
| `--keep` | pack, and clear nothing |
| `--yes` | do it without asking for the word archive |

## `heimdall u-lib reinstate`

an archive unpacked into a work dir whose assignment holds nothing (this one, or --into): each member checked before a byte is written

| Argument | Meaning |
|---|---|
| `FILE` | the archive: its path, or its name in the work dir's archives/ |
| `--into WORKDIR` | the work dir to unpack it into (default: this one) |
| `--plan` | say what it would write; write nothing |
| `--yes` | do it without asking for the word reinstate |

## `heimdall u-env stack`

this machine's stack: heimdall u-env stack build|list|status|doctor [options]

## `heimdall u-env image`

Apptainer images of Heimdall and a Himinbjorg: list them, or build one

| Argument | Meaning |
|---|---|
| `[action]` |  |
| `KEY=VALUE…` | build: packages=@kit (default @primary), cores=N, root_cores=N |
| `--name NAME` | build: the image's name (default: the toolkit's) |
| `--dirty` | build: take uncommitted changes as they are |
| `--here` | build on a Slurm login node: here, not as a Slurm job |

## `heimdall u-env where`

which Heimdall and which work dir this shell sees

| Argument | Meaning |
|---|---|
| `--heimdall` | only Heimdall's folder |
| `--work` | only the work dir (exit 2 outside one) |
