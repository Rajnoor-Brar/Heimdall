# Paint's answers, frozen

Paint's own answers for pages that cover every branch of its per-page order (`src/Apps/Paint/main.cc` `one()`, `Transform.hh`), recorded at commit `d94b373` (Paint and App_yd2rt last changed at `886b383`), before Paint is retired. They are the numpy engine's specification (`framework/plot/engine/`, design plan 16, round 23).

**Never regenerated** (design 16 Q24): after round 24 there is no Paint to ask. A page the engine disagrees with is a finding, never a golden to rewrite.

One JSON a page, `<page>.json`:

- `yoda`: the page as the engine receives it: each curve's YODA file and path (`raw`: its `/RAW` twin's path, for `min_entries`), its label, look and band members' files and paths; the data's; its object. A file is `inputs/<name>.yoda` (beside this README) or `repo:<path>` (a file of the repository's, such as `tests/reference/legacy_run/`).
- `document`: the Paint config as Paint read it (its curves name the ROOT files `App_yd2rt.exe --keep-raw` made of the inputs, which are not kept).
- `style`: the merged style's keys Paint's numbers read: `axes.x.scale`, `axes.y.scale`, `axes.symlog_linear`, `legend.position`.
- `ranges`: `Paint.exe --dump-ranges` (`nan` and `inf` read as NaN and ±Infinity, Paint's text kept in `raw` where it printed them); an `error` and `code` where Paint refused the page.
- `ratio`: `--dump-ratio`; `stats`: the `<page>.stats.json` `--ranges-only` wrote; `drawn`: a heat map's drawing's exit code and error (its refusal is the drawing's).
- `loaded`: each curve, band member and the data as Paint loaded them (`lo`, `hi`, `y`, `err`, `err_lo`, `err_hi`, `raw`), read with uproot from the converted objects.
- `inputs`: each YODA input's sha256.

They were made by scratch scripts (`goldens.py`, `coverage.py`, `freeze.py`), which are not kept.
