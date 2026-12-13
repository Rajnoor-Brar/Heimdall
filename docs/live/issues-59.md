---
id: live-issues-59
summary: round 59's fixes of the accumulated issues (2026-12-13): cores in a Slurm job, an errand's Run rows, and what each fix changes for a reader
affects: slurm, rank, plots-across, plots, housekeeping
issue: I-257, I-154, design 29 D4, I-194, I-172, I-210, I-187, I-188, I-189, I-190, I-191, I-132, I-223, I-225, I-226, I-214, I-252, I-253, I-133
code: framework/runner/paths.py, framework/runner/rankcmd.py, framework/runner/cluster.py, framework/runner/record_snapshot.py, framework/runner/cli_plot.py, framework/runner/cli_house.py, framework/runner/cluster.py, framework/runner/session_plan.py, framework/runner/stages.py, framework/runner/plot.py, framework/runner/watch.py, framework/runner/schema.py, framework/runner/config_imports.py, framework/runner/complete.py, env/complete.bash, recipes/build_stack.py, framework/runner/cluster_probe.py, framework/schema/run.toml, framework/runner/formats.py, framework/runner/setup.py, framework/runner/plot_pages.py, framework/runner/measures.py, framework/runner/post.py, framework/runner/plot_checks.py, framework/schema/figure_classes.toml
---

# Round 59: the accumulated issues

## Now holds

- **The cores a process may use** (`paths.usable_cores`) in a Slurm job are the smaller of `$SLURM_CPUS_PER_TASK` and the process's affinity, so a `taskset` inside a job is heard; a site that binds no affinity still gives the allocation (I-257).
- **`rank <A>/<E>`**, a row an errand's Run: the Run's loss and its best point are over its passing points; a vetoed point (`gates = true`) is counted in a `vetoed` column (JSON: `vetoed`) and is never a Run's best (I-154).
- **A Slurm job's script** writes `$HIMINBJORG`, the loader it sources and each root variable (`HEIMDALL_RECORDS`, …) resolved (`cluster.real`), as it writes the work dir: a node that mounts only the real path (no `/home/<user>` link to `/users/home/<user>`) finds them (design 29 D4).
- **A Run's mark before round 10**, a `tag` file in `records/<A>/<E>/<R>/` or a `tag` label in its `mark` file, is refused when read, naming the file: it was lost unsaid. `tag` is no label's name (I-194).
- **`plot <A>/<E>/<R>` naming no Run**, or a `results/…/<R>/plot.toml` that is not there, says `no Run <A>/<E>/<R>` and names the errand's Runs nearest it (else all of them, else `heimdall utils ls <A>/<E>`), never a missing errand file (I-172).
- **`u-lib reinstate`** refuses a work dir whose `reports/<A>/` holds anything, as its `records/<A>/` and `results/<A>/`, naming each: an archive's report is never merged over one there (I-210, the developer's choice 2026-12-13).
- **`run --with slurm --plan` writes nothing**: no `cluster/<stamp>/` folder, no `.dry` Run, no script. It prints each script, headed `── <job>.sbatch (not written) ──` and indented four spaces, then the sbatch lines and `dry run: nothing written, nothing submitted`; the folder a submission would make is said `(not made)`. A Run's number does not move. `tests/runner/test_plan_writes_nothing.py` runs every command's `--plan` under a read-only work dir (I-187).
- **`u-res report --init` with `--plan`** is refused before anything is written (I-187).
- **The plot stage alone is a look, by `--stages plot` or by `[errand] stages = ["plot"]`** alike (`session_plan.looks`, the one place it is decided): configured, no job registered, no snapshot rewritten, `--detach` and `--queued-to` refused. A run's verdict names the stages that ran (`plot done`, not `combine, post, plot done` with no combined group and no post tools), or `nothing to run: … have no work here` (I-188).
- **A compare figure is drawn once a job**: in a sweep run in one process, from its last document; in a queued sweep (a worker a configuration), by the last member of the sweep that the figure names, once all its configurations have complete points (I-189, decided 2026-11-29).
- **The live view at any width**: a row is one line, never wrapped. Below a tool row's width its bar goes, then its rate, and what is left is cut with `…`; the summary and the keys line are cut alike, so the frame is as tall as its rows and the keys stay last (rendered at 40, 60 and 80 columns in `test_live`) (I-190).
- **A refusal names the file that wrote the key**: an unknown table or key, a type or a bound at any depth in an imported file (`[cfgs.x.typo]`, `[plot.bogus]`, `[stats] bogus`, …) names that file, not the importer; a `-D` key names `the command line (-D …)` (I-191, V421).
- **TAB past an `=` or a `:`**: the bash function rebuilds the words from `COMP_LINE` up to the cursor, split at whitespace alone, so `-D a.b=1 <TAB>` goes on to the next argument and `--state=ru<TAB>` completes `running` (an option's `--name=value` word completes its value); a candidate is cut back to the piece past the word's last `=` or `:`, the piece bash replaces (I-132).
- **A rebuild installs into an empty folder**: before the first package installing into a folder is configured, the old install is moved to `<folder>.old`, removed once the last package of that folder is built (FastJet's is fjcontrib's too, ThePEG's Herwig's); an aside a failed try left is kept, as the older install. A folder one of whose packages this build leaves as it is, is installed over and said so. The dry run's script shows both steps (I-223).
- **The probe's job asks for its own five minutes** (`cluster_probe.OWN`), whatever `[slurm] time` says in `machine.toml` or `heimdall.toml`: a work dir's hours held it in the queue. Its other keys (`cpus`, `account`, `partition`, `setup`, …) are still theirs (I-225).
- **`pixi install` is tried `base_tries` times** (`recipes/settings.toml`, default 3), `base_wait` seconds (60) before the second try and doubled before each next: a stream cut from conda-forge fails a try, not the build. Each retry is said and written in `forge/logs/base.log`; the dry run's script loops alike. `build_stack.py --fetch-only` stays postponed, as round 38 left it (I-226).
- **The landscape's colour map has one default, the look's**: `framework/stats/style.toml`'s `[landscape] map` (`viridis_r`); `[stats] landscape_map`'s schema default is `default`, which names it, and may be written so (I-214, the developer's choice 2026-12-13).
- **Heimdall asks HEPData as itself**: `utils hepdata` and `utils setup`'s dataset fetches send `User-Agent: Heimdall/<revision>` (its first 12 characters; `Heimdall/local` from a checkout with changes), `formats.open_url`: HEPData answered urllib's own with 403 (I-252, the developer's choice 2026-12-13).
- **A HEPData record that is a Rivet analysis takes the analysis's names**: when the stack's Rivet has exactly one analysis whose `.info` gives the record's Inspire id, its objects are `/REF/ZEUS_2012_I1116258/…`, as HEPData's own YODA export names them, not `/REF/ins1116258v1/…` (`formats.ref_name`); a map's `hepdata:<record>/<object>` still names the record. A record of two analyses keeps its own name, said in what `utils hepdata --list` skips. A converted file is converted again when the name changes (I-253, the developer's choice 2026-12-13).
- **One merge a job**: `combine` merges a configuration's points in the record, a set's `merge` merges them at drawing (`how = "combine"` by the same rivet-merge -e). The `merged` figure is gone: `class = "merged"` is refused, naming the set entry `[plot.sets.<s>] merge = { <quantity> = "all", how = "combine" }`, and `over` is no figure key. A merger (`merge`) in a configuration's `post` (`after`) is refused, naming both (I-133, the developer's choice 2026-12-13). `plotmerge` stays for now, asked at the hand-over: it merges nothing, and nothing else makes its one file.

## Decisions

- **The look's file owns the landscape map's default** (I-214, the developer's gate 2026-12-13): the schema says `default`, as `[stats] formats` does.
- **A record Rivet has takes the analysis's names** (I-253, the developer's gate 2026-12-13); Rivet's catalogue (`.info`'s `InspireID`) tells, since HEPData's YAML archive does not name its analysis.
- **One merge a job** (I-133, the developer's gate 2026-12-13): `combine` in the record, a set's `merge` at drawing; the `merged` figure (V82) and a merger in post retired.
- **V569's dry run reversed** (I-187, the developer's gate 2026-12-13): the 2026-11-29 decision, `--plan` writes nothing, holds for a submission too. A `.dry` Run an older dry run left is still taken back by the next real run.

## Stable pages need

- `slurm`: line 33's "write the job scripts" and line 57's dry-run paragraph become this page's I-187 line; `decisions/cluster.md`'s V569 gains "its dry run writes nothing (I-187)".
- `plot-stage` (internals): line 49's "drawn by each of its configurations' stages" becomes this page's I-189 line.
- `setup/cluster`: line 43's "It reads `[slurm]` from `machine.toml` and the work dir's `heimdall.toml` alone" gains "its time its own five minutes" (I-225).
- `setup/base`: the base's paragraph gains `base_tries` and `base_wait` (I-226).
- `decisions/drawing`: V534's "`[stats] landscape_map` `viridis`" gains "its default since I-214 `default`: the look's `[landscape] map`, `viridis_r`".
- `guide/plots-figures`: the `merged` row of the classes table (line 23) and its section (line 45) go, to a line that it is gone and the set that does it; `guide/scale`: line 57's "use a `merged` figure" becomes a set's `merge` with `how = "combine"`; `tools/merge`: its summary's and line 16's "merged figures use it" go, and "in post" becomes "in combine"; `decisions/plots`: V82 gains "retired (I-133): a set's merge".
- `tools/plotmerge`: "The plot stage makes the same file itself in `.cache/`" is false: nothing calls `App_yd2rt --merge` but this tool (I-133).
