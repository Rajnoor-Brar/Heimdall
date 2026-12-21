---
id: tools-rt2yd
summary: the rt2yd tool: a ROOT file as a YODA file, so a chain ending in ROOT gives a point plot reads
code: framework/standard/tools/rt2yd/tool.toml, framework/bin/rt2yd, framework/core/primitives/formats.py
---

# `rt2yd`

The reverse of [`yd2rt`](yd2rt.md): a chain whose last tool writes ROOT ends in `rt2yd`, and its YODA is what the plot stage reads.

```toml
[cfgs.detector]
chain = ["pythia_file", "delphes", "analysis", "rt2yd"]

[tools.rt2yd]
select       = ["/jets/*"]     # optional: globs on the YODA path or its last part
divide_width = true            # optional: contents divided by the bins' widths (areas, for a TH2)
```

```
rt2yd INPUT.root OUTPUT.yoda [--divide-width] [GLOB …]
```

| ROOT | YODA |
|---|---|
| `TH1`, `TProfile` | `Estimate1D` |
| `TH2` | `Estimate2D` |
| `TGraph` | `Scatter2D` |

- **What it skips:** with no `select`, every object but `/RAW`, `/TMP` and the counters.
- **Its identity** hashes the script and the converter (`formats.root_to_yoda`), so a converter change reruns the points that ran it and no others.
- uproot reads the file and YODA writes it: the stack's `root` and `yoda` packages.
