---
id: commands
summary: every heimdall command and its arguments
code: framework/core/cli/parse.py
generated: true
---

# Commands

Generated from the CLI's help; change it there. A view flag stands right after `heimdall`: `-p` (`--plain`) plain lines, `-d` (`--dashboard`) a panel in the terminal, `-c` (`--console`) the console.

## `heimdall run`

plan and run a configuration

| Argument | Meaning |
|---|---|
| `config` | the errand, <A>/<E>, or a Run, <A>/<E>/<R>, as it ran |
| `[configuration]` | its configuration (the errand's default when left out) |
| `-D, --define KEY=VALUE` | override one value for this command (repeatable), in the file's own names: -D errand.events=100 |
| `--points POINTS` | the points to run |
| `--stages STAGES` | the stages to run (default pre,points,combine,post,stats,plots) |
| `--keep WHAT` | also keep (comma-separated): logs, journal, work, cache on run; cache, style on draw (style: --with's style written into each document; a mistyped word is told what each means). Also heimdall.toml's and machine.toml's [run] keep |
| `--restat` | measure every stats set again |
| `--redraw` | draw every stats drawing again |
| `--rerun` | run again what is complete |
| `--log-intensity, --intensity 0-5\|NAME` | what the logs keep: a level, 0–5 or its name (silence, emergencies, standard, debug, verbose, traces); default standard |
| `--log-packaging, --packaging throughput\|normal\|archive` | how the logs are packed: throughput costs the run least, archive takes the least space |
| `--wait` | print the run's plain lines until its end |
| `--detach` | launch and return, opening nothing |
| `--plan` | print the plan and launch nothing |
| `--why` | for each point that would run, what changed since it last completed; run nothing |
| `--show-config` | print each configuration's resolved values and where each came from; run nothing |
| `--card TOOL` | with --plan: that tool's card for the first point, each line with where its value comes from |
| `--overwrite` | answers the question a Run with other points asks: overwrite it (its points the config has not removed, the config's new ones appended) |
| `--new-serial` | answers the question a Run with other points asks: a new serial, that Run untouched |
| `--with-needs` | run first each configuration this one needs (its `needs` key) whose Run is not there yet |
| `--mark NAME` | mark the Run (over the one it has and its configuration's mark): a letter or digit, then letters, digits, . _ + -, at most 40 |
| `--with direct\|slurm` | direct: on this machine; slurm: an overseer job and foreman jobs; default [run] with in heimdall.toml or machine.toml, else slurm on a login node (machine.toml has [slurm]), else direct |

## `heimdall plan`

what `heimdall run` would do: its points, their identities and command lines; nothing runs

| Argument | Meaning |
|---|---|
| `config` | the errand, <A>/<E>, or a Run, <A>/<E>/<R>, as it ran |
| `[configuration]` | its configuration (the errand's default when left out) |
| `-D, --define KEY=VALUE` | override one value for this command (repeatable), in the file's own names: -D errand.events=100 |
| `--points POINTS` | the points to run |
| `--stages STAGES` | the stages to run (default pre,points,combine,post,stats,plots) |
| `--rerun` | run again what is complete |
| `--why` | for each point that would run, what changed since it last completed; run nothing |
| `--show-config` | print each configuration's resolved values and where each came from; run nothing |
| `--card TOOL` | with --plan: that tool's card for the first point, each line with where its value comes from |
| `--with-needs` | run first each configuration this one needs (its `needs` key) whose Run is not there yet |
| `--mark NAME` | mark the Run (over the one it has and its configuration's mark): a letter or digit, then letters, digits, . _ + -, at most 40 |
| `--with direct\|slurm` | direct: on this machine; slurm: an overseer job and foreman jobs; default [run] with in heimdall.toml or machine.toml, else slurm on a login node (machine.toml has [slurm]), else direct |

## `heimdall runs`

the Runs: the latest found, or one Run's state; watch, stop, pause or resume one, or read a task's logs

| Argument | Meaning |
|---|---|
| `[aer]` | a Run: its AER (records/<assignment>/<errand>/<…>), or a unique tail |
| `-w, --watch` | watch it, live, until it ends |
| `-s, --stop` | stop; twice: kill |
| `--force` | with -s: kill |
| `-p, --pause` | pause: no task starts until resume |
| `-r, --resume` | resume |
| `-c, --cancel TASK` | cancel a running task |
| `--jobs N` | at most N foreman jobs from now (Slurm; 0: no limit) |
| `[task]` | with -l: the task (its point, or a run-level stage) |
| `-l, --logs` | the task's tools' logs, plain |
| `--5` | the latest 5 Runs, ended ones too |
| `--10` | the latest 10 Runs, ended ones too |
| `--20` | the latest 20 Runs, ended ones too |
| `--50` | the latest 50 Runs, ended ones too |
| `--week` | every Run of the last 7 days |
| `--month` | every Run of the last 28 days |
| `--json` | the listed Runs as JSON: one object per Run, keyed by the columns |
| `--crit info\|notice\|warning\|error\|failure\|crash` | with -l: that criticality and above (default: all) |

## `heimdall stop`

stop a Run or a job: what runs finishes, nothing new starts; --force ends it at once

| Argument | Meaning |
|---|---|
| `aer` | a Run: its AER, <A>/<E>/<R>, or a unique tail of it |
| `--force` | end it at once, what runs with it |

## `heimdall pause`

no task of a Run starts until `resume`

| Argument | Meaning |
|---|---|
| `aer` | a Run: its AER, <A>/<E>/<R>, or a unique tail of it |

## `heimdall resume`

a paused Run goes on

| Argument | Meaning |
|---|---|
| `aer` | a Run: its AER, <A>/<E>/<R>, or a unique tail of it |

## `heimdall cancel`

one running task of a Run, ended

| Argument | Meaning |
|---|---|
| `aer` | a Run: its AER, <A>/<E>/<R>, or a unique tail of it |
| `task` | the task: its point, or a stage of the Run |

## `heimdall watch`

a Run or a job, live, until it ends

| Argument | Meaning |
|---|---|
| `[aer]` | a Run: its AER, <A>/<E>/<R>, or a unique tail of it (default: the newest live one) |

## `heimdall draw`

draw Runs from their plot documents: their pages (-p, the default), statistics (-s), report (-r)

| Argument | Meaning |
|---|---|
| `AE\|AER…` | a Run <A>/<E>/<R>, <A>/<E> (each of its Runs), <A>/<E>/across (the errand's own), or a folder holding a plot.toml |
| `-p, --plots` | the pages: what draw does when no stage is named |
| `-s, --stats` | the statistics, measured; alone, no page is drawn |
| `-r, --report` | the report, built from the pages and numbers there |
| `--stages LIST` | the same as words, comma-separated: plots, stats, report |
| `--with FILE` | this file's style for the drawing: an errand file's [plot], [stats] and [ranking] as a run of the document's configuration writes them, or a plot file's [plot] (configs/<A>/<E>, ./… or /…) |
| `--sets NAMES` | these sets only (comma-separated; default: the document's [plot].draw, else totality, or every set for across; for -s alone [stats].sets first); points=SEL, last, is a set of those points, in SEL's order, in the folder points/ |
| `--points SEL` | only these points: tags, indices, names, globs or quantity=tag, comma-separated |
| `-o, --out DIR` | draw the one target's document into DIR, not beside it (a one-off) |
| `--plan` | say each set's batches and their curves, or with -s whether it is kept or measured; draw nothing; with --keep style: what would change, written nowhere |
| `--restat` | with -s: measure every set again, even one whose inputs are unchanged since it was last measured |
| `--redraw` | with -s: every stats drawing again; measures nothing whose inputs are unchanged |
| `--working` | also draw each page's working file, <page>.working.<fmt>: what the engine did, marked (the page itself unchanged) |
| `--head-to-head PAGE\|all` | the summary plays this page's curves pairwise ("<stratum>/<object>", an observable, or all), over [ranking].head_to_head |
| `--keep WHAT` | also keep (comma-separated): logs, journal, work, cache on run; cache, style on draw (style: --with's style written into each document; a mistyped word is told what each means). Also heimdall.toml's and machine.toml's [run] keep |

## `heimdall rank`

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

## `heimdall report`

a quick report of Runs' pages and numbers, built only when asked into reports/, where results/ has its sources (a folder's: its report.toml)

| Argument | Meaning |
|---|---|
| `RECIPE.toml\|SOURCE…` | sources alone: one folder's report.toml (else the default report), or the default over several: <A>/<E>/<R>, <A>/<E>, a path or a glob; or a recipe first, always named .toml (<A>/<E>.toml under configs/, ./… or /…: a recipe of its own, an errand file's [report], a report.toml), then its sources, which replace its [report].from |
| `--plan` | say what it would do: its sources, sections and figures, each copied or drawn for the report; nothing written |
| `--init SOURCE` | write the recipe RECIPE.toml (<A>/<E>.toml) once: SOURCE's sets and pages, listed |
| `--stages LIST` | these of a plot document's stages first, in their order: stats, plots, report (comma-separated; default report) |
| `-o, --output DIR` | build into DIR (default: its recipe's [report].output, else reports/<A>/<E>/<R>/ as results/ has its sources) |
| `--head-to-head PAGE\|all` | its statistics play this page's curves pairwise ("<stratum>/<object>", an observable, or all) |

## `heimdall overlay`

overlay any YODA/ROOT files, with no errand file

| Argument | Meaning |
|---|---|
| `FILE…` | YODA or other files plot reads (.yoda, .yoda.gz, .yoda.h5, .root, .csv, .tsv, .zip, .tar.gz, .tgz or .yaml) |
| `-o, --output OUTPUT` | where the pages go (default results/plots/<first file>) |
| `--labels LABELS` | legend labels, comma-separated, one per file |
| `--objects GLOB…` | only these YODA paths |
| `--formats FORMATS` | pdf, png, svg, eps (default pdf,png) |
| `--ratio` | a ratio panel against the first curve |
| `--style FILE` | a style file over framework/schemas/style/base.toml |
| `--ref ANALYSIS[:GLOB]` | draw Rivet's reference data for the analysis as data (its /REF objects matching the pages' objects; GLOB: only these), found as Rivet finds it |
| `--data FILE` | draw this YODA's objects as data (/REF/… or the same path) |

## `heimdall show`

what is there: the errands; one errand's configurations and their points; or what a Run, a point or a tool did, read from its record

| Argument | Meaning |
|---|---|
| `[A\|AE\|AER[/POINT[/TOOL]]]` | an assignment, an errand <A>/<E> (or its file), or a Run <A>/<E>/<R>, then a point and a tool, or a path under records/ (default: every errand) |
| `[configuration]` | of an errand: this configuration, counted |
| `--all` | of an errand: every configuration counted, not the default one alone (each is planned: a large sweep takes a while) |
| `--each` | a line for each point counted: its state, when, its size, why it failed |
| `-D, --define KEY=VALUE` | of an errand: a key set, as run takes it |
| `--parts` | a point's identity parts too (what its identity hashes) |
| `--json` | the same as JSON |
| `--log` | the logs, as heimdall log prints them (--full and --attempt imply it) |
| `--full` | every line of the logs, not their last ones |
| `--attempt N` | a launch's logs, not the last's |

## `heimdall log`

a record's own account, a point's attempts and logs, or a tool's log

| Argument | Meaning |
|---|---|
| `AER[/POINT[/TOOL]]` | a record, <A>/<E>/<R>, then a point and a tool, or a path under records/ |
| `--run N` | the Nth launch before the last (1: the one before) |
| `--full` | every line (a logstream's are all kept) |
| `--attempt N` | a launch's lines, not the last's |
| `--old` | a Heimdall 2 Run's account as its rewrite kept it, as text: its files, a point's logs, or a tool's |

## `heimdall diff`

what two Runs of one Errand did differently: the config each ran with, and each point's identity parts, tool by tool

| Argument | Meaning |
|---|---|
| `AER` | a Run, <A>/<E>/<R> |
| `AER` | the other Run of it: <A>/<E>/<R2>, or its folder <R2> alone |
| `--points SEL` | these points only (names or globs, comma-separated) |
| `--full` | every line of a file's or a point's difference |
| `--json` | the same as JSON |

## `heimdall mark`

a Run's mark and labels: show them, set them (word, or key=value; key= removes), or --clear them

| Argument | Meaning |
|---|---|
| `AER` | a Run, <A>/<E>/<R>, or a path under records/ or results/ |
| `WORD…` | a mark to give it (a letter or digit, then letters, digits, . _ + -, at most 40), or key=value: a label an across page can draw as @key (key= removes it) |
| `--clear` | remove its mark and labels |

## `heimdall reproduce`

run a finished point again, from its provenance, beside it

| Argument | Meaning |
|---|---|
| `provenance` | records/…/<point>/provenance.json |
| `--anyway` | run it even though the setup changed since |

## `heimdall clean`

remove what the runner made and no plan uses: .partial leftovers and .cache/ entries (a point's records with --records); a Run's logs/ stay

| Argument | Meaning |
|---|---|
| `[config]` | one config (default: every config, and the unused caches) |
| `--plan` | say what it would do: what it would remove; remove nothing |
| `-D, --define KEY=VALUE` | a key set, as run takes it |
| `--yes` | delete without asking |
| `--records` | also the records no plan has (provenance, identities, completion): asked for even with --yes |

## `heimdall library list`

the points library's points, and who links them

| Argument | Meaning |
|---|---|
| `[A]` | an Assignment (default: every one) |
| `--json` | the entries as JSON, one object per entry |

## `heimdall library verify`

the library's points checked: complete for their keys, their links resolving (it reports only)

| Argument | Meaning |
|---|---|
| `[A]` | an Assignment (default: every one) |

## `heimdall library adopt`

a Run's complete points taken into the library (it only says what it would do unless --yes)

| Argument | Meaning |
|---|---|
| `AER` | the Run <A>/<E>/<R> whose complete points it takes in |
| `--yes` | do it (without it, it only says what it would do) |
| `--plan` | say what it would do (the default); do nothing |

## `heimdall library prune`

the library's points no Run links, removed (it only says what it would do unless --yes)

| Argument | Meaning |
|---|---|
| `[A]` | an Assignment (default: every one) |
| `--yes` | do it (without it, it only says what it would do) |
| `--plan` | say what it would do (the default); do nothing |
| `--duplicates` | also the <name>.adopted-duplicate folders adopt kept |

## `heimdall library archive`

an assignment packed into archives/<A>-<date>.tar.gz (records with its library, results, reports, a copy of its configs and modules), read back, then cleared but its configs and modules

| Argument | Meaning |
|---|---|
| `A` | the Assignment |
| `--plan` | say what it would pack and clear; write nothing |
| `--no-logs` | leave the Runs' logs/ out: cleared with the rest, they are lost |
| `--keep` | pack, and clear nothing |
| `--yes` | do it without asking for the word archive |

## `heimdall library reinstate`

an archive unpacked into a work dir whose assignment holds nothing (this one, or --into): each member checked before a byte is written

| Argument | Meaning |
|---|---|
| `FILE` | the archive: its path, or its name in the work dir's archives/ |
| `--into WORKDIR` | the work dir to unpack it into (default: this one) |
| `--plan` | say what it would write; write nothing |
| `--yes` | do it without asking for the word reinstate |

## `heimdall site`

the sites: which answer (test), this work dir's twin on one (init, send), a command there (do)

| Argument | Meaning |
|---|---|
| `[action]` | test: each ssh profile of a site tried, which answer, how fast, which is in use (the default); init: make its twin and send to it; send: send to it; do: a command there (do SITE -- runs) |
| `[site]` | a site of machine.toml's [sites]; test: every site when left out |
| `--via PROFILE` | reach the site by this ssh profile alone |
| `rest…` | with do: the command, after -- |
| `--overwrite` | init, send: send though a file changed on the twin |
| `--probe` | test: on a Slurm login node, or SITE's twin over ssh: one short job comparing what a node sees with the login node (paths, file systems, locks, the tools' hashes, the network) |
| `--probe-wait MIN` | with --probe: minutes its job may stay pending before it is cancelled (default 15) |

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
| `site` | a site whose Runs retrieve fetched into sites/<site>/ |
| `AER` | the fetched Run, <A>/<E>/<R> |
| `--as AER` | the Run it becomes here (default: its next number) |

## `heimdall check`

check errand files: every configuration loaded, validated and planned

| Argument | Meaning |
|---|---|
| `CONFIG…` | configs to check (default: every configs/<folder>/*.toml with an [errand]) |
| `-D, --define KEY=VALUE` | override one value for this command (repeatable), in the file's own names: -D errand.events=100 |

## `heimdall explain`

a key of an errand file: its type, default and meaning (the schema's)

| Argument | Meaning |
|---|---|
| `key` | e.g. plot.axes.y.gutter, errand.events, cfgs.pdf.threads, quantities.<q>.points, rivet.analyses |

## `heimdall tools`

every tool folder: the work dir's tools/, Himinbjorg's, Heimdall's

| Argument | Meaning |
|---|---|
| `NAME \| new NAME…` | a folder to show, or new and a folder to make |
| `--json` | the rows as JSON: one object per row, keyed by the columns |
| `--package RECIPE` | heimdall tools new: a recipe the tool runs ([tool] packages; again for more) |
| `--runs COMMAND` | heimdall tools new: its program ([tool] executable) |
| `--from SOURCE` | heimdall tools new: the folder it starts from (exec, module: a copy; any other: extends it) |

## `heimdall build`

compile the work dir's module programs and Rivet plugins (make all)

| Argument | Meaning |
|---|---|
| `targets…` | make goals: all (the default), docs, or one source, <path>/<X>.exe or <path>/<x>.so |
| `--framework` | Heimdall's apps instead (Himinbjorg's apps/) |
| `--tests` | with --framework: the C++ tests too |
| `--clean` | empty the build first |
| `--configure` | probe the toolchain again (rewrite flags.mk) |
| `-j, --jobs N` | parallel jobs (default: every core) |
| `--plan` | say what it would do: what make would do (make -n); build nothing |

## `heimdall hepdata`

a HEPData record's YAML archive (size said first) into datasets/hepdata/, in datasets.toml, pinned with its sha256: "hepdata:ins<N>v<V>/d01-x01-y01" its table

| Argument | Meaning |
|---|---|
| `record` | ins<N> (its latest version) or ins<N>v<V> |
| `--list` | the saved record's objects, read from datasets/hepdata/, no network |

## `heimdall setup`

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

## `heimdall recognise`

record work dirs by title, in Himinbjorg's workdirs.toml (gjallarhorn <title> goes to one)

| Argument | Meaning |
|---|---|
| `[path]` | a work dir, or a folder to search below (default: here) |
| `--as TITLE` | record the work dir under this title instead |
| `--list` | every title, its path, and whether it is still a work dir |
| `--forget TITLE` | take a title out of the record |
| `--path TITLE` | print the work dir of TITLE (gjallarhorn asks this) |

## `heimdall context`

what an AI working in a work dir needs first: the model, a whole errand file, commands, where to read more

## `heimdall where`

which Heimdall and which work dir this shell sees

| Argument | Meaning |
|---|---|
| `--heimdall` | only Heimdall's folder |
| `--work` | only the work dir (exit 2 outside one) |

## `heimdall stack`

this machine's stack: heimdall stack build|list|status|doctor [options]

## `heimdall image`

Apptainer images of Heimdall and a Himinbjorg: list them, or build one

| Argument | Meaning |
|---|---|
| `[action]` |  |
| `KEY=VALUE…` | build: packages=@kit (default @primary), cores=N, root_cores=N |
| `--name NAME` | build: the image's name (default: the toolkit's) |
| `--dirty` | build: take uncommitted changes as they are |
| `--here` | build on a Slurm login node: here, not as a Slurm job |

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

## `heimdall docs`

the docs as one searchable page: settings, pages by reader, their graph

| Argument | Meaning |
|---|---|
| `--drift` | instead: pages whose code changed since the docs were last crystallised, with no live doc naming them |
| `--no-open` | build it and print where, without opening a browser |

## `heimdall cd`

cd to a work dir's folder: heimdall cd ASSIGNMENT [configs|modules|results|records|logs] (gjallarhorn.sh's shell function)

## `heimdall refresh`

reload this shell's environment (gjallarhorn.sh's shell function)

## `heimdall quit`

leave this shell's environment (gjallarhorn.sh's shell function)

## `heimdall help`

a command's help: heimdall help <command>, or library and one of its actions

| Argument | Meaning |
|---|---|
| `command…` |  |
