---
id: live-plot-completion
summary: heimdall plot completes an Errand by its folder in records/ and results/ (zeus/sherpa), never by its errand file's name, as stats and rank already did
affects: environment
issue: none
code: framework/runner/complete.py
---

# plot completes Errands, not errand files (live)

## Now holds

- **`heimdall plot <TAB>`** offers `<A>/<E>` and `<A>/<E>/<R>` from `records/` and `results/` alike (`complete.drawing`), an Errand by its folder, which is its `name`: `zeus/sherpa` for `configs/zeus/sh_errand.toml`. It offered the errand files of `configs/` at `<A>/`, which `plot` does not take (`cli_plot.plot_documents` reads `<A>/<E>` in `records/` and `results/`), and reached an Errand's Runs only once its name was typed. `u-res stats` and `u-res rank` complete from `results/` (`complete.result`), unchanged; `run` and `status` from `configs/`.
- `plot --with` still completes errand files.

## Stable pages need

- `environment`: TAB's candidates name which root each command reads: `run` the errand files, `plot` the Errands of `records/` and `results/`.
