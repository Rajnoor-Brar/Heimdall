# P1: statistics without bar graphs (design 16 § B)

Live doc: `docs/live/stat-bars.md`, made at P1.1 (`id: live-stat-bars`, `affects: plots-statistics, settings-plot, commands`, `issue: none`). Its Now holds: `[stats] bars`, `--no-stat-bars`, what is kept, the stamp.

## P1.1 The key and the flag (S)
- **Acceptance:**
  - `[stats.bars]` in `framework/schema/run.toml`: `type = "bool"`, `default = true`, doc "draw each page's bar graph into statistics/<set>/bars/ (false: the tables and summary alone, much faster)". The reference is regenerated.
  - `--no-stat-bars` (`action="store_true"`, `dest="no_stat_bars"`) on the `plot`, `stats` and `report` parsers, with help "measure without the per-page bar graphs (the tables and summary are kept)". It is listed for completion (`complete.py:60-61`'s form).
  - `statstable.BARS: ContextVar[bool | None]` (default None) and `statstable.bars_off()`, a context manager setting it to False. `cli._main` wraps the handler in it when `args.no_stat_bars` is set (beside `flagged`, `cli.py:429-431`). `statstable.bars_wanted(errand) -> bool` returns the flag if set, else `errand.stats.get("bars", True)`.
- **Files:** `framework/schema/run.toml`; `framework/runner/cli_parse.py`, `cli.py`, `complete.py`, `statstable.py`; `docs/live/stat-bars.md` (new); `docs/reference/` (generated); tests.
- **Check:** `PYT tests/runner/test_one_cli.py tests/runner/test_complete.py tests/runner/test_statstable.py -k "bars or flag"`
- **Seam:**
  - `parse(["stats", "A/E", "--no-stat-bars"]).no_stat_bars` is True, and `report`'s and `plot`'s too;
  - `bars_wanted` under `bars_off()` is False whatever the key, False for `[stats] bars = false`, True by default, and `BARS` is None again after the block.
- **Blocked by:** none.
- **Log:**

## P1.2 The stage honours it (S)
- **Acceptance:**
  - `bars.draw(…, bars=True)`: with `bars=False` the page loop (`bars.py:1029-1035`) is skipped and `counted` is never called. The summary is made as before. It returns the images it made.
  - `statstable.write_set(…, bars: bool = True)` passes it on. `stamp_of(…, bars: bool = True)` adds `"bars": bars` to its body. `measure._tables` computes `bars_wanted(errand)` once and passes it to both. Its progress step counts pages only when bars are drawn (the summary is said as before).
  - `measure.plan_lines` adds a line `bar graphs: off ([stats] bars = false)` or `(--no-stat-bars)` when off; `plot.py:371`'s line drops `bars/, ` when off.
- **Files:** `framework/plot/figures/bars.py`, `framework/runner/statstable.py`, `measure.py`, `plot.py`; `docs/live/stat-bars.md`; tests.
- **Check:** `PYT tests/runner/test_statstable.py tests/integration/test_plot_stage.py -k "bars or stats"`
- **Seam:**
  - `test_statstable.py`: `write_set` with `bars=False` writes `statistics.csv`, `statistics.json` and `summary.html`, and no `bars/`;
  - the stamp of the same pages with `bars` True and False differs;
  - on the fixture work dir, `heimdall stats … --no-stat-bars`, then `heimdall stats …` with no flag: the second measures again (says "measured", not "kept") and draws `bars/`.
- **Blocked by:** P1.1.
- **Log:**

## P1.3 Docs (XS)
- **Acceptance:**
  - `docs/live/stat-bars.md` complete: Now holds (the key, the flag, what is kept, the stamp, a detached job takes the flag by its argv), Stable pages need (plots-statistics: a paragraph; commands: generated).
  - `MAP.md` regenerated.
- **Files:** `docs/live/stat-bars.md`, `docs/MAP.md`.
- **Check:** `PYT tests/runner/test_docs.py`
- **Seam:** the docs tests.
- **Blocked by:** P1.2.
- **Log:**
