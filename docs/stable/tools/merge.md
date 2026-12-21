---
id: tools-merge
summary: the merge tool: rivet-merge, a merger: in post, combine, Rivet's shards and copies, and a set's merge
code: framework/standard/tools/merge/tool.toml
---

# `merge`

```toml
[tools.merge]
input      = "jets.yoda"         # that product of every point
output     = "merged.yoda"
equivalent = true                # -e: runs of one process; false merges different processes into their sum
```

A merger (`[tool] category = "merger"`): runs `rivet-merge [-e] -o <partial output> {shards}`, `{shards}` the files it merges in order (every point's input in post; a point's shards; a table's copies). With `-e`, statistics add and σ is averaged. It reruns the analyses' `finalize()`, so they must be re-entrant. It is Rivet's `[shard]` handler (`append` sets `equivalent = true`, `stack` false) and its `[copies] merge`; combine and a set's `merge` with `how = "combine"` use it. A post recipe: [scale](../guide/scale.md).
