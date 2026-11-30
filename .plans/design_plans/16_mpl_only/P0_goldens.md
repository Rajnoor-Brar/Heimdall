# P0 · Paint's answers, recorded

**Why:** after P3 there is no Paint to ask. Its answers are the port's specification, and they must be captured before anything changes.

**Verified when:** every branch of `Transform.hh` and of `main.cc`'s `one()` has at least one golden, the coverage table below is filled, and the real Run's copy has its answers and its mpl pages' hashes in scratch.

**What Paint gives that can be recorded:**
- `--dump-ranges`: `x`, `y`, `largest`, `voided`, `data_bins`, `data_x`, `x_tool`, `y_tool`, `legend`.
- `--dump-ratio`: each curve's ratio values and errors.
- `<page>.stats.json`: written by `--ranges-only`, with the `measured` rows.
- `--dump-style`: the merged style.
- Each curve as Paint loaded it: read here with uproot (in the stack) from the yd2rt file Paint read. Paint has no dump of its own for this.

## Steps

Moved to [round 23](../../implementation/23_engine/P0_goldens.md) on 2026-11-30, which owns them now.
