# P2: mpl's pool by affinity (design 16 P4.1, Q25)

Live doc: `docs/live/drawing.md`, made here (`id: live-drawing`, `affects: plot-backends, settings-plot`, `issue: none`). Its Now holds: the pool's size and `[plot] workers`. Later rounds (23–25) add to it.

## P2.1 Workers by affinity, capped (XS)
- **Acceptance:**
  - `[plot.workers]` in `run.toml`: `type = "int"`, `default = 4`, `min = 1` (the schema's form, as `run.toml:134`), doc "the most processes that draw pages at once (also bounded by the cores this process may use)".
  - `mpl/backend.draw` takes `workers = max(1, min(len(pages), len(os.sched_getaffinity(0)), settings.get("workers", 4)))`, with `os.cpu_count()` as the fallback where `sched_getaffinity` is missing (macOS).
  - A value below 1 is refused at `check`, with the key's name.
- **Files:** `framework/schema/run.toml`, `framework/plot/mpl/backend.py:87`; `docs/live/drawing.md`; tests.
- **Check:** `PYT tests/runner/test_plot.py -k workers tests/runner/test_config.py -k workers`
- **Seam:**
  - `draw` with `os.sched_getaffinity` patched to `{0, 1}` and 10 fake pages: the pool is made with 2 (the `ProcessPoolExecutor` patched to record `max_workers`, a fake of the real type per invariants § Tests);
  - `workers = 1` draws in-process (the existing branch);
  - `workers = 0` is refused.
- **Blocked by:** none.
- **Log:**
- 2026-11-30 `d94b373`: the pool test failed first on the old code (`assert [10] == [2]`); the check gave 2 passed. The refusal test is in `test_plot.py` (the schema's `min = 1` refuses it in `plot_checks.validate`), not `test_config.py`; the check's `-k workers` finds it.
