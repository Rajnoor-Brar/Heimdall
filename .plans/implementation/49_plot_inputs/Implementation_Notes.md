# Round 49 · Implementation notes

Each decision made off the plan: date, step, why, where.

- **2026-12-07, P1.3: `yodas` only for several products.** Design 23 said every member writes `yodas`. A member with one product keeps `yoda = "…"`, so existing documents stay byte for byte and nothing is redrawn for the format. Where: `plotdoc._member`, `_yodas`.
- **2026-12-07, P1.1: the counters.** Every path whose base starts `/_` (after `/RAW`, before a `[weight]`) is taken from the first product alone, as every Rivet of a point counts the same events. Where: `plot_data._counter`.
- **2026-12-07, P1.1: the stamp of an assembly** is its sources' paths, sizes and mtimes, not their sha256: `yoda_of` is called many times a drawing. Where: `plot_data.assembled`.
- **2026-12-07, P1.1: products, never ROOT.** A plan's or record's sources are its YODA products only, so a chain's yd2rt `.root` product is never drawn beside the YODA it was made from. A document's member may name a `.root` (P4). Where: `plot_data.chosen`.
- **2026-12-07, P2.1: `before`/`after` keys on a configuration too.** Design 23 spelled a configuration's form as the chain's entries only. The keys exist on `[cfgs.<name>]` as well, since that is what its retired `pre`/`post` is read as, and since a configuration whose chain is inherited has no chain of its own to write the entry in. A table setting the key and whose own chain has the entry is refused. Where: `config._retired`, `config._configuration`, `schema/run.toml`.
- **2026-12-07, P2.3: the rewrite script** is `~/Himinbjorg/forge/scratch/round49/rewrite_pre_post.py`. It was dry-run, written and verified on a scratch copy of the fixture configs only, never on a work dir. Run on order: `rewrite_pre_post.py <work dir>` (dry), then `--write`, then `--verify <record>`.
- **2026-12-07, P4.2: the ROOT reader skips directories.** Overlay's reader asked each key for its class, so a file with a directory (`ANA/d01`) failed with `'ReadOnlyDirectory' object has no attribute 'classname'`. Moved into `hepfiles.root_curves`, it lists `classnames()` instead. Overlay gets the fix too. Where: `hepfiles.py`.
- **2026-12-07, P3: the off-switch tests pass on the old code.** That is by design: P3 changes no behaviour. Its tests pin the documented forms rather than reproduce a bug.
- **2026-12-07, process: one pytest overlapped another session's fast suite** (a single-file check of mine while their suite ran). That run's output was discarded; every commit's gate ran alone.
