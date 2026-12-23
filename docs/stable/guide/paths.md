---
id: paths
summary: how a path in an errand file resolves, how a Run's folder is named, and every placeholder
code: framework/core/primitives/paths.py, framework/core/tools/tools.py
---

# Paths and placeholders

## Paths

**On this page:** [Paths](#paths) · [A Run's folder](#a-runs-folder) · [In argv, cards and arguments](#in-argv-cards-and-arguments) · [In page texts](#in-page-texts)

Every key that takes a path has one convention root. There is no search path and no fallback. Roots are the work dir's, found by walking up from here, never the working directory itself.

| Written as | Resolves to |
|---|---|
| `name`, `sub/name` | the key's root, below |
| `./sub/name` | the work dir + `sub/name` |
| `/abs/path` | as written |
| `../x`, `a/../b` | an error: write `./…` or an absolute path |

| Key | Root of a bare name | Example |
|---|---|---|
| `heimdall run <config>`, `heimdall draw <config>` | `configs/`, `.toml` optional | `Demo/jets` |
| `[file].master`, `.import`, `[tools.*].card`, `.filters` | the folder of the file naming it. An import's `<A>/<E>` is from `configs/` | `ep.cmnd` |
| `[tools.*].executable` | `build/<A>/`, which must exist; `path:<command>` asks for a command on `PATH` | `Decay.exe`; `path:python3` |
| `[tools.*].input` | a tool table's name, another tool's `output`, a pre product; else under the point's folder | `"pythia"` |
| `[tools.*].output` | a FIFO or scratch file: the point's working folder. Anything else: the point's results, a product | `jets.yoda` |
| `[plot.data].file` | `datasets/`, or `rivet:<Analysis>` for Rivet's own | `rivet:ZEUS_2012_I1116258` |

**The one judgement:** what a tool writes is a product unless it is technical, a FIFO or a scratch file (`keep = false`). So a HepMC file kept for another configuration is a product: leave `keep` out.

## A Run's folder

`<E>` is `[errand].name`; when that is left out, each configuration's `name` ([errand file](errand-file.md)). `<R>` is `NN_<folder>` by default, `<folder>` being the configuration's `folder`, or its table key; `prefix` and `suffix` name it otherwise, `<prefix tags>_<folder>_<suffix tags>` ([errand file](errand-file.md)). `<point>` is the varied tags joined by `_` in `vary` order, or `point`.

**The serial `NN`** is where results go, never part of an identity:

- **Left out**, or a table `serial = { auto_mode = "append_last" }` (or `"occupy_first"`; v3 files), the runner numbers it, by the configuration's **baseline**: what every point is given before its own values (each tool the chain can run, its build and base cards, the fixed values, events, threads, the chain, the swept quantities' names; not a swept value, not `[plot]`, `[stats]` or `[report]`, not a title or a tag). A run goes into the newest Run of its folder recorded with this baseline, its complete points skipped. A Run of this baseline with other points asks, below. With none, a new number: `append_last` the largest + 1, `occupy_first` the lowest free. `--plan` says which and why; `--why` names the nearest Run and what differs when none matches. A point of the Run whose own values now write other card lines runs again in place, said.
- **Set** (`serial = 3`), the folder is yours. A run that would overwrite points made there from other inputs is refused, with the bump as the hint. `--rerun` overwrites them, and `--why` says what changed.

**The question.** A Run of this baseline holding other points (more, fewer, or both) asks, before anything runs:

```
serial: 03_default has this baseline, with other points
  12 more:   NNPDF31lo_pt40, NNPDF31lo_pt60, NNPDF31lo_pt80, NNPDF31lo_pt100, … (12)
   4 fewer:  CT14lo_pt80, CT14lo_pt100, CT14lo_pt120, CT14lo_pt140 (4: 3 pooled, 1 its own; 4 complete)
o  overwrite 03_default: remove the 4, append the 12
n  a new serial: 04_default (append_last)
q  do not run
[o/n/q]
```

`o` removes the 4 (their records, results, logs and library links; a library entry stays for other Runs) and appends the 12; `n` numbers a new Run; `q` runs nothing. Without a terminal it is `n`, said with `--overwrite` as the hint. `heimdall run --overwrite` or `--new-serial` answers it in advance, anywhere; `--plan` asks nothing and says what `heimdall run` would ask. A sweep asks each configuration's in turn.

A Run made before baselines were recorded matches nothing: run it again. Reading a config (`heimdall draw <config>`, `results.load`) takes the Run of its baseline too, else the Run that file last ran, said.

Two configurations of a file may not write one folder. Deleting a configuration's `logs/` or `.cache/` reruns nothing; deleting its `points/` makes every point "to run". A point another session is running is skipped, naming who, unless `--wait`.

## In argv, cards and `arguments`

`{{` and `}}` are literal braces. An argument that is exactly one list-valued placeholder is spliced. An unknown placeholder is an error with the nearest name.

| Placeholder | Is |
|---|---|
| `{work}`, `{heimdall}`, `{apps}` | the work dir; Heimdall; the compiled apps |
| `{exe}`, `{config}`, `{arguments}` | the tool's executable; its config file; its `arguments`, expanded |
| `{out}`, `{res}` | the point's working folder and results |
| `{input}`, `{inputs}`, `{named_inputs}`, `{in:<name>}` | the first input; every input (post: that product of every point); post's `<point>=<path>`; an input by name |
| `{file:<name>}` | a FIFO or scratch file of the point |
| `{input_sidecar}` | the first input's sidecar, only when its producer ran in an earlier group |
| `{output}`, `{outputs}`, `{partial:output}`, `{output_name}` | the first output's final path; every output's; its partial name, renamed after the checks; its file name |
| `{q:<quantity>}` | the point's value of an active quantity |
| `{threads}`, `{events}`, `{seed}` | the configuration's; the point's seed, filled in last |
| `{display_every}` | events between progress lines: a thousandth of the count, at least 100 |
| `{cards}`, `{card}` | the base cards then the point card; the combined card |
| `{analyses}` | rivet: `-a <analysis[:options]>` for each |
| `{prepared}`, `{prepare_card}` | the prepare cache entry; the card its step reads |
| `{context}`, `{context:<tag>.<key>}` | the point's context file; one value of it |
| `{points}` | pre and post: `points.json`, its `products`, `results` and `output` relative to the Run's folders, which its `roots` give as absolute paths |
| `{<option>}` | every key of the folder's `[options]` |

`{var:name}` is a `[file.vars]` value, replaced when the file is read, before any of these.

## In page texts

Titles, `[plot.legend].header`, axis labels, `[plot.data].legend`, a figure's `labels`, quantities' `labels` and the `.plot`'s own may cite the points. A page text's placeholder must have one value across the page's curves; a curve label's is its own point's. A name the points lack is refused at plan time.

| Placeholder | Is |
|---|---|
| `{batch}` | the page's batch: its page axes' values, joined (`{cell}` is refused, naming it) |
| `{q:<quantity>}` | the label of the quantity's value at the point |
| `{opt:NAME}`, `{opt:<analysis>:NAME}` | Rivet's: the analysis option at the point |
