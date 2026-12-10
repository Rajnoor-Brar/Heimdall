# P3 · Plotting's off switch, documented

- `docs/live/plot-off.md`: the three forms (`[errand] stages`, a configuration's `stages`, `--stages`), stats alone, what still happens; "Stable pages need: plots".
- `schema/run.toml` `[errand.stages]`, `[cfg.stages]` notes: how to leave plot and stats out.
- Tests (`tests/runner/test_plot_off.py`): each form draws no pages and measures nothing, and writes the plot document; the default draws.
- Check: `python -m pytest -q tests/runner/test_plot_off.py tests/runner/test_docs.py`.
