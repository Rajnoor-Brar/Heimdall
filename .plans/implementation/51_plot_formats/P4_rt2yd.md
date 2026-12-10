# P4 · ROOT through `rt2yd`

## P4.1 The converter's classes · S
- **Acceptance:** `formats.root_objects(path, divide_width=False)` (uproot, lazy): TH1* an `Estimate1D` of its contents and errors (as they are, D6; divided by width when asked); TProfile an `Estimate1D` of its means and their errors; TGraph, TGraphErrors, TGraphAsymmErrors a `Scatter2D`; TH2* a 2D estimate, which plot draws as heat pages. Not converted, said once: other classes. `/RAW`, `/TMP`, the counters left out as now. `hepfiles.root_curves`' single-curve path (members, overlay) uses it, so a member's TProfile is drawn; App_yd2rt's `paths` files keep their own reading.
- **Files:** `formats.py`, `hepfiles.py`.
- **Check:** `tests/runner/test_formats.py` (a ROOT file written in the test with uproot: TH1D, TProfile, TGraphAsymmErrors, TH2D)
- **Blocked by:** P1

## P4.2 The tool · S
- **Acceptance:** `framework/tools/rt2yd/tool.toml`: category `visualisation`, executable `{heimdall}/framework/bin/rt2yd`, argv `{exe} {input} {partial:output} {select} {divide_width}`, options `select` (globs) and `divide_width` (flag), products `yoda`, identity files `{exe}` and `{heimdall}/framework/runner/formats.py` (R6). `framework/bin/rt2yd` runs `formats.root_to_yoda`. A chain `… → rt2yd` makes a point plot reads.
- **Files:** `framework/tools/rt2yd/tool.toml`, `framework/bin/rt2yd`, `formats.py`.
- **Check:** `tests/runner/test_rt2yd.py` (the script on a test ROOT file; the folder's plan: argv, identity parts) and `tests/runner/test_tools*.py`
- **Blocked by:** P4.1

## P4.3 The tool's page · XS
- **Acceptance:** `docs/live/formats.md` names the tool; the tool page `tools-rt2yd` is P5's (stable docs only at a crystallise).
- **Blocked by:** P4.2

## Log
- P4.1 done: `formats.root_objects` (TH1 and TProfile Estimate1D with `stat`, TH2 Estimate2D, TGraph* Scatter2D; divide_width, select; /RAW, /TMP, counters, __entries left out; other classes said once); a ROOT member converts through it unless it is App_yd2rt's (a `paths` tree: hepfiles.root_text as before); hepfiles.root_rows/root_curves read a TProfile too, so overlay draws one. TProfile written in the test with uproot's to_TProfile, the TGraph with PyROOT (uproot writes none). test_formats 44, plot_inputs + overlay integration + imports 39 passed.
- P4.2 done: framework/tools/rt2yd (tool.toml; render.py's options hook puts formats.py's sha256 in the identity, R6: [identity] files are read only through a hook's identity_values), framework/bin/rt2yd, formats.root_to_yoda; tests/runner/test_rt2yd.py 3 passed. I4 filed (the stable tool page).
