# Implementation Notes

Each decision made off the plan: its date, step, why and where.

- **2026-12-02, P7d.1, where `to_csv` lives.** The plan names `engine/numbers.py`, which does not exist. `PageNumbers` is in `engine/page.py`, beside `to_ranges_json` and `to_stats_json`, so `to_csv` is its method there.
- **2026-12-02, P7d.1, the keys' home.** `output.numbers` and `output.working` are `[plot.output]` keys in run.toml, beside `formats`, not look keys. The backend reads them from the `settings` every page is drawn with (`errand.plot`), so no page document changes and every page keeps its bytes.
- **2026-12-02, P7d.1, the ratio columns** come from `PageNumbers.ratios`, each curve over the reference on the reference's bins, matched to the curve's bin by its edges. They are written where the page draws a ratio pad; the data's are empty.
- **2026-12-02, P7d.2, the flag** is a context variable (`plot_figures.WORKING`), as `--no-stat-bars` is. `drawing_settings` turns it into `settings["working"]`, which crosses into the drawing pool. It is listed in `NOT_PREFERENCES` as a mode.
- **2026-12-02, P7d.2, the factors.** The method had no factor per curve. The engine now records `method["factors"]` where `curves.normalise` is set (a curve's values after over before, on the first bin both hold). Pages without a rule keep their method; pages with one change their `stats.json`, so their sets are measured again once.
- **2026-12-02, P7d.2, the data's alignment.** The engine keeps no record of which data bins it dropped, only "kept", "trimmed" or "dropped". The box says that and the count of bins kept; the dropped bins are not marked one by one.
- **2026-12-02, P7d.2, the working figure** is a second `_figure` of the same numbers, annotated and saved under the page's own `told` metadata. The page's figure is saved first and never touched.
- **2026-12-02, P7d.1, precision.** The drawn steps hold 7 digits (the YODA objects the backend draws through), the csv the engine's numbers to 10. The test compares them at 1e-6.
- **2026-12-02, the whole suite at `440140f`** failed `test_no_colour_is_written_in_the_runner_or_the_plotting_code`: `working.py` wrote its three colours. They are now palettes.toml's `[working]` (`shade`, `span`, `box`, the box translucent), read and checked by `runner.palettes`, as `[grid]` is.
