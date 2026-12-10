# P4 · One-offs: a document drawn elsewhere, ROOT members

## The work

- **`heimdall plot <folder> -o DIR`:**
  - a folder holding a `plot.toml` is drawn into `DIR`: its pages, plots, statistics, stamps and lock under `DIR`, nothing written beside the document;
  - `DIR` is made if missing;
  - refused for a Run (`<A>/<E>/<R>`), whose outputs belong to its Run, with the hint to copy its `plot.toml` into a folder;
  - the redirect is the one root P0 finds.
- **ROOT members:**
  - a member's `yodas` may name a `.root` file;
  - it is converted into the assembled file (P1) by overlay's uproot reader (TH1, TGraph; App_yd2rt's `paths` tree), moved from `overlay.py` into a module both use;
  - overlay keeps its behaviour.
- **The CLI's help and the generated CLI reference** for `-o`.

## Checks

- Tests:
  - a fixture `plot.toml` folder drawn into a scratch `-o`, nothing new beside it;
  - a Run refused;
  - a ROOT member's histograms drawn as a curve;
  - overlay's tests unchanged.
- The fast suite.

Live doc: `docs/live/plot-one-offs.md` (`affects: plots, overlay, cli`).

Blocked by: P1 (the assembled file).
