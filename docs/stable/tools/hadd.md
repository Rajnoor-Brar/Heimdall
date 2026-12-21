---
id: tools-hadd
summary: the hadd tool: ROOT's hadd, a merger; Delphes's shard handler and its copies' merge
code: framework/standard/tools/hadd/tool.toml, framework/standard/tools/delphes/tool.toml
---

# `hadd`

A merger: no table names it. A tool's `[shard]` or `[copies]` does, and Delphes's do both.

```toml
[cfgs.detector]
chain   = ["pythia_file", "delphes"]
shards  = 4                       # a point split in four, each through Delphes, then hadd

[tools.delphes]
copies  = 2                       # or: two Delphes on Pythia's dealt shares, then hadd
```

Runs `hadd -f <partial output> <inputs>` from the stack's ROOT. It concatenates the inputs' trees, so entries add and nothing is weighted. Delphes's `[shard]` therefore allows `append` alone: `combine = { q = "stack" }` over a Delphes chain is refused naming delphes, since two sub-processes' trees joined without their weights would be a wrong sample.

**Count check:** a shard merge's merged `Delphes` entries against the sum of its shards' (`merge.json`); a copies' merge's against what the producer wrote to every share. Rivet's merger is [`merge`](merge.md).
