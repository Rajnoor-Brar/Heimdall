---
id: overlay
summary: heimdall u-res overlay: any YODA or ROOT files on one page, with no errand file
code: framework/runner/plot.py, framework/runner/cli.py
---

# Any files, overlaid

```bash
heimdall u-res overlay a.yoda b.yoda --labels "Tune A,Tune B" --ratio --objects "/MC_JETS/*"
heimdall u-res overlay sweep.root                                       # App_yd2rt's merged sweep: a curve per point
```

No errand file is needed: one page per object any file holds, a curve per file, or per point of a merged sweep. `-o DIR` where pages go (default `results/plots/<first file>/`), `--formats pdf,png`, `--style FILE`. The engine reads the numbers and matplotlib draws the pages, with an `index.html`; a ROOT file is read with uproot, each TH1 or TGraph as a curve, with no raw entries. [Arguments](../../reference/commands.md).
