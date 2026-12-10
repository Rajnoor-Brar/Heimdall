# P1 · Every YODA a point writes

## P1.1 · sources and the assembled file

- `plot_data.sources_of(plan, plot_from=())`: a plan's YODA products (`.yoda`, `.yoda.gz`), not copies, in its interfaces' order; with `plot_from`, those named, in its order.
- `plot_data.assembled(name, sources, where)`:
  - one source: that file;
  - several: `where/inputs/<name>.yoda`, every source's blocks in order, built with `_cached` under a stamp of their hashes;
  - Rivet's counters (`/_XSEC`, `/_EVTCOUNT` and their `/RAW/` twins) are kept from the first source alone;
  - any other path in two sources is refused, naming both files and the hint `plot_from`.
- `yoda_of(plan)` is the assembled file. A Member carries `yodas`, its sources, and `yoda` is their assembled file, made on load.
- Acceptance: a point with two Rivets' products draws both analyses; a `.yoda.gz` product is drawn; a duplicate is refused.
- Check: `python -m pytest -q tests/runner/test_plot_inputs.py tests/runner/test_plot_stage.py`.

## P1.2 · plot_from

- `[errand] plot_from` and `[cfgs.<name>] plot_from` (list of output names, inherited), in `schema/run.toml`; on `Configuration`.
- A name no point of the configuration writes as a YODA product is refused at plan time (`session_plan`), naming the products.
- It is a plot setting: in no identity.
- Check: the P1.1 command, with `tests/runner/test_identity.py`.

## P1.3 · the document

- A member with several sources writes `yodas = [...]`, and one with a single source writes `yoda` as today, so existing documents are unchanged byte for byte.
- `load` reads both forms; `complete` needs every source on disk.
- Shards the same.
- `points.json`-read members (`recorded()`) take every YODA product.
- Check: the P1.1 command, with `tests/runner/test_plotdoc.py`.
