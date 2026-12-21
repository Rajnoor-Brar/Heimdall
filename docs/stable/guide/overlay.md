---
id: overlay
summary: heimdall u-res overlay: any YODA or ROOT files on one page, with no errand file
code: framework/plots/plot.py, framework/core/cli/commands.py
---

# Any files, overlaid

```bash
heimdall u-res overlay a.yoda b.yoda --labels "Tune A,Tune B" --ratio --objects "/MC_JETS/*"
heimdall u-res overlay sweep.root                                       # App_yd2rt's merged sweep: a curve per point
```

No errand file is needed: one page per object any file holds, a curve per file, or per point of a merged sweep. `-o DIR` where pages go (default `results/plots/<first file>/`), `--formats pdf,png`, `--style FILE`. The engine reads the numbers and matplotlib draws the pages, with an `index.html`; a ROOT file is read with uproot, each TH1 or TGraph as a curve (in a directory too: `ANA/d01` is `/ANA/d01`), with no raw entries. [Arguments](../../reference/commands.md).

**Data:** `--ref ANALYSIS[:GLOB]` draws the analysis's reference objects as data, its file found as Rivet finds it (`RIVET_DATA_PATH`'s places, then `build/Rivet`, then Rivet's data directory), the ratio then against it; `GLOB` keeps the reference objects it matches. `--data FILE` takes any YODA file. The two together are refused, and an analysis with no reference file is refused, naming every place searched. A page document records the file, and for `--ref` the analysis and Rivet's version.

A Run's or a folder's plot document is drawn elsewhere by `heimdall plot <target> -o DIR` ([plots](plots.md)), not by `overlay`; `overlay` draws files alone.
