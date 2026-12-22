---
id: tools-plotmerge
summary: the plotmerge tool: the sweep in one file, as a copy elsewhere or a YODA version
code: framework/standard/tools/plotmerge/tool.toml
---

# `plotmerge`

```toml
[tools.bundle]
uses   = "plotmerge"
input  = "jets.yoda"
output = "sweep.root"            # or sweep.yoda
```

Runs `App_yd2rt.exe --merge`: not a statistical merge (that is [`merge`](merge.md)). Nothing else in a run makes this file: by hand, `App_yd2rt.exe --merge <out> <point>=<file> …`. `heimdall u-res overlay` draws it, a curve a point.
