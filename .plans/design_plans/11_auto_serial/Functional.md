# 11 · Functional spec

## 1 · The keys · closed 2.1

```toml
[errand]
serial = { auto_mode = "occupy_first" }    # or "append_last" (the default); or an integer, as today
```
- An integer is a fixed serial, as today. A table, or the key left out, lets the runner number the Run.
- `[cfgs.<name>] serial` overrides it, either form.
- `auto_mode` names another value: refused, listing the two.

## 2 · Which Run a run goes into · closed 3.1, its `--why` nearest 11b 2.1

| On disk, among `<A>/<E>/NN_<label>` | Run taken | Said |
|---|---|---|
| a Run whose baseline matches | that Run; its complete points skipped | `serial: 03_default has this baseline: its complete points are skipped` |
| several match (made before this change, or copied) | the newest of them | the same line, naming it |
| none matches, `append_last` | the last serial + 1 | the run's title shows the number, as today |
| none matches, `occupy_first` | the first free serial above zero | the same |
| none at all | 01 | the same |

- A point whose own inputs changed inside a matching Run (a swept value's card lines), S7, **replaces its old self in place**: pooled, the link to its old library entry is removed and the new one linked (the old entry stays in the library); in the Run's own folder, the old point is overwritten. `--plan` and the run's start say once: `3 point(s) changed inside 03_default: run again in place (2 relinked, 1 overwritten)`.
- A Run made before this change has no `config/baseline.toml` until `heimdall records upgrade` writes it (S12); until then it matches nothing, and `--plan` says so once: `serial: 01_default, 02_default have no recorded baseline: heimdall records upgrade <A> records them`.
- Each complete point of the matched Run prints today's line: `── point 11/480: <name>: complete, skipped (--rerun to run it again)` (S10).
- `--plan` prints the same line.
- `--why` adds, when nothing matches, the nearest Run (fewest differing parts) and what differs:
  ```
  serial: no Run of default has this baseline; nearest 03_default: pythia's base card, events
  ```

## 2a · A matching Run with other points (S13–S18) · closed 11b 1.1

The baseline matches `03_default`, and the config's points are not the Run's: some more, some fewer, or both. Before anything starts, and before the run goes to its worker:
```
serial: 03_default has this baseline, with other points
  12 more:   NNPDF31lo_pt40, NNPDF31lo_pt60, NNPDF31lo_pt80, … (12)
   4 fewer:  CT14lo_pt80, CT14lo_pt100, … (4: 3 pooled, 1 its own; 4 complete)
o  overwrite 03_default: remove the 4, append the 12
n  a new serial: 04_default (append_last)
q  do not run
[o/n/q]
```
- **o:** the 4 are removed from the Run (below); the 12 run in it; the rest are skipped if complete, as today.
- **n:** a new Run, numbered by `auto_mode`; `03_default` is not touched.
- **q** (and Ctrl-C): nothing runs, exit 0, `not run: cancelled`. On a sweep, `q` on any configuration cancels the sweep.
- Only more, or only fewer: the same question, with one list.
- **What is compared:** the config's full points against the Run's, never `--points`' choice: `--points` picks what this run runs, not what the Run holds.
- Changed points (S7) are listed too (`3 changed: run again in place`), but do not by themselves ask.

**What "remove" means** (S14), for each point the config no longer has:

| The point is | Removed |
|---|---|
| pooled | the Run's link (`records/…/points/<name>`, and the results' link); its entry in the Run's `points.json`; `config/<name>/`; its curves in the Run's plot documents and statistics, which the next drawing remakes. The library entry stays, and other Runs linking it are untouched |
| the Run's own | all of the above, and its records, results and logs |

**When it is asked** (S15): by the command typed, after the config is processed (loaded, the baseline taken, the Run matched, its points compared, no tool planned), and before the run starts, queues or detaches. The answer goes to the worker as `--overwrite` or `--new-serial`, so the worker asks nothing. If the Run changed between the question and the worker's start (another session), the worker refuses rather than act on an answer to another question.

**No terminal** (S16): the answer is `n`, a new serial, said in the log: `serial: 03_default has this baseline, with other points (12 more, 4 fewer); no terminal to ask: a new serial, 04_default (--overwrite to overwrite)`. `--overwrite` or `--new-serial` on the command line answers it in advance anywhere.

**Queued and swept** (S17, S18): asked in configuration, before queuing, and for a sweep, every configuration's in turn before the first executes ([12](../12_phases/Functional.md)).

## 3 · What is in the baseline · closed 1.1 (its `--why` listing: 11b)

| In | Not in |
|---|---|
| each tool of the chain: its tool, its executable's sha256, its base cards' text, its options and flags | the swept quantities' values, and what each value writes (its card lines, its options) |
| the fixed (static) quantities' values | which points `--points` picks |
| events, threads, the seed rule (`seed_type`, `manual_seed`) | `[plot]`, `[stats]`, `[report]`, `plot_points`, titles, tags, `description` |
| the chain, `@quantity` entries by name; `prelim`; `pre` and `post` | the config file's name and path, the work dir's path |
| the swept quantities' names | |

The parts are listed by `heimdall run <config> --why`, so the developer sees what a match compared.

## 4 · What a Run records it was given (S9, S11) · closed 2.2, `heimdall diff` 11b 2.1

Written into the Run's `records/<A>/<E>/<R>/config/` when the run is planned, before any point runs or any library entry is linked. A point's folder is rewritten when its inputs change (S7).

```
config/
  snapshot.toml               # as today: the config's name, files' sha256, revision, when
  <A>/…                       # as today: the config files, as configs/ holds them
  baseline.toml               # the baseline: its parts (§3) and its sha256
  pythia.base.cmnd            # each tool's processed base card: its base cards merged, before any point's values
  rivet.base.toml             #   (one a tool that has a card or a config; named <tag>.base.<ext>)
  NNPDF23lo_pt40/             # one folder a point, by its label
    point.toml                #   its values, identity, library key, seed, and what its values wrote
    pythia.cmnd               #   each tool's final card, as the tool read it
    rivet.toml                #   each tool's final config
  pre/, post/, <combined>/    # the stages, alike, when the configuration has them
```

A point's `point.toml`:
```toml
name     = "NNPDF23lo_pt40"
index    = 11
identity = "<sha256>"          # as today's identity
library  = "3f2a9c1e0b7d4a55"  # when pooled
seed     = 1234567

[values]                       # its swept quantities
pdf    = { tag = "NNPDF23lo", value = "NNPDF23_lo_as_0130_qed" }
pt_min = { tag = "pt40", value = 40 }

[writes.pythia]                # what those values gave each tool, over its processed base card
card    = ["PDF:pSet = LHAPDF6:NNPDF23_lo_as_0130_qed", "PhaseSpace:pTHatMin = 40"]
options = {}

[given.pythia]                 # the rest of what the tool was given: identity_parts' own, but the card (beside, as a file)
exe_sha256 = "…"
argv       = ["…"]
options    = {}
```
- **Inputs only, never state.** Whether a point is complete, its products and its last cause stay in `points.json` and the point's records.
- **The Run owns them.** Files of the Run, never links, so two Runs compare by their folders alone: `diff -r records/<A>/<E>/01_default/config records/<A>/<E>/03_default/config`, and one point's card by `diff` of two files.
- **`heimdall diff`** reads them, so it compares points that failed or never ran too.
- **A name that would clash** in `config/`: a point labelled as the Assignment (the config files' folder), or as a file there (`snapshot`, `baseline`, `<tag>.base`), is refused at plan time, naming the quantity value to retag. No point is so named in the fixtures; the implementer checks a real study's names read-only.
- A run of its own snapshot (`heimdall run <A>/<E>/<R>`) reads `config/<A>/` as configs, as today; the point folders are not configs to it.

## 5 · Which Run a reader takes · closed 11b 2.1

`heimdall plot <config> [cfg]`, `heimdall rank <config>`, `heimdall report` of a config, a compare figure's `"<config>:<cfg>"`, `results.load(config, cfg)`:
- the Run whose baseline matches the config now (S1);
- else this file's last Run, with one line: `plot: no Run of default has this baseline; drawing 03_default, where this file last ran`;
- else refused, as today: `nothing to draw`.
- A Run named directly (`<A>/<E>/<R>`) is taken as named.
- `results.load` prints nothing, and plans nothing: the fingerprint needs no tool installed beyond reading the executable's sha256, which `results` takes from the Run's snapshot when the tool is gone.

## 6 · `heimdall clean`, now and with S5 · closed 11b 3.1

**Now** (`house.clean_targets`, `house.py:1127`; `heimdall clean [config] [--dry-run] [--yes] [--records]`):

| What | Lifecycle (V157) | Removed |
|---|---|---|
| `records/<A>/<E>/<R>/logs/<point>/` of a planned configuration, for points no plan has | ephemeral: the working folders, tools' logs | yes |
| `.partial` leftovers in `logs/` and `results/<A>/<E>/<R>/` | ephemeral | yes |
| with no config named: the `logs/` of every `<A>/<E>/<folder>` no planned configuration uses, **older serials of a planned label among them** | ephemeral | yes |
| with no config named: `.cache/<A>/<tool>/` prepare caches no plan references (not `checks`, `datasets`, `plots`) | derived | yes |
| `records/<A>/<E>/<R>/points/<point>/` (identity, provenance, completion) no plan has | records | only with `--records`, asked even with `--yes` |
| `results/` | results | never: listed only |

So today an older serial of a configuration keeps its records and its results, and loses its tools' logs (`heimdall log <A>/<E>/01_<label>/…` then finds nothing).

**With S5:** a folder `NN_<label>` of a planned label keeps its `logs/`. The listing says `kept: logs of 12 older Run(s) of planned configurations`.
