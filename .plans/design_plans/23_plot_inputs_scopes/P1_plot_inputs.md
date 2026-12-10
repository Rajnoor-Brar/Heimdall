# P1 · Plot inputs: every YODA a point writes

## The work

- **`plot_data.yodas_of(plan)`:** the plan's YODA products (`.yoda`, `.yoda.gz`), not copies, in the chain's order, narrowed and ordered by `plot_from` when it is set. `yoda_of` stays as the first of them, for callers P0 finds that mean one file.
- **The assembled file:**
  - `point_yodas` gives each point one path, as today;
  - for a point with one plain `.yoda` and no derived figure, the product itself;
  - otherwise `plots/inputs/<point>.yoda`, holding every source's objects, decompressed, in order, with derived figures built on it;
  - cached by `_cached` with a stamp of the sources' hashes and `plot_from`;
  - a shard's under `plots/inputs/<point>/shards/<tag>.yoda`.
- **The duplicate refusal:** an object path in two of a point's sources, other than what P0 settles for the bookkeeping objects (`/_XSEC`, `/_EVTCOUNT`, `/RAW/`), is refused: `point '<p>': '<object>' is in both <a> and <b>`, hint `name one of them in plot_from`.
- **`plot_from`:**
  - a list of output names on `[cfgs.<name>]`, inherited from `[errand]`, in `schema/run.toml`;
  - a name that is no YODA product of the chain is refused at plan time, naming the chain's YODA products;
  - never part of an identity: it is a plot setting.
- **The plot document:**
  - a member writes `yodas = [...]`;
  - a member with `yoda = "..."` is read as one item;
  - `complete` means every listed file exists.
- **The drawing stamps** hold the sources and their hashes, so a point whose sources are unchanged is not redrawn.

## Checks

- Tests:
  - a point with two Rivets of different analyses draws both analyses' pages;
  - `plot_from` drawing one of them;
  - a `.yoda.gz` product drawn;
  - a duplicate object refused;
  - an old document with `yoda` drawn with no page redrawn (stamps unchanged);
  - a merged point and its shards drawn as before.
- The fast suite.

Live doc: `docs/live/plot-inputs.md` (`affects: plots, plots-figures, plot-stage, errand-file, outputs`).

Blocked by: P0.
