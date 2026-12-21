---
id: tools-delphes
summary: the delphes tool: it reads a file, never a FIFO; its card and count check
code: framework/standard/tools/delphes/tool.toml
---

# `delphes`

```toml
[tools.delphes]
card   = "delphes_card_ATLAS.tcl"
input  = "pythia_file"            # a file from an earlier group: never a FIFO
output = "delphes.root"
```

Runs `DelphesHepMC3 <card> <partial output> <input>`. Card: the base without its comments, as written, then the point's Tcl `set {key} {value}` lines sorted, seed as `set RandomSeed <seed>`. **Count check:** the `Delphes` tree's entries, read with uproot. It is not an event producer, so it never moves the generator's seeds.

**Copies and shards** merge by [hadd](hadd.md): its `[copies] merge` and its `[shard]` handler, `append` alone (trees concatenate; nothing is weighted), so a stacking `combine` of a chain with Delphes is refused, naming it.

- **L11** Delphes cannot read a FIFO (it skips zero-length input), and it creates its ROOT file before reading the card: write to a partial name, then rename.
