---
id: live-sources
summary: Rivet's reference data as data: overlay --ref ANALYSIS[:GLOB] and --data FILE; a rivet:<Analysis> value in [plot.data].map
affects: plots-data, overlay, commands
issue: none
---

# Rivet's reference data (live)

## Now holds

- **`overlay --ref` and `--data`** (round 29 P5c.1, the developer's item 3):
  - **`--ref ANALYSIS[:GLOB]`.** Finds the analysis's reference file as Rivet finds it: `RIVET_DATA_PATH`'s places first, then `build/Rivet`, then Rivet's own data directory (`plot_data.rivet_reference`). On each page whose object has a reference object (`/REF` + its path, without the analysis's options), that object is drawn as data. The ratio, when asked, is then against it, labelled "MC/Data". `GLOB` keeps only the reference objects it matches, by their path without `/REF` or by their short name (`photo_eic:d02*`).
  - **`--data FILE`.** Takes any YODA file: `/REF/…` or the same path.
  - **Errors.** `--ref` and `--data` together are refused. An analysis with no reference file is refused, naming the analysis and every place searched.
  - **The page document.** Its data entry records the file, and for `--ref` the analysis and Rivet's version (`rivet-config --version`).
- **`rivet:` in `[plot.data].map`** (round 29 P5c.2):
  - **What it draws.** A map value `"rivet:<Analysis>"` is that analysis's `/REF/<Analysis>/<object>` in its reference file, found the same way. Each analysis's file is found once a drawing.
  - **The page document.** The data entry records the file, the analysis and Rivet's version.
  - **No file needed.** A map whose values are all `rivet:` needs no `[plot.data].file`.
  - **Reports.** A report reads a page's data from the page document's own file.
  - **`[plot.data].file = "rivet:<Analysis>"`** is unchanged, and now searches the same places.

## Decisions

- **V499** Rivet's reference file is found by searching `RIVET_DATA_PATH`, then Rivet's data folders, in Rivet's order (round 29), not by `rivet.findAnalysisRefFile`, which would load Rivet into Heimdall's process; the page document records Rivet's version under `version`, the core naming no tool. Gave up: importing the rivet module.

## Stable pages need

- `plots-data`: `rivet:` map values, the search order, and what the page document records.
- `overlay` (and the generated `commands`): `--ref`, `--data`.
