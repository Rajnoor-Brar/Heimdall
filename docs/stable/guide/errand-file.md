---
id: errand-file
summary: an errand file's anatomy, a complete example, which value wins, imports and starting a new assignment
code: framework/core/errand/config.py, framework/schemas/run.toml
---

# The errand file

A table per concern: `[file]` (how the file is read: imports, vars), `[errand]` (the errand, and what every configuration starts from), `[cfgs.<name>]`, `[tools.<name>]`, `[quantities.<name>]`, `[plot]`, `[stats]`, `[report]`, `[slurm]`, and `[heimdall]` (the commands' own flags). Every key: [errand settings](../../reference/settings/errand.md), [tools](../../reference/settings/tools.md), [plot](../../reference/settings/plot.md).

**On this page:** [Which value wins](#which-value-wins) · [A study built on another](#a-study-built-on-another) · [Presets](#presets) · [A new assignment](#a-new-assignment)

```toml
# configs/Demo/mini.toml
[errand]
name       = "mini"
assignment = "Demo"
configuration = "pdf"              # the default configuration: what `heimdall run Demo/mini` runs
events     = 100_000
threads    = 8
chain      = [["pythia", "rivet"], "yd2rt"]   # group 1 runs together, then group 2

[cfgs.single]                      # a configuration: one recipe
description = "One point, at the fixed beams and PDF"

[cfgs.pdf]
description = "Two proton PDFs at the fixed beams"
points      = "pdf"                # 2 points

[quantities.energies]              # the vocabulary knows it: Pythia's Beams:eA, Beams:eB
fixed  = "27x920"                  # the point a configuration that does not vary it takes
points = [{ tag = "27x920", value = [920, 27.5] }, { tag = "18x275", value = [275, 18] }]

[quantities.pdf]                   # PDF:pSet = <value>, as written
fixed  = "MSTW08lo"
points = [
  { tag = "MSTW08lo",  value = "LHAPDF6:MSTW2008lo68cl",         label = "MSTW 2008 LO" },
  { tag = "NNPDF23lo", value = "LHAPDF6:NNPDF23_lo_as_0130_qed", label = "NNPDF 2.3 LO" },
]                                  # or Pythia's own sets: value = 13

[tools.pythia]                     # the table's name is the tool
card   = "ep.cmnd"                 # beside this file: the physics
output = "events.hepmc"            # rivet reads it in the same group: a FIFO

[tools.rivet]
input    = "pythia"                # what pythia writes
analyses = ["photo_eic"]
output   = "jets.yoda"             # read by a later group: a product, in results/

[tools.yd2rt]
input  = "rivet"
output = "jets.root"

[plot.output]
formats = ["pdf", "png"]

[plot.ratio]
show = true
```

- **The physics is in the base card.** A quantity renders an override into the point card, read after the base, so it wins.
- **A quantity says everything about itself:** its points, its `fixed` point, and where its value goes. A quantity that reaches no tool is refused: a value that changes a directory name and nothing else is the failure this framework is built to refuse. One of this file's that no configuration varies or fixes is said and left out of the run: it writes into no card and is in no identity.
- **A quantity's `label`** is what a reader sees for it, in LaTeX: a page's fixed lines and keys, a scan's x title, the landscapes, the summary's Best by value. A word of the vocabulary has its own. A name a user types (a folder, a tag, a CSV cell, `--plan`) keeps the name.
- **Connections follow from the chain:** [chains](chains.md). A tool's `copies`, a point split into `shards` and how they combine: [scale](scale.md).
- **Numbers and plots** are `[stats]` and `[plot]`: [plots-statistics](plots-statistics.md), [plots](plots.md). `[errand] stages` leaves either out ([plots](plots.md#plots-and-statistics-off)).
- **Folders:** a configuration's results go to its Run, `results/Demo/mini/01_pdf/`. A run goes into the Run made with its inputs, and asks when that Run holds other points: [paths](paths.md).
- **The assignment names where Runs go,** not where the file is: `records/<A>/`, `results/<A>/`, `build/<A>/` and the library's place. Left out, it is the file's folder under `configs/`; a file outside `configs/<folder>/` must name it. A file in `configs/x/` may name `assignment = "y"`; its bare `card`, `import`, `master`, `filters` and `style_file` names stay beside the file. Two files of one assignment whose configurations would write one Run folder are refused. `heimdall utils ls <X>` lists `configs/<X>/`, naming an assignment that is not the folder.
- **A Run's folder is `<prefix tags>_<folder>_<suffix tags>`.** `prefix` and `suffix` (in `[errand]`, inherited, or `[cfgs.<cfg>]`) list names whose tags are joined by `_`: a quantity (its fixed value's tag), `serial` (the Run's `NN`) or `events` (its count, `10k`). Unset, `prefix = ["serial"]`, and `suffix = ["events"]` for a configuration whose `events` is a list (its `folder` stays bare): `NN_<folder>`, `NN_<folder>_<count>`. A name in both is the suffix's; a quantity the configuration varies is left out (`--plan` says each); a name that is none of these, or a quantity with no tag there, is refused. The serial may sit anywhere (`suffix = ["serial", "pdf"]` makes `<folder>_01_<pdf tag>`). A configuration no serial names has one Run, `<folder>` with its other tags: a changed baseline there is refused, as a set serial's is, `--overwrite` and `--rerun` act on its points, `--new-serial` is refused. The appendixes are location, never identity.
- **Bundles** name groups of a quantity's values, `[quantities.<q>.bundles]`: a list of value specs, or `{ include = [bundles…], tags = [specs…] }` (the bundles first, `"all"` among them, in order, then the tags, `!` removing). A bundle named `all` or like a tag, an include naming none, a cycle or an empty bundle is refused at load. A set's filters, `fixed` and `--points q=<spec>` all read one value spec ([sweeps](sweeps.md)); the plot document keeps the bundles resolved.
- **`[errand] name` may be left out** when every configuration names its own folder (`[cfgs.<cfg>].name`): each Run goes in `results/<A>/<its name>/`. A configuration with neither is refused, each named. What is made for the errand as a whole (its own document `<A>/<E>/across`, a compare figure) needs one name, and is refused, naming the folders, until `[errand] name` is set.
- **A file may queue its run:** `[heimdall.run] queued_to = N` is `heimdall run --queued-to N` given by the file, the one target it may set (a `[heimdall]` key is its option's name in snake_case: `queued-to` is refused); `false` is none, and `-D heimdall.run.queued_to=false` runs it now.
- **`heimdall run … --plan --card <tag>`** shows the card a tool reads, each line with where it came from and what it replaced (`← [quantities.pdf] = NNPDF23lo, over ep.cmnd:14`).
- **Labels are LaTeX** (`$p_{T}$ > 4 GeV`), with words outside `$…$` as written. Write them in single quotes: in `"…"`, TOML reads a backslash as an escape. A label in ROOT's TLatex is refused with its LaTeX as the hint.
- **Your editor can check a file as you type:** put `#:schema <Heimdall>/framework/schemas/run.schema.json` on its first line (Taplo, Even Better TOML).

## Which value wins

Lowest to highest:

```
<tool>/quantities.toml (shipped < machine < work dir)  <  [file].master  <  [quantities.<q>].to  <  -D
a quantity's fixed  <  [cfgs.<name>].fixed  <  -D …fixed…  <  the value the point's `points` gives it
[errand]  <  extends  <  [cfgs.<name>]  <  -D
presets  <  [file].import files  <  this file
[plot]  <  [plot.figures.<figure>]
```

`"default"`, on a key that accepts it, means the layer below's value, as if left out. `"native"`, on page keys that say so, means what the drawing tool does by itself. `heimdall run … --show-config` says where each value came from.

An errand file has exactly the top-level tables its reference lists; any other is an error. Everything is checked at plan time, before any process starts: [validation](validation.md).

## A study built on another

Import rather than copy, and write only what differs:

```toml
[file]
import = [{ from = "validation", only = ["tools", "quantities", "plot"] }]
drop   = ["tools.yd2rt"]            # its ROOT conversion: this study draws from the YODA

[errand]
name       = "seed_study"           # a file names its own errand: it never takes its import's
assignment = "Demo"
events     = 1_000_000
chain      = [["pythia", "rivet"]]

[tools.rivet]                       # one key over validation's rivet table: the rest stays
copies = 10
```

- **`only`** takes those tables or dotted keys and nothing else. Without it, the whole file comes.
- **`drop`** takes things back out, before this file's tables. One that names nothing an import gave is refused, so a typo never keeps what it meant to remove.
- **This file wins.** Its quantity or configuration replaces the imported one whole; its tool table's keys, `[plot]`, `[slurm]` and `[errand]`'s merge key by key.
- **Imports nest,** depth-first, and `Other/study` imports another assignment's file, whose cards stay its own. An unchanged tool's points keep their identities, so nothing reruns for being imported.

**A refusal names the file that wrote the key:** an unknown table or key, a type or a bound at any depth in an imported file (`[cfgs.x.typo]`, `[plot.bogus]`) names that file, not the importer; a `-D` key names `the command line (-D …)`.

**Vars** (`[file.vars]`): `name = value`, cited in any string as `{var:name}`, replaced after imports and `-D`, so an identity sees only the result.

## Presets

Heimdall's defaults for `[stats]`, `[ranking]`, `[report]` and `[plot]` are a file, `framework/schemas/presets/default.toml`, named `heimdall:default`. Every file is read with it laid under: below its imports and itself, which win key by key. The default preset gives the metrics a table computes and ranks, and the report's sections.

```toml
[file]
presets = false                    # read with none: no metrics, no report sections
# presets = ["heimdall:default"]   # the same as leaving it out; a list names others, in order
```

- Only the file being run's `presets` is read; an imported file's is not, so there is one preset layer.
- A preset holds `[stats]`, `[ranking]`, `[report]` and `[plot]` alone, none of them in an identity.
- `heimdall:<name>` is also a name an import or a report's `template` takes. A name with no preset is refused, listing the presets.
- `drop` takes back what a preset gave, as it does an import's.
- `--show-config` ends with a line a key a preset gave: `stats.metrics   from heimdall:default`.
- With `presets = false` and no `[stats]`, the stats stage measures nothing.
- A Run's plot document names its presets and is read with them as they are now; its snapshot keeps a copy of each, `config/.presets/<name>.toml`, which a run of the record reads.

## A new assignment

A new study sharing nothing with the others is a new work dir: `heimdall utils setup <dir> --assignment <A> --git`. A new assignment in a work dir:

1. `configs/<A>/`: the native base cards, and an errand file with `[errand] assignment = "<A>"`.
2. `modules/<A>/`: Rivet plugins in `Rivet/<name>.cc` (with `.info`, `.plot`, `.yoda`), programs as `<Name>.cc` with a `// requires:` line. Headers beside them are shared by both.
3. `heimdall utils build`, `heimdall utils check <A>/<E>`, `heimdall run <A>/<E> --plan`.
