---
id: outputs
summary: what a run writes and where: records, results, reports, cache; what is kept; what may be deleted; reading results from Python
code: framework/core/tools/results.py, framework/core/tools/tools.py, framework/core/primitives/paths.py
---

# Outputs

Each tree has one purpose. **`records/`** is what a run needs while it runs or is launched, and what traces it back. **`results/`** is what matters afterwards. **`.cache/`** is rebuilt on demand, and `rm -rf .cache` is always safe. A run writes nothing else, and nothing in Heimdall.

`<E>` is the errand's name; `<R>` is the Run's folder, by default `NN_<folder>`, its serial and its configuration's folder: the appendixes name it otherwise ([errand-file](errand-file.md)). points.json and the `run started` event record its `serial` and `folder`. `<point>` is the swept tags joined by `_`, or `point`.

```
records/<A>/library/<key16>/   a library point's records (the default), beside results/<A>/library/<key16>/ its products; index points.jsonl
records/<A>/<E>/<R>/
  points.json           every point's values, products, identity, state
  status.jsonl          the last run's events, with keep journal; log/status-<t>.jsonl the ones before
  tag                   the folder's tag and labels (TOML), when it has any
  points/<point>/       provenance.json identity.json .complete attempts.jsonl   (delete only with clean --records)
                        while it runs: live.json (its present), .lock and .lock.holder (who holds it)
  points/pre/, post/, <combined group>/   the same, for the stages
  logs/<point>/         cards/ config/ context.toml commands.sh <tag>.log (each tool's digest)   <tag>.full.log with keep logs
                        cards/: <tag>.<ext> the card the tool reads, <tag>.json where each value came from, <tag>.point.<ext> the point's own lines (read by no tool)
                        history/<n>/: earlier attempts' logs and cards
                        while it runs, and kept when it fails or with keep work: FIFOs, scratch files, shards
  logs/plot/            the plot stage's failures
  config/               the errand file, its imports and cards it ran with, snapshot.toml, .presets/ (the presets it read);
                        what each point was given: baseline.toml, <tag>.base.<ext> (each tool's base cards merged),
                        <point>/point.toml and its final cards, and pre/, post/ alike: inputs only, files never links
  launches/<stamp>/     a run each (local or on Slurm): launch.json, jobs/<id>/ (state.json, events.jsonl: a job's
                        present and account), points.lock, a submission's scripts, jobs.toml and logs/; the latest
                        [run] log runs local ones kept (run-tree). cluster/<stamp>/: an older Heimdall's submissions

results/<A>/<E>/<R>/
  plot.toml             its plot document, what every drawing reads
  report.toml           its report's recipe
  points/<point>/       the products only (a link into library/ for a library point)
  pre/, post/           the stages' products
  plots/<set>/[<batch>/][<figure>/]<object>.<fmt>   pages, with index.html (the set's gallery); plots/index.html links every set: both in the one shell
  plots/<set>/<figure>/  a view figure's copy of a stat set's view
  plots/<set>/sheets/<figure>.{pdf,png}
  statistics/[<set>/]   numbers/ (statistics.csv and .json, set.json, the analyses' tables, costs.csv, explorer.json, inputs.sha256, stamps.json), views/, summary.html and .pdf, explorer.html and explorer.data.json; flat until a set of its own
  statistics/table/     the Run table, a csv a lens
results/<A>/<E>/compare/<figure>/   a compare figure's pages

reports/<A>/<E>/<R>/    figures/ stats/ tools/ tex/ report.pdf index.html

.cache/<A>/plots/<E>/<R>/   the drawing's working files: the merged sweep, page documents, derived YODAs, inputs/ (a point's products assembled), measures/ (the measurement store), stats/<set>/summary/ (a set's summary TeX project)
.cache/<A>/<tool>/<key>/    prepare caches (slow to rebuild: an integration)
.cache/<A>/reproduce/<identity>/   heimdall u-rec reproduce's run
build/                  compiled modules and Rivet plugins
```

**Written whole.** A set's `statistics.csv` and `statistics.json`, its stamp `inputs.sha256`, the across document and a cluster submission's scripts are written to a side file and renamed (`fileio.write_atomic`), so a stop mid-write leaves the old file or none. Measuring takes a set's stamp out before it clears the set and writes it last: a measuring stopped between the set's files leaves no stamp, and the next drawing measures the set again. A run, `plot` or `stats` below the machine's free-space floor (`[disk] free_gb`) is refused before it writes.

## The points library

By default (`[errand] library = true`) the generation points of an Assignment are pooled: a point whose physics another Run or Errand of it already made is not run again, and its `points/<name>` is a link into the entry (`"fill_only"`: the run makes the entries alone, with no manifest, combine, post or plot, and removes its links at its end). `library = false` keeps every point in the Run's own folders.

`"existing_only"` links the points the library holds and generates nothing, no `pre` stage either: a point it lacks stays in the sweep, its state `absent` in points.json with the cause `not in the library`, and `combine`, `post`, `plot` and `stats` take the present points, skipping an absent one as a failed one. `--plan` and the run say how many are in the library; `heimdall status` counts `absent`.

`--rerun`, or a configuration none of whose points the library holds, is refused at planning. Nothing in an identity or a seed changes. [Identity](../internals/identity.md) says what the key is.

- **A Run's own folders stay its own.** A point whose folder in its Run holds anything and is not a link is run, skipped and drawn as before, nothing of it moved, until `heimdall u-lib adopt` pools it; a run and `--plan` say how many such points there are, naming `adopt`.
- **Copying a Run:** a pooled point is a relative link into the library, so copy a Run's folder by following the links, `cp -rL results/<A>/<E>/<R> /somewhere/`.
- **Points of one physics:** two points of one Run whose inputs differ in name only (a quantity no tool reads) have one key, so one entry, run once: the first to take its lock runs it, and each other waits, links its `points/<name>` to the entry and says `from the library: another point of this run ran its entry`, counted complete. A point another session holds is still skipped, naming its pid.

```bash
heimdall u-lib list [A]           # entries: tags, events, seed, complete or not, who made each, who links it now
heimdall u-lib verify [A]         # each entry complete for its key, products there, links resolve; fixes nothing, exit 1 on a problem
heimdall u-lib prune [A] [--duplicates] --yes   # the entries no Run links; without --yes it only says
heimdall u-lib adopt <A>/<E>/<R> --yes          # file a Run's finished points into the library, and link them back
```

`--rerun` reruns a library point in its entry, replacing it for every Run that links it; `--rerun --plan` lists those Runs, and the run's start says them. `heimdall u-rec clean` takes a Run's link away and never an entry. `prune` and `adopt` refuse while a job of the work dir goes.

`adopt` judges a point by its recorded parts: a point whose key is already in the library is linked to that entry and its own folders stay beside the link as `<name>.adopted-duplicate`; an unfinished entry of its key stops it. A duplicate drawn with another seed than its entry is other events, and `prune --duplicates` keeps it.

Adopt rewrites the Run's `points.json` and its plot document with the keys, so the Run reads complete, keeps its number and draws as before; its config need not pool, since the link is the record of the adoption.

## What a run keeps

Besides `records/` and `results/`, a finished point keeps its `cards/`, `config/`, `context.toml`, `commands.sh` (each tool's command line, folder and environment), each tool's digest and `history/`, and prepare caches. A failed point keeps everything. Deleting `logs/<point>/` reruns nothing, but loses those.

More with a `keep` word: `logs` (every tool's whole output), `journal` (`status.jsonl`), `work` (a finished point's whole working folder), `cache` (card checks, converted data, the plot stage's working files). The words come from `heimdall run --keep` (`--logs` and `--journal` are two of them), the work dir's `heimdall.toml [run] keep` and the machine's `machine.toml [run] keep`, together.

`[run] log` in those files sets a digest's `head` and `tail`, the history's `digests` and `full`, a detached worker's `worker_every` (seconds between its progress lines, 60), `runs` (how many runs' logs a Run keeps, its last counted: 5; 0 keeps every one) and `compact` (a clean run's log compacted: true).

## Results from Python

For notebooks and statistics tools:

```python
from runner import results     # framework/ is on the base's path; elsewhere, sys.path.insert(0, os.environ["HEIMDALL"] + "/framework")

for point in results.load("Demo/jets", "energy_pdf"):
    print(point.name, point.values["pdf"].label, point.complete, point.yoda())
```

`results.load(CONFIG, CONFIGURATION)` reads `points.json` and returns its points. Each has `name`, `index`; `values` (quantity → `tag`, `label`, `value`, `swept`); `products` (name → path), `results`, `output`; `complete`, `identity`, `seed`; `page` (its `plot_points` values); `yoda()` and `root()`. For a configuration the runner numbers, the Run read is the one made with the config's inputs as they are now, else the Run this file last ran. `results.runs(CONFIG)` gives every configuration that has run. It plans nothing, so it needs no tool installed.
