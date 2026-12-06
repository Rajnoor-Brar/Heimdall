---
id: tools-hadd
summary: the hadd tool (live until crystallised): ROOT's hadd as a merger, Delphes's shard handler and its copies' merge
affects: tools-delphes, tools-merge, tools-overview
code: framework/tools/hadd/tool.toml, framework/tools/delphes/tool.toml
issue: none
---

# `hadd` (live)

A tool page written in `live/` until it is crystallised into `stable/tools/hadd.md` (round 46 P7, design 22 P6).

## Now holds

- **`hadd`** runs ROOT's `hadd -f {partial:output} {shards}` from the stack (`[identity] version = "stack:root"`). It is a `merger`: no table names it; a tool's `[shard]` or `[copies]` does. It concatenates the inputs' trees, so entries add and nothing is weighted.
- **Delphes** names it twice: `[shard] handler = "hadd"` with `append = {}` alone, so `combine = { q = "stack" }` over a Delphes chain is refused naming delphes (two sub-processes' trees joined without their weights would be a wrong sample); and `[copies] merge = "hadd"`, so `copies = K` on a delphes table runs K detector simulations on Pythia's dealt shares, then `hadd`.
- **Counted:** a shard merge in `merge.json` (entries against the shards' sum); a copies' merge as its step's count check, the merged tree's `Delphes` entries against what Pythia wrote to every share (see [shards](shards.md)).

## Stable pages need

- `tools/hadd.md`, this page's content; `tools-delphes`: its `[shard]` and `[copies]`; `tools-overview`: `hadd` among the tools; `tools-merge`: `hadd` beside it as the ROOT files' merger.
